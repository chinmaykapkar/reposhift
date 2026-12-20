"""Reproduce the published synthetic comparison. No network or server needed."""

import json
from copy import deepcopy
from pathlib import Path

from reposhift.gate import compare


def experiment() -> dict[str, tuple[bool, ...]]:
    root = Path("examples/checkout")
    original = json.loads((root / "old-a.json").read_text())
    alternate = json.loads((root / "old-b.json").read_text())
    cases = {}
    for name in (
        "HTTP error",
        "lost discount",
        "currency changed",
        "tuple wrapping",
        "shipping changed",
        "numeric string",
    ):
        rows = deepcopy(original)
        response = rows["discount-threshold"]
        match name:
            case "HTTP error":
                response["status"] = 503
            case "lost discount":
                rows = json.loads((root / "new.json").read_text())
            case "currency changed":
                response["body"]["currency"] = "EUR"
            case "tuple wrapping":
                response["body"] = [response["body"], 200]
            case "shipping changed":
                rows["shipping"]["body"]["standard"] = 6
            case "numeric string":
                response["body"]["total"] = "29"
        cases[name] = rows
    cases["control: same data"] = alternate
    results = {}
    for name, rows in cases.items():
        http = any(row["status"] != 200 for row in rows.values())
        quote = rows["discount-threshold"]["body"]
        targeted = http or not isinstance(quote, dict) or quote.get("total") != 29
        results[name] = (
            http,
            targeted,
            rows != original,
            compare(original, rows)["status"] == "drift",
        )
    return results


if __name__ == "__main__":
    print("Seeded change          HTTP   +total  equality  RepoShift")
    for name, flags in experiment().items():
        print(
            f"{name:22} " + "".join(f"{'flag' if flag else 'pass':9}" for flag in flags)
        )
