import json
import os
import shutil
import subprocess
import tempfile
import unittest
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


class P12(unittest.TestCase):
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

    def make_recorded_project(self, tmp: str) -> Path:
        project = Path(tmp) / "gain-demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        shutil.copytree(FIXTURE / "original", project / "original", dirs_exist_ok=True)
        shutil.copytree(FIXTURE / "fixtures", project / "fixtures", dirs_exist_ok=True)
        record = self.run_bse(
            "--project",
            str(project),
            "record",
            "--unit",
            "gain.apply",
            "--inputs",
            str(project / "fixtures" / "gain.jsonl"),
        )
        self.assertEqual(record.returncode, 0, record.stdout)
        return project

    def test_faulty_first_attempt_is_corrected(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            result = self.run_bse(
                "--project",
                str(project),
                "migrate",
                "--unit",
                "gain.apply",
                "--fault-first",
            )
            self.assertNotIn("unknown command", result.stdout)
            self.assertEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertGreaterEqual(payload["attempts"], 2)
            self.assertEqual(payload["state"], "completed")
            self.assertTrue(payload.get("fingerprint"))
            replay = self.run_bse("--project", str(project), "replay", "--unit", "gain.apply", "--port")
            self.assertEqual(replay.returncode, 0, replay.stdout)

    def test_stagnating_order_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            result = self.run_bse(
                "--project",
                str(project),
                "migrate",
                "--unit",
                "gain.apply",
                "--stagnate",
            )
            self.assertNotIn("unknown command", result.stdout)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertTrue(
                "stagnat" in result.stdout.lower() or "BLOCKED" in result.stdout,
                result.stdout,
            )

    def test_pause_blocks_new_work_until_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            pause = self.run_bse("--project", str(project), "pause")
            self.assertNotIn("unknown command", pause.stdout)
            self.assertEqual(pause.returncode, 0, pause.stdout)
            blocked = self.run_bse("--project", str(project), "migrate", "--unit", "gain.apply")
            self.assertNotEqual(blocked.returncode, 0, blocked.stdout)
            resume = self.run_bse("--project", str(project), "resume")
            self.assertEqual(resume.returncode, 0, resume.stdout)
            done = self.run_bse("--project", str(project), "migrate", "--unit", "gain.apply")
            self.assertEqual(done.returncode, 0, done.stdout)


if __name__ == "__main__":
    unittest.main()
