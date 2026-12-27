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


def frame(payload: dict) -> bytes:
    body = json.dumps(payload, separators=(",", ":")).encode()
    return f"Content-Length: {len(body)}\r\n\r\n".encode() + body


def read_frame(stream) -> dict:
    headers = {}
    while True:
        line = stream.readline()
        if not line:
            raise AssertionError("MCP server closed stdout")
        if line in (b"\r\n", b"\n"):
            break
        key, _, value = line.decode().partition(":")
        headers[key.strip().lower()] = value.strip()
    length = int(headers["content-length"])
    body = stream.read(length)
    return json.loads(body.decode())


class P19(unittest.TestCase):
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

    def start_mcp(self, project: Path):
        proc = subprocess.Popen(
            [str(self.bse), "--project", str(project), "mcp", "--transport", "stdio"],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=blood_env(self.db),
        )
        def _stop():
            if proc.poll() is None:
                proc.kill()
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None:
                    stream.close()

        self.addCleanup(_stop)
        return proc

    def rpc(self, proc, payload: dict) -> dict:
        proc.stdin.write(frame(payload))
        proc.stdin.flush()
        if "id" not in payload:
            return {}
        return read_frame(proc.stdout)

    def handshake(self, proc):
        init = self.rpc(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "p19", "version": "0"},
                },
            },
        )
        self.assertEqual(init["result"]["serverInfo"]["name"], "bse")
        self.rpc(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        listed = self.rpc(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [item["name"] for item in listed["result"]["tools"]]
        self.assertIn("bse_task", names)
        self.assertIn("bse_write", names)
        self.assertIn("bse_result", names)
        return listed

    def test_mcp_task_write_and_stale_cursor(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            unknown = self.run_bse("--project", str(project), "mcp", "--transport", "stdio")
            self.assertNotIn("unknown command", unknown.stdout)
            cli = self.run_bse(
                "--project",
                str(project),
                "task",
                "run",
                "--unit",
                "gain.apply",
                "--adapter",
                "cli",
                "--ceiling",
                "8000",
            )
            self.assertEqual(cli.returncode, 0, cli.stdout)
            cli_payload = json.loads(cli.stdout)
            proc = self.start_mcp(project)
            self.handshake(proc)
            enabled = self.rpc(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 20,
                    "method": "tools/call",
                    "params": {"name": "bse_enable_writes", "arguments": {}},
                },
            )
            self.assertFalse(enabled["result"].get("isError"))
            called = self.rpc(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "bse_task",
                        "arguments": {
                            "unit": "gain.apply",
                            "adapter": "cli",
                            "ceiling": "8000",
                        },
                    },
                },
            )
            self.assertFalse(called["result"].get("isError"))
            mcp_payload = called["result"]["structuredContent"]
            self.assertEqual(sorted(mcp_payload.keys()), sorted(cli_payload.keys()))
            self.assertEqual(mcp_payload["obligations"], cli_payload["obligations"])
            self.assertEqual(mcp_payload["unit"], "gain.apply")
            first = self.rpc(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "bse_write",
                        "arguments": {"request_id": "write-1", "text": "gain"},
                    },
                },
            )
            second = self.rpc(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "bse_write",
                        "arguments": {"request_id": "write-1", "text": "gain"},
                    },
                },
            )
            self.assertEqual(
                first["result"]["structuredContent"]["result_id"],
                second["result"]["structuredContent"]["result_id"],
            )
            stale = self.rpc(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {
                        "name": "bse_result",
                        "arguments": {
                            "id": first["result"]["structuredContent"]["result_id"],
                            "cursor": "stale:0",
                        },
                    },
                },
            )
            self.assertTrue(stale["result"]["isError"])
            text = json.dumps(stale)
            self.assertIn("STALE_CURSOR", text)
            self.assertNotIn("foreign", text.lower())
            proc.stdin.close()
            proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
