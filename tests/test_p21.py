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
    env["BSE_BENCH_WARMUP"] = "1"
    env["BSE_BENCH_RUNS"] = "4"
    return env


class P21(unittest.TestCase):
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

    def test_bench_reports_raw_paired_measurements(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            missing = self.run_bse("--project", str(project), "bench", "--unit", "gain.apply")
            self.assertNotIn("unknown command", missing.stdout)
            self.assertEqual(missing.returncode, 0, missing.stdout)
            payload = json.loads(missing.stdout)
            self.assertEqual(payload["unit"], "gain.apply")
            self.assertIn("cold", payload)
            self.assertIn("warm", payload)
            self.assertGreaterEqual(len(payload["raw"]), 4)
            self.assertIn("median_ns", payload["warm"])
            self.assertIn("p95_ns", payload["warm"])
            self.assertNotEqual(payload.get("cost"), 0)
            self.assertEqual(payload["batch"], [1, 2, 4, 8])
            self.assertIn(payload["advantage"], ("unknown", "faster", "slower", "inconclusive"))
            matrix = self.run_bse("--project", str(project), "bench", "--unit", "gain.apply", "--matrix")
            self.assertEqual(matrix.returncode, 0, matrix.stdout)
            status = json.loads(matrix.stdout)
            self.assertIn("macos-arm64", status["platforms"])
            self.assertIn("linux-x86_64", status["platforms"])


if __name__ == "__main__":
    unittest.main()
