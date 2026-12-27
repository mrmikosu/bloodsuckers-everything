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


class P05(unittest.TestCase):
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

    def test_triple_record_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            first = self.run_bse(
                "--project",
                str(project),
                "record",
                "--unit",
                "gain.apply",
                "--inputs",
                str(project / "fixtures" / "gain.jsonl"),
            )
            self.assertEqual(first.returncode, 0, first.stdout)
            second = self.run_bse(
                "--project",
                str(project),
                "record",
                "--unit",
                "gain.apply",
                "--inputs",
                str(project / "fixtures" / "gain.jsonl"),
            )
            self.assertEqual(second.returncode, 0, second.stdout)
            third = self.run_bse(
                "--project",
                str(project),
                "record",
                "--unit",
                "gain.apply",
                "--inputs",
                str(project / "fixtures" / "gain.jsonl"),
            )
            self.assertEqual(third.returncode, 0, third.stdout)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(second.stdout, third.stdout)
            self.assertIn("case_gain_01", first.stdout)

    def test_replay_matches_reference_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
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
            replay = self.run_bse("--project", str(project), "replay", "--unit", "gain.apply")
            self.assertEqual(replay.returncode, 0, replay.stdout)
            self.assertIn("[1.0,-0.5]", replay.stdout.replace(" ", ""))

    def test_wrong_last_list_position_reports_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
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
            diff = self.run_bse(
                "--project",
                str(project),
                "diff",
                "--unit",
                "gain.apply",
                "--case",
                "case_gain_01",
                "--",
                "python3",
                "wrong_last.py",
            )
            self.assertNotEqual(diff.returncode, 0, diff.stdout)
            self.assertIn("DIFF_FAILED", diff.stdout)
            self.assertIn("[1]", diff.stdout)

    def test_double_file_write_fails_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            record = self.run_bse(
                "--project",
                str(project),
                "record",
                "--unit",
                "gain.save",
                "--inputs",
                str(project / "fixtures" / "gain.jsonl"),
            )
            self.assertEqual(record.returncode, 0, record.stdout)
            diff = self.run_bse(
                "--project",
                str(project),
                "diff",
                "--unit",
                "gain.save",
                "--case",
                "case_gain_file",
                "--",
                "python3",
                "double_write.py",
            )
            self.assertNotEqual(diff.returncode, 0, diff.stdout)
            self.assertTrue("GATE_FAILED" in diff.stdout or "DIFF_FAILED" in diff.stdout, diff.stdout)
            self.assertIn("factor.txt", diff.stdout)

    def test_empty_suite_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            proc = self.run_bse("--project", str(project), "replay", "--unit", "gain.apply")
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("BLOCKED", proc.stdout)
            self.assertNotIn("unknown command", proc.stdout)


if __name__ == "__main__":
    unittest.main()
