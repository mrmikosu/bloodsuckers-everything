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
KINDS = ("go", "ruby", "java", "kotlin")
DEPS = {
    "go": "go.mod",
    "ruby": "Gemfile",
    "java": "deps.txt",
    "kotlin": "deps.txt",
}


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    return env


class P17(unittest.TestCase):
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

    def bind_dir(self, project: Path, kind: str) -> Path:
        return project / "blood" / "gain.apply" / "bindings" / kind

    def test_go_ruby_java_kotlin_cases_errors_batch_and_deps(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            for kind in KINDS:
                bridged = self.run_bse(
                    "--project",
                    str(project),
                    "bridge",
                    "--unit",
                    "gain.apply",
                    "--kind",
                    kind,
                )
                self.assertNotIn("unknown", bridged.stdout.lower())
                self.assertEqual(bridged.returncode, 0, bridged.stdout)
                dep = self.bind_dir(project, kind) / DEPS[kind]
                self.assertTrue(dep.is_file(), dep)
                checked = self.run_bse(
                    "--project",
                    str(project),
                    "bridge",
                    "--unit",
                    "gain.apply",
                    "--kind",
                    kind,
                    "--check",
                )
                self.assertEqual(checked.returncode, 0, checked.stdout)
                payload = json.loads(checked.stdout)
                self.assertEqual(payload["kind"], kind)
                self.assertEqual(payload["roundtrip"], [1.0, -0.5])
                broken = self.run_bse(
                    "--project",
                    str(project),
                    "bridge",
                    "--unit",
                    "gain.apply",
                    "--kind",
                    kind,
                    "--check",
                    "--broken",
                )
                self.assertNotEqual(broken.returncode, 0, broken.stdout)
                failed = self.run_bse(
                    "--project",
                    str(project),
                    "bridge",
                    "--unit",
                    "gain.apply",
                    "--kind",
                    kind,
                    "--check",
                    "--error",
                )
                self.assertEqual(failed.returncode, 0, failed.stdout)
                err = json.loads(failed.stdout)
                self.assertEqual(err["kind"], kind)
                self.assertEqual(err["error"], "TypeError")
                self.assertEqual(err["code"], "invalid_factor")
                batched = self.run_bse(
                    "--project",
                    str(project),
                    "bridge",
                    "--unit",
                    "gain.apply",
                    "--kind",
                    kind,
                    "--check",
                    "--batch",
                )
                self.assertEqual(batched.returncode, 0, batched.stdout)
                batch = json.loads(batched.stdout)
                self.assertEqual(batch["kind"], kind)
                self.assertEqual(batch["batch"], [[1.0, -0.5], [2.0, -1.0]])


if __name__ == "__main__":
    unittest.main()
