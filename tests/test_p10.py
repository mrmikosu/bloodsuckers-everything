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


class P10(unittest.TestCase):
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

    def export_task(self, project: Path) -> dict:
        exported = self.run_bse("--project", str(project), "task", "export", "--unit", "gain.apply")
        self.assertEqual(exported.returncode, 0, exported.stdout)
        self.assertNotIn("unknown command", exported.stdout)
        return json.loads(exported.stdout)

    def run_adapter(self, project: Path, adapter: str) -> dict:
        proc = self.run_bse(
            "--project",
            str(project),
            "task",
            "run",
            "--unit",
            "gain.apply",
            "--adapter",
            adapter,
            "--ceiling",
            "8000",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertNotIn("unknown command", proc.stdout)
        return json.loads(proc.stdout)

    def test_same_task_has_identical_obligations_and_result_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            task = self.export_task(project)
            self.assertEqual(task["unit"], "gain.apply")
            self.assertIn("obligations", task)
            results = [self.run_adapter(project, name) for name in ("manual", "cli", "api")]
            keys = [sorted(item.keys()) for item in results]
            self.assertEqual(keys[0], keys[1])
            self.assertEqual(keys[1], keys[2])
            for item in results:
                self.assertEqual(item["obligations"], task["obligations"])
                self.assertEqual(item["unit"], "gain.apply")
                self.assertIn(item["status"], ("proposed", "no_change", "blocked"))

    def test_second_adapter_continues_without_prior_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            first = self.run_adapter(project, "local")
            second = self.run_bse(
                "--project",
                str(project),
                "task",
                "run",
                "--unit",
                "gain.apply",
                "--adapter",
                "api",
                "--ceiling",
                "8000",
            )
            self.assertEqual(second.returncode, 0, second.stdout)
            payload = json.loads(second.stdout)
            self.assertEqual(payload["adapter"], "api")
            self.assertNotIn("chat", payload)
            self.assertNotIn(first.get("request_id", "missing-first"), json.dumps(payload.get("context", {})))
            self.assertEqual(payload["unit"], "gain.apply")


if __name__ == "__main__":
    unittest.main()
