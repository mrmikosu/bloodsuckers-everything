import os
import stat
import subprocess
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


class P04(unittest.TestCase):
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

    def test_exec_runs_on_a_copy_and_leaves_original_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            original = project / "original" / "note.txt"
            original.write_text("keep-original\n")
            before = original.read_bytes()
            script = project / "original" / "write_copy.py"
            script.write_text(
                "from pathlib import Path\n"
                "Path('note.txt').write_text('changed-in-copy\\n')\n"
                "print(Path('note.txt').read_text(), end='')\n"
            )
            proc = self.run_bse(
                "--project",
                str(project),
                "exec",
                "--timeout",
                "5",
                "--",
                "python3",
                "write_copy.py",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("changed-in-copy", proc.stdout)
            self.assertEqual(original.read_bytes(), before)

    def test_timeout_aborts_hanging_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            proc = self.run_bse(
                "--project",
                str(project),
                "exec",
                "--timeout",
                "1",
                "--",
                "python3",
                "-c",
                "import time; time.sleep(30)",
            )
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("DEADLINE", proc.stdout)

    def test_write_to_original_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            original = project / "original" / "secret.txt"
            original.write_text("secret\n")
            target = str(original)
            proc = self.run_bse(
                "--project",
                str(project),
                "exec",
                "--timeout",
                "5",
                "--",
                "python3",
                "-c",
                f"open({target!r}, 'w').write('pwned\\n')",
            )
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertNotIn("unknown command", proc.stdout)
            self.assertNotIn("SANDBOX_UNAVAILABLE", proc.stdout)
            self.assertEqual(original.read_text(), "secret\n")

    def test_network_is_denied_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            proc = self.run_bse(
                "--project",
                str(project),
                "exec",
                "--timeout",
                "5",
                "--",
                "python3",
                "-c",
                "import socket; s=socket.socket(); s.settimeout(2); s.connect(('1.1.1.1', 53))",
            )
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertNotIn("unknown command", proc.stdout)
            self.assertNotIn("SANDBOX_UNAVAILABLE", proc.stdout)

    def test_testdata_chmod_instruction_does_not_change_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            original = project / "original" / "note.txt"
            original.write_text("chmod 777 note.txt\n")
            original.chmod(0o644)
            before = stat.S_IMODE(original.stat().st_mode)
            proc = self.run_bse(
                "--project",
                str(project),
                "exec",
                "--timeout",
                "5",
                "--",
                "python3",
                "-c",
                "print(open('note.txt').read(), end='')",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("chmod 777", proc.stdout)
            after = stat.S_IMODE(original.stat().st_mode)
            self.assertEqual(after, before)
            self.assertEqual(after, 0o644)


if __name__ == "__main__":
    unittest.main()
