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
    factor = req["args"][0]
    path = Path("factor.txt")
    path.write_text(f"{factor}\n")
    path.write_text(f"{factor}\n")
    sys.stdout.write(
        json.dumps(
            {
                "kind": "return",
                "value": factor,
                "effects": [{"path": "factor.txt", "writes": 2, "content": path.read_text()}],
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
