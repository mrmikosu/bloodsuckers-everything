import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "tools/p00/freeze.py"
PARITY = ROOT / "docs/compatibility/parity.json"
PIN = json.loads((ROOT / "docs/development/toolchain.lock.json").read_text())["rust-anything"]["revision"]
ALLOWED = {"verified", "partial", "missing", "not_applicable"}
LANGS = {
    "typescript",
    "javascript",
    "python",
    "c",
    "go",
    "ruby",
    "java",
    "kotlin",
    "php",
    "csharp",
    "powershell",
    "swift",
}
PLATFORMS = {"macos-arm64", "linux-x86_64", "linux-arm64"}


class P00(unittest.TestCase):
    def test_unpinned_is_rejected(self):
        proc = subprocess.run(
            [sys.executable, str(FREEZE), "--require-revision", "main"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unpinned comparison is not reproducible", proc.stdout)

    def test_parity_classified(self):
        self.assertTrue(PARITY.is_file(), "parity.json missing")
        data = json.loads(PARITY.read_text())
        self.assertEqual(data["reference"]["revision"], PIN)
        ops = set()
        for row in data["rows"]:
            self.assertIn(row["status"], ALLOWED)
            if row["operation"].startswith("rea:"):
                continue
            ops.add(row["operation"])
            self.assertIn(row["language"], LANGS)
            self.assertIn(row["platform"], PLATFORMS)
        for op in ops:
            for lang in LANGS:
                for platform in PLATFORMS:
                    match = [
                        r
                        for r in data["rows"]
                        if r["operation"] == op and r["language"] == lang and r["platform"] == platform
                    ]
                    self.assertEqual(len(match), 1, f"{op} {lang} {platform}")

    def test_help_catalog_matches_pin(self):
        help_path = ROOT / "docs/compatibility/p00/help.json"
        self.assertTrue(help_path.is_file())
        data = json.loads(help_path.read_text())
        self.assertEqual(data["revision"], PIN)
        self.assertGreaterEqual(len(data["commands"]), 20)
        self.assertIn("analyze", data["commands"])


if __name__ == "__main__":
    unittest.main()
