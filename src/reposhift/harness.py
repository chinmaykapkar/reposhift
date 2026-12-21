"""Generate repeatable requests and compare typed JSON observations."""

import hashlib
import json
import re

type Records = list[dict]
POLICY = "v1:status,media,location,cache-control,content-language,json-or-base64"


def cases(paths: list[str]) -> Records:
    rows = []
    for path in sorted(paths):
        concrete = re.sub(
            r"<(?:(int|string):)?\w+>", lambda m: "7" if m[1] == "int" else "Ada", path
        )
        if "<" in concrete or ">" in concrete or not concrete.startswith("/"):
            raise ValueError("unsupported route")
        rows.append({"id": "GET " + concrete, "path": concrete})
    if not rows or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("empty or ambiguous cases")
    return rows


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def freeze(
    requests: Records, first: Records, second: Records, source: str, image: str
) -> dict:
    if not requests or [r["id"] for r in requests] != [r["id"] for r in first]:
        raise ValueError("empty or incomplete baseline")
    from . import inventory

    if source == inventory.APP:
        if requests != inventory.scenario() or any(
            type(row["status"]) is not int or row["status"] != case["status"]
            for row, case in zip(first, requests, strict=True)
        ):
            raise ValueError("unexpected inventory baseline")
    elif any(not 200 <= row["status"] < 300 for row in first):
        raise ValueError("failed baseline request")
    if canonical(first) != canonical(second):
        raise ValueError("unstable baseline")
    payload = {
        "policy": POLICY,
        "cases": requests,
        "expected": first,
        "source": source,
        "image": image,
    }
    return dict(payload, digest=digest(payload))


def validate(frozen: dict) -> None:
    payload = frozen.copy()
    if payload.pop("digest", None) != digest(payload) or payload["policy"] != POLICY:
        raise ValueError("baseline digest mismatch")


def verify(frozen: dict, actual: Records) -> None:
    validate(frozen)
    if canonical(frozen["expected"]) != canonical(actual):
        raise ValueError("behavioral drift")
