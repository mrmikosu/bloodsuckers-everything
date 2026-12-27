import hashlib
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


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


class P20(unittest.TestCase):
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
        return project

    def test_audit_keeps_sources_and_spec_cases_need_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            before = tree_digest(project / "original")
            audited = self.run_bse("--project", str(project), "audit")
            self.assertNotIn("unknown command", audited.stdout)
            self.assertEqual(audited.returncode, 0, audited.stdout)
            payload = json.loads(audited.stdout)
            self.assertEqual(payload["mode"], "audit")
            self.assertFalse(payload["changed"])
            self.assertEqual(tree_digest(project / "original"), before)
            drafted = self.run_bse("--project", str(project), "spec", "init")
            self.assertEqual(drafted.returncode, 0, drafted.stdout)
            blocked = self.run_bse("--project", str(project), "spec", "cases")
            self.assertNotEqual(blocked.returncode, 0, blocked.stdout)
            self.assertIn("BLOCKED", blocked.stdout)
            approved = self.run_bse("--project", str(project), "spec", "approve")
            self.assertEqual(approved.returncode, 0, approved.stdout)
            allowed = self.run_bse("--project", str(project), "spec", "cases")
            self.assertEqual(allowed.returncode, 0, allowed.stdout)
            cases = json.loads(allowed.stdout)
            self.assertTrue(cases["approved"])
            exported = self.run_bse(
                "--project",
                str(project),
                "report",
                "--out",
                str(project / "report"),
            )
            self.assertEqual(exported.returncode, 0, exported.stdout)
            self.assertTrue((project / "report" / "report.json").is_file())
            self.assertEqual(tree_digest(project / "original"), before)


if __name__ == "__main__":
    unittest.main()
