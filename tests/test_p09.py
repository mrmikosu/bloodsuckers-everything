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


class P09(unittest.TestCase):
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
        return project

    def test_hardcoded_visible_port_fails_hidden_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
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
            self.assertNotIn("unknown command", fuzz.stdout)
            self.assertEqual(self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply").returncode, 0)
            shutil.copy(FIXTURE / "blood" / "hardcoded_gain.blood", project / "blood" / "gain.apply" / "gain.blood")
            self.assertEqual(self.run_bse("--project", str(project), "build", "--unit", "gain.apply").returncode, 0)
            visible = self.run_bse(
                "--project",
                str(project),
                "replay",
                "--unit",
                "gain.apply",
                "--case",
                "case_gain_01",
                "--port",
            )
            self.assertEqual(visible.returncode, 0, visible.stdout)
            verify = self.run_bse("--project", str(project), "verify", "--scope", "unit", "--unit", "gain.apply")
            self.assertNotEqual(verify.returncode, 0, verify.stdout)
            self.assertTrue("G4" in verify.stdout or "G6" in verify.stdout, verify.stdout)

    def test_required_mutation_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
            self.assertEqual(self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply").returncode, 0)
            self.assertEqual(self.run_bse("--project", str(project), "build", "--unit", "gain.apply").returncode, 0)
            mutate = self.run_bse("--project", str(project), "mutate", "--unit", "gain.apply")
            self.assertEqual(mutate.returncode, 0, mutate.stdout)
            self.assertNotIn("unknown command", mutate.stdout)
            self.assertIn("killed", mutate.stdout)

    def test_hidden_cases_are_omitted_from_case_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_recorded_project(tmp)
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
            listing = self.run_bse("--project", str(project), "cases", "--unit", "gain.apply", "--stats")
            self.assertEqual(listing.returncode, 0, listing.stdout)
            self.assertNotIn("unknown command", listing.stdout)
            self.assertIn("visible", listing.stdout)
            self.assertIn("hidden", listing.stdout)
            self.assertNotIn("[1.0,-0.5]", listing.stdout.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
