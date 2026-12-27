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


class P06(unittest.TestCase):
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

    def test_manual_port_matches_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            bridge = self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply")
            self.assertEqual(bridge.returncode, 0, bridge.stdout)
            build = self.run_bse("--project", str(project), "build", "--unit", "gain.apply")
            self.assertEqual(build.returncode, 0, build.stdout)
            replay = self.run_bse("--project", str(project), "replay", "--unit", "gain.apply", "--port")
            self.assertEqual(replay.returncode, 0, replay.stdout)
            self.assertIn("[1.0,-0.5]", replay.stdout.replace(" ", ""))

    def test_wrong_control_port_fails_at_index_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            self.assertEqual(self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply").returncode, 0)
            shutil.copy(FIXTURE / "blood" / "wrong_gain.blood", project / "blood" / "gain.apply" / "gain.blood")
            self.assertEqual(self.run_bse("--project", str(project), "build", "--unit", "gain.apply").returncode, 0)
            diff = self.run_bse(
                "--project",
                str(project),
                "diff",
                "--unit",
                "gain.apply",
                "--case",
                "case_gain_01",
                "--port",
            )
            self.assertNotEqual(diff.returncode, 0, diff.stdout)
            self.assertIn("DIFF_FAILED", diff.stdout)
            self.assertIn("[1]", diff.stdout)

    def test_correct_port_passes_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            self.assertEqual(self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply").returncode, 0)
            self.assertEqual(self.run_bse("--project", str(project), "build", "--unit", "gain.apply").returncode, 0)
            gate = self.run_bse("--project", str(project), "gate", "--unit", "gain.apply")
            self.assertEqual(gate.returncode, 0, gate.stdout)
            self.assertIn("PASS", gate.stdout)
            self.assertNotIn("unknown command", gate.stdout)


if __name__ == "__main__":
    unittest.main()
