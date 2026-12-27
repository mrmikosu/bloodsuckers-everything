import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bse"
BLOOD = ROOT / ".bse-dev/blood/blood"
FIXTURE = ROOT / "tests/fixtures/http_demo"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    return env


class P15(unittest.TestCase):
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
        project = Path(tmp) / "http-demo"
        self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
        shutil.copytree(FIXTURE, project / "original", dirs_exist_ok=True)
        return project

    def start_server(self, project: Path):
        proc = subprocess.Popen(
            ["python3", str(project / "original" / "server.py")],
            cwd=project / "original",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(100):
            try:
                urlopen("http://127.0.0.1:8765/gain", timeout=0.2).read()
                return proc
            except Exception:
                if proc.poll() is not None:
                    err = proc.stderr.read() if proc.stderr else ""
                    raise AssertionError(f"local test server exited: {err}")
                time.sleep(0.1)
        err = ""
        if proc.stderr:
            proc.kill()
            err = proc.stderr.read()
        else:
            proc.kill()
        raise AssertionError(f"local test server did not start: {err}")

    def test_changed_http_body_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            server = self.start_server(project)
            try:
                capture = self.run_bse(
                    "--project",
                    str(project),
                    "app",
                    "capture",
                    "--service",
                    "http://127.0.0.1:8765",
                )
                self.assertNotIn("unknown command", capture.stdout)
                self.assertEqual(capture.returncode, 0, capture.stdout)
                replay = self.run_bse("--project", str(project), "app", "replay")
                self.assertEqual(replay.returncode, 0, replay.stdout)
                mutated = self.run_bse(
                    "--project",
                    str(project),
                    "app",
                    "replay",
                    "--mutate-body",
                    "value",
                )
                self.assertNotEqual(mutated.returncode, 0, mutated.stdout)
                self.assertTrue("DIFF_FAILED" in mutated.stdout or "body" in mutated.stdout.lower(), mutated.stdout)
            finally:
                server.kill()
                server.wait()

    def test_write_replay_runs_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            state = project / "original" / "state.json"
            if state.exists():
                state.unlink()
            server = self.start_server(project)
            try:
                first = self.run_bse(
                    "--project",
                    str(project),
                    "app",
                    "write",
                    "--service",
                    "http://127.0.0.1:8765",
                    "--id",
                    "write-1",
                )
                self.assertEqual(first.returncode, 0, first.stdout)
                second = self.run_bse(
                    "--project",
                    str(project),
                    "app",
                    "write",
                    "--service",
                    "http://127.0.0.1:8765",
                    "--id",
                    "write-1",
                )
                self.assertEqual(second.returncode, 0, second.stdout)
                payload = json.loads(state.read_text())
                self.assertEqual(payload["writes"], 1)
            finally:
                server.kill()
                server.wait()

    def test_wrong_dependency_order_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            result = self.run_bse(
                "--project",
                str(project),
                "app",
                "replay",
                "--order",
                "write,read",
            )
            self.assertNotIn("unknown command", result.stdout)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertTrue("order" in result.stdout.lower() or "BLOCKED" in result.stdout, result.stdout)


if __name__ == "__main__":
    unittest.main()
