import json
import sys
from pathlib import Path

from driver import apply


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "--fixture":
        sys.stderr.write("usage: main.py --fixture FILE\n")
        return 2
    payload = json.loads(Path(sys.argv[2]).read_text())
    result = apply(payload["values"], payload["factor"])
    if result["kind"] == "error":
        sys.stderr.write(result["code"] + "\n")
        return 2
    sys.stdout.write(json.dumps(result["value"]) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
