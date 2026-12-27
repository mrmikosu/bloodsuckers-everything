import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bse"
BLOOD = ROOT / ".bse-dev/blood/blood"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    return env


class P02(unittest.TestCase):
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

    def test_unknown_config_key_names_the_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            init = self.run_bse("init", str(project))
            self.assertEqual(init.returncode, 0, init.stdout)
            cfg = project / "bse.yaml"
            cfg.write_text(cfg.read_text() + "\nextra_flag: true\n")
            proc = self.run_bse("--project", str(project), "doctor")
            self.assertEqual(proc.returncode, 2, proc.stdout)
            self.assertIn("extra_flag", proc.stdout)
            self.assertIn("CONFIG_ERROR", proc.stdout)

    def test_init_is_reproducible_and_keeps_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            first = self.run_bse("init", str(project))
            self.assertEqual(first.returncode, 0, first.stdout)
            marker = project / "original" / "keep.txt"
            marker.write_text("keep-me\n")
            before = {
                "yaml": (project / "bse.yaml").read_text(),
                "lock": (project / "bse.lock.json").read_text(),
                "db": (project / ".bse" / "state.sqlite").read_bytes(),
            }
            second = self.run_bse("init", str(project))
            self.assertEqual(second.returncode, 0, second.stdout)
            self.assertEqual((project / "bse.yaml").read_text(), before["yaml"])
            self.assertEqual((project / "bse.lock.json").read_text(), before["lock"])
            self.assertEqual((project / ".bse" / "state.sqlite").read_bytes(), before["db"])
            self.assertEqual(marker.read_text(), "keep-me\n")
            self.assertTrue((project / "blood").is_dir())
            self.assertTrue((project / "original").is_dir())

    def test_doctor_reports_toolchain(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            init = self.run_bse("init", str(project))
            self.assertEqual(init.returncode, 0, init.stdout)
            proc = self.run_bse("--project", str(project), "--format", "json", "doctor")
            self.assertEqual(proc.returncode, 0, proc.stdout)
            report = json.loads(proc.stdout)
            ids = {row["id"]: row for row in report["checks"]}
            self.assertEqual(ids["blood"]["status"], "available")
            self.assertIn("0.0.24", ids["blood"]["version"])
            self.assertEqual(ids["config"]["status"], "available")

    def test_help_lists_registered_commands(self):
        proc = self.run_bse("--help")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("init", proc.stdout)
        self.assertIn("doctor", proc.stdout)

    def test_doctor_finds_project_from_working_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            nested = project / "original"
            proc = self.run_bse("--format", "json", "doctor", cwd=nested)
            self.assertEqual(proc.returncode, 0, proc.stdout)
            report = json.loads(proc.stdout)
            ids = {row["id"]: row for row in report["checks"]}
            self.assertEqual(ids["config"]["status"], "available")
            self.assertEqual(ids["config"]["detail"], "gain-demo")

    def test_doctor_honors_explicit_config_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            alt = Path(tmp) / "other.yaml"
            alt.write_text((project / "bse.yaml").read_text() + "\nextra_flag: true\n")
            proc = self.run_bse("--project", str(project), "--config", str(alt), "doctor")
            self.assertEqual(proc.returncode, 2, proc.stdout)
            self.assertIn("extra_flag", proc.stdout)

    def test_init_quotes_yaml_significant_project_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "true"
            proc = self.run_bse("init", str(project))
            self.assertEqual(proc.returncode, 0, proc.stdout)
            text = (project / "bse.yaml").read_text()
            self.assertIn('name: "true"', text)
            doctor = self.run_bse("--project", str(project), "--format", "json", "doctor")
            self.assertEqual(doctor.returncode, 0, doctor.stdout)
            report = json.loads(doctor.stdout)
            ids = {row["id"]: row for row in report["checks"]}
            self.assertEqual(ids["config"]["detail"], "true")

    def test_heartbeat_must_stay_below_half_lease(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            cfg = project / "bse.yaml"
            text = cfg.read_text().replace("heartbeat_s: 20", "heartbeat_s: 50")
            cfg.write_text(text)
            proc = self.run_bse("--project", str(project), "doctor")
            self.assertEqual(proc.returncode, 2, proc.stdout)
            self.assertIn("execution.heartbeat_s", proc.stdout)


if __name__ == "__main__":
    unittest.main()
