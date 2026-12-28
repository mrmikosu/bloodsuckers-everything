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
    env["BSE_OFFLINE"] = "1"
    return env


class P22(unittest.TestCase):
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
        self.assertEqual(self.run_bse("--project", str(project), "bridge", "--unit", "gain.apply").returncode, 0)
        self.assertEqual(self.run_bse("--project", str(project), "build", "--unit", "gain.apply").returncode, 0)
        return project

    def test_release_inventories_licenses_restore_offline_and_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_ready_project(tmp)
            source = (project / "original" / "main.py").read_bytes()
            missing = self.run_bse("--project", str(project), "release")
            self.assertNotIn("unknown command", missing.stdout)
            shutil.rmtree(project / "original")
            released = self.run_bse("--project", str(project), "release")
            self.assertEqual(released.returncode, 0, released.stdout)
            payload = json.loads(released.stdout)
            self.assertFalse(payload["functional_parity"])
            self.assertEqual(payload["restore"], "pass")
            self.assertEqual(payload["offline"], "pass")
            self.assertEqual(payload["install"]["blood"], "0.0.24")
            licenses = {row["path"]: row for row in payload["licenses"]}
            self.assertIn("LICENSE", licenses)
            self.assertEqual(licenses["LICENSE"]["id"], "MIT")
            self.assertIn("licenses/blood-LICENSE", licenses)
            self.assertIn("licenses/zword-LICENSE", licenses)
            platforms = payload["platforms"]
            self.assertIn(platforms["macos-arm64"], ("local", "evidenced", "unchecked"))
            self.assertEqual(platforms["linux-arm64"], "unchecked")
            self.assertEqual(platforms["windows-x86_64"], "experimental")
            self.assertNotEqual(platforms["linux-x86_64"], "verified")
            self.assertTrue(payload["gaps"])
            joined = " ".join(payload["gaps"]).lower()
            self.assertTrue("parity" in joined or "parität" in joined or "paritaet" in joined)
            self.assertNotIn("cancelled", joined)
            self.assertFalse((project / "original").exists())
            self.assertEqual(source, (FIXTURE / "original" / "main.py").read_bytes())

    def test_release_blocks_without_recorded_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            shutil.copytree(FIXTURE / "original", project / "original", dirs_exist_ok=True)
            blocked = self.run_bse("--project", str(project), "release")
            self.assertNotIn("unknown command", blocked.stdout)
            self.assertNotEqual(blocked.returncode, 0, blocked.stdout)
            self.assertTrue("BLOCKED" in blocked.stdout or "blocked" in blocked.stdout.lower(), blocked.stdout)


if __name__ == "__main__":
    unittest.main()
