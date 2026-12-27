import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "docs/development/toolchain.lock.json").read_text())
BLOOD = ROOT / ".bse-dev/blood/blood"
PKG = ROOT / "probe/p01"
PIN = ROOT / "tools/p01/pin.py"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + env.get("PATH", "")
    return env


def platform_key() -> str:
    machine = os.uname().machine.lower()
    if sys.platform == "darwin" and machine == "arm64":
        return "darwin-arm64"
    if sys.platform.startswith("linux") and machine in {"x86_64", "amd64"}:
        return "linux-x86_64"
    if sys.platform.startswith("linux") and machine in {"aarch64", "arm64"}:
        return "linux-arm64"
    raise AssertionError("unsupported host")


class P01(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BLOOD.is_file():
            raise unittest.SkipTest("pinned Blood compiler is not installed")
        proc = subprocess.run(
            [str(BLOOD), "pkg", "fetch"],
            cwd=PKG,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if proc.returncode != 0:
            raise AssertionError(proc.stdout)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "blood-db"
        self.db.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_toolchain_mismatch_is_blocked(self):
        proc = subprocess.run(
            [sys.executable, str(PIN), "--expect-version", "0.0.0"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("toolchain change blocked", proc.stdout)

    def test_pinned_compiler_matches_lock(self):
        proc = subprocess.run(
            [sys.executable, str(PIN)],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        key = platform_key()
        self.assertIn(LOCK["blood"][key]["version"].lstrip("v"), proc.stdout)
        db = Path(blood_env(self.db)["BLOOD_DB"]).resolve()
        self.assertFalse(str(db).startswith(str(ROOT.resolve())))

    def test_hello_cli(self):
        self.assertTrue(PKG.is_dir(), "P01 package missing")
        proc = subprocess.run(
            [str(BLOOD), "run", "--", "hello"],
            cwd=PKG,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("hello", proc.stdout.lower())

    def test_jsonl_valid_echo(self):
        req = '{"v":1,"id":"call_1","op":"echo","unit":"p01","args":["ping"],"state":null}\n'
        proc = subprocess.run(
            [str(BLOOD), "run", "--", "jsonl"],
            cwd=PKG,
            input=req,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        reply = json.loads(proc.stdout.splitlines()[0])
        self.assertEqual(reply["id"], "call_1")
        self.assertEqual(reply["outcome"]["kind"], "return")

    def test_jsonl_bad_message_exits_2(self):
        proc = subprocess.run(
            [str(BLOOD), "run", "--", "jsonl"],
            cwd=PKG,
            input="{not-json\n",
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)

    def test_file_roundtrip(self):
        src = Path(self.tmp.name) / "in.txt"
        dst = Path(self.tmp.name) / "out.txt"
        src.write_text("p01-file\n")
        proc = subprocess.run(
            [str(BLOOD), "run", "--", "file", str(src), str(dst)],
            cwd=PKG,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(dst.read_text(), "p01-file\n")

    def test_process_abort_leaves_no_child(self):
        proc = subprocess.run(
            [str(BLOOD), "run", "--", "abort", "2"],
            cwd=PKG,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
            timeout=15,
        )
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("aborted", proc.stdout.lower())
        leftover = subprocess.run(
            ["pgrep", "-f", "/bin/sleep 30"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.assertNotEqual(leftover.returncode, 0, leftover.stdout)

    def test_sqlite_rollback_and_fts(self):
        proc = subprocess.run(
            [str(BLOOD), "test", "-k", "sqlite"],
            cwd=PKG,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("passed", proc.stdout)

    def test_abi_empty_exact_and_small_buffers(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tools/p01/abi.py")],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(self.db),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("small-buffer:1", proc.stdout)
        self.assertIn("replay-same", proc.stdout)


if __name__ == "__main__":
    unittest.main()
