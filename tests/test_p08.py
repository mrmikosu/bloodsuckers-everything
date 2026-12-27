import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bse"
BLOOD = ROOT / ".bse-dev/blood/blood"
ZWORD = ROOT / ".bse-dev/zword/zword"
SOURCE = ROOT / "tests/fixtures/native_probe/probe.c"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = (
        str(BLOOD.parent)
        + os.pathsep
        + str(ZWORD.parent)
        + os.pathsep
        + env.get("PATH", "")
    )
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    env["BSE_ZWORD"] = str(ZWORD)
    return env


class P08(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BLOOD.is_file() or not ZWORD.is_file():
            raise unittest.SkipTest("pinned Blood or Zword is not installed")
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

    def make_native_project(self, tmp: str) -> tuple[Path, Path]:
        project = Path(tmp) / "native-demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        binary = project / "original" / "probe"
        compiled = subprocess.run(
            ["clang", "-O0", "-g", str(SOURCE), "-o", str(binary)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.assertEqual(compiled.returncode, 0, compiled.stdout)
        return project, binary

    def test_lookup_and_decompile_match_known_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, binary = self.make_native_project(tmp)
            lookup = self.run_bse(
                "--project",
                str(project),
                "native",
                "lookup",
                "--path",
                str(binary),
                "--name",
                "bse_probe",
            )
            self.assertEqual(lookup.returncode, 0, lookup.stdout)
            self.assertNotIn("unknown command", lookup.stdout)
            self.assertIn("bse_probe", lookup.stdout)
            missing = self.run_bse(
                "--project",
                str(project),
                "native",
                "lookup",
                "--path",
                str(binary),
                "--name",
                "bse_invented_symbol_zzx7q",
            )
            self.assertEqual(missing.returncode, 0, missing.stdout)
            payload = json.loads(missing.stdout)
            self.assertEqual(payload.get("total"), 0)
            inspect = self.run_bse(
                "--project",
                str(project),
                "native",
                "inspect",
                "--path",
                str(binary),
                "--name",
                "bse_probe",
            )
            self.assertEqual(inspect.returncode, 0, inspect.stdout)
            self.assertTrue("0xd" in inspect.stdout or "+ 13" in inspect.stdout, inspect.stdout)

    def test_partial_sweep_resumes_without_duplicate_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, binary = self.make_native_project(tmp)
            first = self.run_bse(
                "--project",
                str(project),
                "native",
                "sweep",
                "--path",
                str(binary),
                "--limit",
                "1",
            )
            self.assertEqual(first.returncode, 0, first.stdout)
            first_doc = json.loads(first.stdout)
            self.assertGreater(first_doc.get("pending", 0), 0, first.stdout)
            self.assertIn("gap", first.stdout)
            resume = self.run_bse(
                "--project",
                str(project),
                "native",
                "sweep",
                "--path",
                str(binary),
                "--resume",
            )
            self.assertEqual(resume.returncode, 0, resume.stdout)
            resume_doc = json.loads(resume.stdout)
            self.assertEqual(resume_doc.get("pending"), 0, resume.stdout)
            names = resume_doc.get("names", [])
            self.assertEqual(len(names), len(set(names)), names)
            self.assertTrue(any("bse_probe" in name for name in names), names)

    def test_invalid_cursor_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            project, binary = self.make_native_project(tmp)
            sweep = self.run_bse(
                "--project",
                str(project),
                "native",
                "sweep",
                "--path",
                str(binary),
            )
            self.assertEqual(sweep.returncode, 0, sweep.stdout)
            bad = self.run_bse(
                "--project",
                str(project),
                "native",
                "page",
                "--path",
                str(binary),
                "--sweep",
                "deadbeef",
                "--offset",
                "0",
            )
            self.assertNotEqual(bad.returncode, 0, bad.stdout)
            self.assertNotIn("unknown command", bad.stdout)
            self.assertTrue(
                "INVALID" in bad.stdout or "cursor" in bad.stdout.lower() or "sweep" in bad.stdout.lower(),
                bad.stdout,
            )
            self.assertNotIn("_bse_probe", bad.stdout)


if __name__ == "__main__":
    unittest.main()
