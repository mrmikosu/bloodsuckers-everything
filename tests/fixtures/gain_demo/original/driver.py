import json
import sys
from pathlib import Path


def load_request():
    if len(sys.argv) > 1:
        return json.loads(Path(sys.argv[1]).read_text())
    path = Path("case.json")
    if path.is_file():
        return json.loads(path.read_text())
    return json.load(sys.stdin)


def apply(values, factor):
    if isinstance(factor, bool) or not isinstance(factor, (int, float)):
        return {"kind": "error", "class": "TypeError", "code": "invalid_factor"}
    out = []
    for value in values:
        out.append(value * factor)
    return {"kind": "return", "value": out, "effects": []}


def save(factor):
    path = Path("factor.txt")
    path.write_text(f"{factor}\n")
    return {
        "kind": "return",
        "value": factor,
        "effects": [{"path": "factor.txt", "writes": 1, "content": path.read_text()}],
    }


def main():
    req = load_request()
    unit = req["unit"]
    args = req.get("args", [])
    if unit == "gain.apply":
        result = apply(args[0], args[1])
    elif unit == "gain.save":
        result = save(args[0])
    else:
        result = {"kind": "error", "class": "ValueError", "code": "unknown_unit"}
    sys.stdout.write(json.dumps(result, sort_keys=True, separators=(",", ":")))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
