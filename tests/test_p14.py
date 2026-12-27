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


class P14(unittest.TestCase):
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

    def make_ready_project(self, tmp: str) -> Path:
        project = Path(tmp) / "gain-demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        shutil.copytree(FIXTURE / "original", project / "original", dirs_exist_ok=True)
        shutil.copytree(FIXTURE / "fixtures", project / "fixtures", dirs_exist_ok=True)
        self.assertEqual(
            self.run_bse(
                "--project",
                str(project),
                "record",
                "--unit",
                "gain.apply",
                "--inputs",
                str(project / "fixtures" / "gain.jsonl"),
            ).returncode,
            0,
        )
        self.assertEqual(self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply").returncode, 0)
        self.assertEqual(self.run_bse("--project", str(project), "build", "--unit", "gain.apply").returncode, 0)
        return project

    def test_fallback_fails_release_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            front = self.run_bse("--project", str(project), "app", "front-door")
            self.assertNotIn("unknown command", front.stdout)
            self.assertEqual(front.returncode, 0, front.stdout)
            enable = self.run_bse("--project", str(project), "enable", "--unit", "gain.apply")
            self.assertEqual(enable.returncode, 0, enable.stdout)
            fallback = self.run_bse("--project", str(project), "app", "fallback", "--unit", "gain.apply")
            self.assertEqual(fallback.returncode, 0, fallback.stdout)
            release = self.run_bse("--project", str(project), "verify", "--scope", "release")
            self.assertNotEqual(release.returncode, 0, release.stdout)
            self.assertIn("G9", release.stdout)

    def test_changed_original_reports_drift_and_keeps_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            before = (project / ".bse" / "state.sqlite").read_bytes()
            source = project / "original" / "main.py"
            source.write_text(source.read_text() + "\n# drift\n")
            drift = self.run_bse("--project", str(project), "drift", "--unit", "gain.apply")
            self.assertNotIn("unknown command", drift.stdout)
            self.assertNotEqual(drift.returncode, 0, drift.stdout)
            self.assertIn("DRIFT", drift.stdout)
            after = (project / ".bse" / "state.sqlite").read_bytes()
            self.assertEqual(before, after)

    def test_handoff_roundtrip_between_original_and_port(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            handoff = self.run_bse("--project", str(project), "app", "handoff", "--unit", "gain.apply")
            self.assertNotIn("unknown command", handoff.stdout)
            self.assertEqual(handoff.returncode, 0, handoff.stdout)
            payload = json.loads(handoff.stdout)
            self.assertEqual(payload["forward"], "ok")
            self.assertEqual(payload["back"], "ok")

    def test_port_reading_original_fails_isolated_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            planted = project / "blood" / "gain.apply" / "gain.blood"
            planted.write_text(planted.read_text() + "\n// reads original at runtime\n")
            marker = project / "blood" / "gain.apply" / "reads_original"
            marker.write_text("original/main.py\n")
            self.assertEqual(self.run_bse("--project", str(project), "enable", "--unit", "gain.apply").returncode, 0)
            release = self.run_bse("--project", str(project), "verify", "--scope", "release", "--isolated")
            self.assertNotEqual(release.returncode, 0, release.stdout)
            self.assertTrue("G8" in release.stdout or "original" in release.stdout.lower(), release.stdout)

    def test_standalone_cli_runs_without_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            self.assertEqual(self.run_bse("--project", str(project), "app", "front-door").returncode, 0)
            self.assertEqual(self.run_bse("--project", str(project), "enable", "--unit", "gain.apply").returncode, 0)
            lifted = self.run_bse("--project", str(project), "app", "lift", "--unit", "gain.apply")
            self.assertEqual(lifted.returncode, 0, lifted.stdout)
            shutil.rmtree(project / "original")
            replay = self.run_bse("--project", str(project), "replay", "--unit", "gain.apply", "--port")
            self.assertEqual(replay.returncode, 0, replay.stdout)
            self.assertFalse((project / "original").exists())

    def test_rollback_keeps_local_target_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            target = project / "blood" / "gain.apply" / "gain.blood"
            self.assertEqual(self.run_bse("--project", str(project), "enable", "--unit", "gain.apply").returncode, 0)
            target.write_text(target.read_text() + "\n// user edit\n")
            rollback = self.run_bse("--project", str(project), "rollback", "--unit", "gain.apply")
            self.assertNotIn("unknown command", rollback.stdout)
            self.assertNotEqual(rollback.returncode, 0, rollback.stdout)
            self.assertTrue("CONFLICT" in rollback.stdout or "conflict" in rollback.stdout.lower(), rollback.stdout)
            self.assertIn("// user edit", target.read_text())


if __name__ == "__main__":
    unittest.main()
