import json
import os
import shutil
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bse"
BLOOD = ROOT / ".bse-dev/blood/blood"
FIXTURE = ROOT / "tests/fixtures/gain_demo"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    return env


class P11(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BLOOD.is_file():
            raise unittest.SkipTest("pinned Blood compiler is not installed")
        cls.db_dir = tempfile.TemporaryDirectory()
        cls.db = Path(cls.db_dir.name) / "blood-db"
        cls.db.mkdir()
        cls.bin_dir = tempfile.TemporaryDirectory()
        cls.bse = Path(cls.bin_dir.name) / "bse"
        fetch = subprocess.run(
            [str(BLOOD), "pkg", "fetch"],
            cwd=APP,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(cls.db),
        )
        if fetch.returncode != 0:
            raise AssertionError(fetch.stdout)
        build = subprocess.run(
            [str(BLOOD), "build", "cli.main", "-o", str(cls.bse)],
            cwd=APP,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(cls.db),
        )
        if build.returncode != 0:
            raise AssertionError(build.stdout)

    @classmethod
    def tearDownClass(cls):
        cls.bin_dir.cleanup()
        cls.db_dir.cleanup()

    def run_bse(self, *args, cwd=None):
        return subprocess.run(
            [str(self.bse), *args],
            cwd=cwd or ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )

    def make_project(self, tmp: str) -> Path:
        project = Path(tmp) / "gain-demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        shutil.copytree(FIXTURE / "original", project / "original", dirs_exist_ok=True)
        shutil.copytree(FIXTURE / "fixtures", project / "fixtures", dirs_exist_ok=True)
        return project

    def reserve(self, project: Path, request: str, ceiling: str, limit: str = "1000"):
        return self.run_bse(
            "--project",
            str(project),
            "budget",
            "reserve",
            "--run",
            "run",
            "--task",
            "task-" + request,
            "--request",
            request,
            "--ceiling",
            ceiling,
            "--limit",
            limit,
        )

    def test_context_and_budget_commands_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            pack = self.run_bse("--project", str(project), "context", "--unit", "gain.apply")
            self.assertNotIn("unknown command", pack.stdout)
            self.assertEqual(pack.returncode, 0, pack.stdout)
            status = self.run_bse("--project", str(project), "budget", "status", "--run", "run")
            self.assertNotIn("unknown command", status.stdout)
            self.assertEqual(status.returncode, 0, status.stdout)

    def test_two_workers_cannot_oversubscribe_remaining_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            first = self.reserve(project, "seed", "200")
            self.assertEqual(first.returncode, 0, first.stdout)
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [
                    pool.submit(self.reserve, project, "a", "800"),
                    pool.submit(self.reserve, project, "b", "800"),
                ]
                results = [item.result() for item in futures]
            confirmed = [item for item in results if item.returncode == 0]
            self.assertEqual(len(confirmed), 1, [item.stdout for item in results])
            status = self.run_bse("--project", str(project), "budget", "status", "--run", "run")
            self.assertEqual(status.returncode, 0, status.stdout)
            payload = json.loads(status.stdout)
            self.assertLessEqual(payload["reserved"] + payload["billed"], 1000)

    def test_strict_mode_stops_without_usage_ceiling(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            result = self.run_bse(
                "--project",
                str(project),
                "task",
                "run",
                "--unit",
                "gain.apply",
                "--adapter",
                "api",
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertTrue(
                "ceiling" in result.stdout.lower() or "BUDGET" in result.stdout or "BLOCKED" in result.stdout,
                result.stdout,
            )
            self.assertNotIn("req_api", result.stdout)

    def test_changed_adapter_invalidates_context_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            first = self.run_bse(
                "--project",
                str(project),
                "context",
                "--unit",
                "gain.apply",
                "--adapter",
                "python-1",
            )
            self.assertEqual(first.returncode, 0, first.stdout)
            self.assertIn("miss", first.stdout)
            hit = self.run_bse(
                "--project",
                str(project),
                "context",
                "--unit",
                "gain.apply",
                "--adapter",
                "python-1",
            )
            self.assertEqual(hit.returncode, 0, hit.stdout)
            self.assertIn("hit", hit.stdout)
            other = self.run_bse(
                "--project",
                str(project),
                "context",
                "--unit",
                "gain.apply",
                "--adapter",
                "python-2",
            )
            self.assertEqual(other.returncode, 0, other.stdout)
            self.assertIn("miss", other.stdout)
            again = self.run_bse(
                "--project",
                str(project),
                "context",
                "--unit",
                "gain.apply",
                "--adapter",
                "python-1",
            )
            self.assertEqual(again.returncode, 0, again.stdout)
            self.assertIn("hit", again.stdout)

    def test_abort_keeps_reservation_until_settle(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            reserved = self.reserve(project, "open", "400")
            self.assertEqual(reserved.returncode, 0, reserved.stdout)
            reservation = json.loads(reserved.stdout)["id"]
            abort = self.run_bse(
                "--project",
                str(project),
                "budget",
                "abort",
                "--reservation",
                reservation,
            )
            self.assertEqual(abort.returncode, 0, abort.stdout)
            status = json.loads(self.run_bse("--project", str(project), "budget", "status", "--run", "run").stdout)
            self.assertEqual(status["reserved"], 400)
            settle = self.run_bse(
                "--project",
                str(project),
                "budget",
                "settle",
                "--reservation",
                reservation,
                "--actual",
                "120",
            )
            self.assertEqual(settle.returncode, 0, settle.stdout)
            after = json.loads(self.run_bse("--project", str(project), "budget", "status", "--run", "run").stdout)
            self.assertEqual(after["reserved"], 0)
            self.assertEqual(after["billed"], 120)

    def test_context_pack_omits_hidden_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            visible = project / "fixtures" / "visible.jsonl"
            visible.write_text('{"id":"case_gain_01","unit":"gain.apply","args":[[0.5,-0.25],2.0]}\n')
            record = self.run_bse(
                "--project",
                str(project),
                "record",
                "--unit",
                "gain.apply",
                "--inputs",
                str(visible),
            )
            self.assertEqual(record.returncode, 0, record.stdout)
            fuzz = self.run_bse(
                "--project",
                str(project),
                "fuzz",
                "--unit",
                "gain.apply",
                "--seed",
                "17",
                "--cases",
                "4",
            )
            self.assertEqual(fuzz.returncode, 0, fuzz.stdout)
            pack = self.run_bse("--project", str(project), "context", "--unit", "gain.apply")
            self.assertEqual(pack.returncode, 0, pack.stdout)
            compact = pack.stdout.replace(" ", "")
            self.assertNotIn("hidden", compact)
            self.assertNotIn("[1.0,-0.5]", compact)
            self.assertIn("gain.apply", pack.stdout)


if __name__ == "__main__":
    unittest.main()
