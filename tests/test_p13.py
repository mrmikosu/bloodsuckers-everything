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


class P13(unittest.TestCase):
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

    def run_bse(self, *args, cwd=None, env=None):
        merged = blood_env(self.db)
        if env:
            merged.update(env)
        return subprocess.run(
            [str(self.bse), *args],
            cwd=cwd or ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=merged,
        )

    def make_project(self, tmp: str) -> Path:
        project = Path(tmp) / "gain-demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        shutil.copytree(FIXTURE / "original", project / "original", dirs_exist_ok=True)
        return project

    def swarm(self, project: Path, *args, env=None):
        return self.run_bse("--project", str(project), "swarm", *args, env=env)

    def test_four_workers_keep_budget_and_leases(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            started = self.swarm(project, "start", "--workers", "4", "--limit", "1000")
            self.assertNotIn("unknown command", started.stdout)
            self.assertEqual(started.returncode, 0, started.stdout)
            seed = self.run_bse(
                "--project",
                str(project),
                "budget",
                "reserve",
                "--run",
                "run",
                "--task",
                "seed",
                "--request",
                "seed",
                "--ceiling",
                "200",
                "--limit",
                "1000",
            )
            self.assertEqual(seed.returncode, 0, seed.stdout)
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures = [
                    pool.submit(
                        self.swarm,
                        project,
                        "reserve",
                        "--worker",
                        f"w{i}",
                        "--request",
                        f"req{i}",
                        "--ceiling",
                        "800",
                    )
                    for i in range(4)
                ]
                results = [item.result() for item in futures]
            confirmed = [item for item in results if item.returncode == 0]
            self.assertEqual(len(confirmed), 1, [item.stdout for item in results])
            status = self.run_bse("--project", str(project), "budget", "status", "--run", "run")
            payload = json.loads(status.stdout)
            self.assertLessEqual(payload["reserved"] + payload["billed"], 1000)

    def test_late_epoch_is_rejected_and_usage_is_billed(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            self.assertEqual(self.swarm(project, "start", "--workers", "4").returncode, 0)
            first = self.swarm(project, "lease", "--task", "gain.apply", "--worker", "w1")
            self.assertEqual(first.returncode, 0, first.stdout)
            epoch1 = json.loads(first.stdout)["epoch"]
            reassigned = self.swarm(project, "reassign", "--task", "gain.apply", "--worker", "w2")
            self.assertEqual(reassigned.returncode, 0, reassigned.stdout)
            epoch2 = json.loads(reassigned.stdout)["epoch"]
            self.assertGreater(epoch2, epoch1)
            late = self.swarm(
                project,
                "complete",
                "--task",
                "gain.apply",
                "--worker",
                "w1",
                "--epoch",
                str(epoch1),
                "--actual",
                "40",
            )
            self.assertNotEqual(late.returncode, 0, late.stdout)
            self.assertTrue("STALE_LEASE" in late.stdout or "epoch" in late.stdout.lower(), late.stdout)
            billed = json.loads(self.run_bse("--project", str(project), "budget", "status", "--run", "run").stdout)
            self.assertGreaterEqual(billed["billed"], 40)

    def test_overlapping_write_sets_are_locked(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            self.assertEqual(self.swarm(project, "start", "--workers", "4").returncode, 0)
            first = self.swarm(project, "lock", "--worker", "w1", "--path", "blood/gain.apply")
            self.assertEqual(first.returncode, 0, first.stdout)
            second = self.swarm(project, "lock", "--worker", "w2", "--path", "blood/gain.apply/gain.blood")
            self.assertNotEqual(second.returncode, 0, second.stdout)
            self.assertTrue("CONFLICT" in second.stdout or "lock" in second.stdout.lower(), second.stdout)

    def test_crash_after_commit_does_not_commit_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            self.assertEqual(self.swarm(project, "start", "--workers", "4").returncode, 0)
            crashed = self.swarm(project, "commit", "--task", "gain.apply", env={"BSE_CRASH_AFTER_COMMIT": "1"})
            self.assertNotEqual(crashed.returncode, 0, crashed.stdout)
            recovered = self.swarm(project, "recover")
            self.assertEqual(recovered.returncode, 0, recovered.stdout)
            payload = json.loads(recovered.stdout)
            self.assertEqual(payload["commits"], 1)
            again = self.swarm(project, "commit", "--task", "gain.apply")
            self.assertEqual(again.returncode, 0, again.stdout)
            final = json.loads(self.swarm(project, "status").stdout)
            self.assertEqual(final["commits"], 1)

    def test_abort_keeps_swarm_reservation_until_settle(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            self.assertEqual(self.swarm(project, "start", "--workers", "4", "--limit", "1000").returncode, 0)
            reserved = self.swarm(project, "reserve", "--worker", "w3", "--request", "open", "--ceiling", "300")
            self.assertEqual(reserved.returncode, 0, reserved.stdout)
            reservation = json.loads(reserved.stdout)["id"]
            abort = self.run_bse("--project", str(project), "budget", "abort", "--reservation", reservation)
            self.assertEqual(abort.returncode, 0, abort.stdout)
            status = json.loads(self.run_bse("--project", str(project), "budget", "status", "--run", "run").stdout)
            self.assertEqual(status["reserved"], 300)


if __name__ == "__main__":
    unittest.main()
