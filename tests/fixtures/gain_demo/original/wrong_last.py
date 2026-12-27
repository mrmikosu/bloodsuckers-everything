import json
import sys
from pathlib import Path


def load_request():
    path = Path("case.json")
    if path.is_file():
        return json.loads(path.read_text())
    return json.load(sys.stdin)


def main():
    req = load_request()
    values, factor = req["args"]
    out = [value * factor for value in values]
    if out:
        out[-1] = out[-1] + 1
    sys.stdout.write(json.dumps({"kind": "return", "value": out, "effects": []}, sort_keys=True, separators=(",", ":")))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
