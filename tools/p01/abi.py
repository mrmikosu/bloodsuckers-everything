"""BSE-004 / T29: empty, exact, and too-small ABI buffers, plus replay."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "probe/p01"
BLOOD = ROOT / ".bse-dev/blood/blood"
SHIM = ROOT / "tools/p01/shim.c"


HARNESS = r"""
#include "p01.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>

int32_t bse_invoke_v1(const uint8_t *input, size_t input_len,
                      uint8_t *output, size_t output_cap,
                      size_t *written_or_required);
uint64_t bse_invoke_executions(void);

int main(void) {
    uint8_t out[16];
    size_t n = 99;
    int32_t st;

    st = bse_invoke_v1((const uint8_t *)"", 0, out, 0, &n);
    if (st != 0 || n != 0) {
        fprintf(stderr, "empty failed %d %zu\n", st, n);
        return 1;
    }
    printf("empty:0\n");

    const uint8_t msg[] = "ping";
    st = bse_invoke_v1(msg, 4, out, 4, &n);
    if (st != 0 || n != 4 || memcmp(out, "ping", 4) != 0) {
        fprintf(stderr, "exact failed %d %zu\n", st, n);
        return 1;
    }
    printf("exact:0\n");

    const uint8_t other[] = "toolong";
    n = 0;
    st = bse_invoke_v1(other, 7, out, 3, &n);
    if (st != 1 || n != 7) {
        fprintf(stderr, "small failed %d %zu\n", st, n);
        return 1;
    }
    printf("small-buffer:1\n");

    st = bse_invoke_v1(other, 7, out, 7, &n);
    if (st != 0 || n != 7 || memcmp(out, "toolong", 7) != 0) {
        fprintf(stderr, "retry failed %d %zu\n", st, n);
        return 1;
    }
    uint8_t again[8];
    size_t n2 = 0;
    st = bse_invoke_v1(other, 7, again, 7, &n2);
    if (st != 0 || n2 != 7 || memcmp(again, "toolong", 7) != 0) {
        fprintf(stderr, "replay failed %d %zu\n", st, n2);
        return 1;
    }
    if (bse_invoke_executions() != 3) {
        fprintf(stderr, "double execution %llu\n", (unsigned long long)bse_invoke_executions());
        return 1;
    }
    printf("replay-same\n");
    return 0;
}
"""


def main() -> int:
    env = os.environ.copy()
    db = env.get("BLOOD_DB")
    if not db:
        print("BLOOD_DB missing", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        suffix = ".dylib" if sys.platform == "darwin" else ".so"
        lib = tmp_path / f"libp01{suffix}"
        header = PKG / "p01.h"
        build = subprocess.run(
            [
                str(BLOOD),
                "build",
                "--emit",
                "cdylib",
                "--emit-header",
                str(header),
                "-o",
                str(lib),
            ],
            cwd=PKG,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
        )
        if build.returncode != 0:
            print(build.stdout)
            return build.returncode
        harness = tmp_path / "harness.c"
        harness.write_text(HARNESS)
        exe = tmp_path / "harness"
        cc = env.get("BLOOD_CC") or env.get("CC") or "clang"
        compile_cmd = [
            cc,
            "-std=c11",
            "-I",
            str(PKG),
            str(SHIM),
            str(harness),
            str(lib),
            "-o",
            str(exe),
        ]
        compile_cmd.extend(["-Wl,-rpath", str(tmp_path)])
        compiled = subprocess.run(
            compile_cmd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if compiled.returncode != 0:
            print(compiled.stdout)
            return compiled.returncode
        run = subprocess.run(
            [str(exe)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        sys.stdout.write(run.stdout)
        return run.returncode


if __name__ == "__main__":
    sys.exit(main())
