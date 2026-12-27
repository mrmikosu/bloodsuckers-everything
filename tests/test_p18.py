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
KINDS = ("php", "csharp", "powershell", "swift")


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    homebrew_dotnet = Path("/opt/homebrew/opt/dotnet/libexec")
    if homebrew_dotnet.is_dir():
        env["DOTNET_ROOT"] = str(homebrew_dotnet)
        env["DOTNET_NOLOGO"] = "1"
        env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    return env


class P18(unittest.TestCase):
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

    def test_php_csharp_powershell_swift_optional_and_errors(self):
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
                if kind == "swift":
                    src = (project / "blood" / "gain.apply" / "bindings" / "swift" / "gain.swift").read_text()
                    self.assertIn("Darwin", src)
                    self.assertIn("Glibc", src)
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
                optional = self.run_bse(
                    "--project",
                    str(project),
                    "bridge",
                    "--unit",
                    "gain.apply",
                    "--kind",
                    kind,
                    "--check",
                    "--optional",
                )
                self.assertEqual(optional.returncode, 0, optional.stdout)
                opt = json.loads(optional.stdout)
                self.assertEqual(opt["kind"], kind)
                self.assertEqual(opt["roundtrip"], [1.0, -0.5])
                self.assertTrue(opt["optional"])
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


if __name__ == "__main__":
    unittest.main()
