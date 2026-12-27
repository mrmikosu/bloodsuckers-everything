import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bse"
BLOOD = ROOT / ".bse-dev/blood/blood"
GAIN = ROOT / "tests/fixtures/gain_demo"
CYCLE = ROOT / "tests/fixtures/cycle_demo"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    return env


class P07(unittest.TestCase):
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

    def make_project(self, tmp: str, fixture: Path) -> Path:
        project = Path(tmp) / "demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        shutil.copytree(fixture / "original", project / "original", dirs_exist_ok=True)
        return project

    def plan_units(self, project: Path) -> list[str]:
        analyze = self.run_bse("--project", str(project), "analyze")
        self.assertEqual(analyze.returncode, 0, analyze.stdout)
        self.assertNotIn("unknown command", analyze.stdout)
        plan = self.run_bse("--project", str(project), "plan")
        self.assertEqual(plan.returncode, 0, plan.stdout)
        self.assertNotIn("unknown command", plan.stdout)
        lines = [line.strip() for line in plan.stdout.splitlines() if line.strip()]
        self.assertTrue(lines, plan.stdout)
        return lines

    def test_identical_inputs_keep_the_same_plan_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp, GAIN)
            first = self.plan_units(project)
            second = self.plan_units(project)
            self.assertEqual(first, second)
            joined = "\n".join(first)
            self.assertIn("apply", joined)

    def test_recursive_group_is_one_plan_unit(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp, CYCLE)
            units = self.plan_units(project)
            self.assertEqual(len(units), 1, units)
            self.assertIn("even", units[0])
            self.assertIn("odd", units[0])

    def test_worth_it_stays_unknown_without_speedup_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp, GAIN)
            shutil.copytree(GAIN / "fixtures", project / "fixtures", dirs_exist_ok=True)
            sample = str(project / "fixtures" / "sample.json")
            profile = self.run_bse(
                "--project",
                str(project),
                "profile",
                "--",
                "python3",
                "main.py",
                "--fixture",
                sample,
            )
            self.assertEqual(profile.returncode, 0, profile.stdout)
            self.assertIn("profile", profile.stdout)
            worth = self.run_bse(
                "--project",
                str(project),
                "worth-it",
                "--",
                "python3",
                "main.py",
                "--fixture",
                sample,
            )
            self.assertEqual(worth.returncode, 0, worth.stdout)
            self.assertIn("unbekannt", worth.stdout)


if __name__ == "__main__":
    unittest.main()
