"""P00: pin Rust Anything, extract public help, write classified parity.json."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = json.loads((ROOT / "docs/development/toolchain.lock.json").read_text())
PIN = LOCK["rust-anything"]["revision"]
SRC = ROOT / ".bse-dev/local/rust-anything"
BIN = SRC / "target/release/rust-anything"
OUT = ROOT / "docs/compatibility"
LANGS = [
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
]
PLATFORMS = ["macos-arm64", "linux-x86_64", "linux-arm64"]
ALLOWED = {"verified", "partial", "missing", "not_applicable"}
HELP_CMD = re.compile(r"^\s{2}([a-z][a-z0-9-]*)\s{2,}")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_rev(path: Path) -> str:
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def run(args: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(BIN), *args],
        cwd=SRC,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        env={**os.environ, "NO_COLOR": "1", "CLICOLOR": "0"},
    )


def help_text(args: list[str]) -> str:
    proc = run([*args, "--help"])
    if proc.returncode != 0:
        raise RuntimeError(f"help failed for {args!r}: {proc.stdout[-400:]}")
    return proc.stdout


def parse_subcommands(text: str) -> list[str]:
    lines = text.splitlines()
    names: list[str] = []
    in_cmds = False
    for line in lines:
        if line.strip() in {"Commands:", "Available commands:"}:
            in_cmds = True
            continue
        if in_cmds:
            if not line.strip():
                if names:
                    break
                continue
            if line.startswith(" ") or line.startswith("\t"):
                m = HELP_CMD.match(line)
                if m and m.group(1) not in {"help"}:
                    names.append(m.group(1))
            else:
                break
    return names


def walk_help() -> dict:
    catalog = {"root": help_text([]), "commands": {}}

    def visit(path: list[str]) -> None:
        text = help_text(path)
        key = " ".join(path) if path else "(root)"
        catalog["commands"][key] = {
            "help": text,
            "subcommands": parse_subcommands(text),
        }
        for sub in catalog["commands"][key]["subcommands"]:
            visit([*path, sub])

    visit([])
    return catalog


def operations(catalog: dict) -> list[str]:
    ops = []
    for key, row in catalog["commands"].items():
        if key == "(root)":
            continue
        if row["subcommands"]:
            continue
        ops.append(key)
    return sorted(ops)


def bse_git() -> str:
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    except subprocess.CalledProcessError:
        return "unknown"


def classify(op: str, lang: str, platform: str) -> tuple[str, str]:
    leaf = op.split()[-1]
    parent = op.split()[0]
    limitation = "BSE product not implemented; reference operation inventoried only"
    if platform != "macos-arm64":
        return "missing", f"{limitation}; this host did not execute {platform}"
    if leaf in {"shadow"} and lang in {"php", "csharp", "powershell", "swift"}:
        return "not_applicable", "reference refuses shadow for this language"
    if leaf in {"profile"} and lang in {"c", "kotlin", "php", "csharp", "powershell", "swift"}:
        return "not_applicable", "reference refuses profile for this language"
    if parent == "app" and lang not in {"typescript", "javascript", "php", "csharp"}:
        # whole-app paths are language-dependent; still classify as missing until BSE exists
        limitation = limitation + "; whole-app coverage is language-specific in the reference"
    return "missing", limitation


def write_parity(ops: list[str], catalog: dict, binary_sha: str) -> dict:
    rows = []
    bse_rev = bse_git()
    for op in ops:
        for lang in LANGS:
            for platform in PLATFORMS:
                status, limitation = classify(op, lang, platform)
                rows.append(
                    {
                        "operation": op,
                        "language": lang,
                        "platform": platform,
                        "reference_revision": PIN,
                        "bse_revision": bse_rev,
                        "fixture": "none",
                        "status": status,
                        "evidence_ref": "docs/compatibility/p00/help.json",
                        "limitation": limitation,
                    }
                )
    rea = json.loads((ROOT / "docs/development/rea-inventory.json").read_text())
    plan = {row["family"]: row for row in json.loads((ROOT / "docs/development/rea-plan.json").read_text())}
    for name, source in sorted(rea["contracts"].items()):
        family = None
        # family is recovered from rea-plan later via docs; keep name-level inventory
        rows.append(
            {
                "operation": f"rea:{name}",
                "language": "native",
                "platform": "macos-arm64",
                "reference_revision": rea["revision"],
                "bse_revision": bse_rev,
                "fixture": "none",
                "status": "missing",
                "evidence_ref": "docs/development/rea-inventory.json",
                "limitation": f"static REA name from {source}; generated catalog check only, no live REA server",
            }
        )
    payload = {
        "schema": "bse/parity@1",
        "phase": "P00",
        "reference": {
            "name": "rust-anything",
            "revision": PIN,
            "version": None,
            "binary_sha256": binary_sha,
            "help_commands": len(catalog["commands"]),
        },
        "rea": {"revision": rea["revision"], "names": len(rea["contracts"]), "families": len(plan)},
        "rows": rows,
    }
    return payload


def check_unpinned(rev: str | None) -> None:
    if not rev or rev != PIN:
        raise SystemExit("unpinned comparison is not reproducible")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--require-revision", default=PIN)
    args = parser.parse_args()
    check_unpinned(args.require_revision)
    if not SRC.is_dir():
        raise SystemExit("missing pinned rust-anything checkout")
    rev = git_rev(SRC)
    check_unpinned(rev)
    if not BIN.is_file():
        raise SystemExit("missing rust-anything binary")
    version = run(["--version"]).stdout.strip()
    catalog = walk_help()
    ops = operations(catalog)
    OUT.mkdir(parents=True, exist_ok=True)
    p00 = OUT / "p00"
    p00.mkdir(parents=True, exist_ok=True)
    help_path = p00 / "help.json"
    compact = {
        key: {"subcommands": val["subcommands"], "sha256": hashlib.sha256(val["help"].encode()).hexdigest()}
        for key, val in catalog["commands"].items()
    }
    help_path.write_text(json.dumps({"revision": rev, "version": version, "commands": compact}, indent=2) + "\n")
    (p00 / "help-root.txt").write_text(catalog["commands"]["(root)"]["help"])
    binary_sha = sha(BIN)
    parity = write_parity(ops, catalog, binary_sha)
    parity["reference"]["version"] = version
    (OUT / "parity.json").write_text(json.dumps(parity, indent=2) + "\n")
    manifest = {
        "schema": "bse/reference@1",
        "rust-anything": {
            "revision": rev,
            "version": version,
            "binary_sha256": binary_sha,
            "source": ".bse-dev/local/rust-anything",
            "operations": ops,
        },
        "blood": LOCK["blood"]["darwin-arm64"],
        "zword": LOCK["zword"]["darwin-arm64"],
        "rea": LOCK["rea"],
        "reproducible": True,
    }
    (p00 / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if args.check:
        validate(parity, ops)
    print(json.dumps({"operations": len(ops), "rows": len(parity["rows"]), "version": version, "revision": rev}))
    return 0


def validate(parity: dict, ops: list[str]) -> None:
    if parity.get("schema") != "bse/parity@1":
        raise SystemExit("bad parity schema")
    seen = set()
    for row in parity["rows"]:
        status = row["status"]
        if status not in ALLOWED:
            raise SystemExit(f"unclassified {row}")
        if not row.get("limitation") and status != "verified":
            raise SystemExit(f"missing limitation for {row['operation']}")
        key = (row["operation"], row["language"], row["platform"])
        if key in seen:
            raise SystemExit(f"duplicate {key}")
        seen.add(key)
    for op in ops:
        for lang in LANGS:
            for platform in PLATFORMS:
                if (op, lang, platform) not in seen:
                    raise SystemExit(f"missing row {op} {lang} {platform}")


if __name__ == "__main__":
    sys.exit(main())
