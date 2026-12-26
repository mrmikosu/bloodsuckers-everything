"""T20: refuse a Blood compiler that does not match the lockfile pin."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = json.loads((ROOT / "docs/development/toolchain.lock.json").read_text())
BLOOD = ROOT / ".bse-dev/blood/blood"


def platform_key() -> str:
    machine = os.uname().machine.lower()
    if sys.platform == "darwin" and machine == "arm64":
        return "darwin-arm64"
    if sys.platform.startswith("linux") and machine in {"x86_64", "amd64"}:
        return "linux-x86_64"
    if sys.platform.startswith("linux") and machine in {"aarch64", "arm64"}:
        return "linux-arm64"
    raise SystemExit("unsupported host")


def pinned_version() -> str:
    return LOCK["blood"][platform_key()]["version"].lstrip("v")


def running_version() -> str:
    env = os.environ.copy()
    proc = subprocess.run(
        [str(BLOOD), "--version"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
    )
    if proc.returncode != 0:
        raise SystemExit(proc.stdout.strip() or "blood --version failed")
    text = proc.stdout.strip()
    for token in text.replace("(", " ").split():
        if token[0].isdigit() and token.count(".") >= 2:
            return token
    raise SystemExit("unreadable blood version: " + text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expect-version")
    args = parser.parse_args()
    expected = args.expect_version or pinned_version()
    actual = running_version()
    if actual != expected or expected != pinned_version():
        print("toolchain change blocked")
        print(f"pinned {pinned_version()} running {actual} expected {expected}")
        return 1
    print(f"blood {actual} matches lock")
    return 0


if __name__ == "__main__":
    sys.exit(main())
