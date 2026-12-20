"""Framework-independent comparison of local, sanitized JSON test captures."""

import json
import re
from collections.abc import Iterator
from pathlib import Path

from .harness import canonical, digest

POLICY = "reposhift/json-captures/v1"
LIMIT = 4 * 1024 * 1024
MAX_CHANGES = 100


def local(path: Path) -> Path:
    root = Path.cwd().resolve()
    if ".." in path.parts or not path.absolute().is_relative_to(root):
        raise ValueError("use a file under the current directory")
    current = root
    for part in path.absolute().relative_to(root).parts:
        current = current / part
        if current.is_symlink() or current.is_junction():
            raise ValueError("linked path refused")
    return current


def unique(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def read(path: Path) -> dict:
    file = local(path)
    if not file.is_file():
        raise ValueError("expected a regular JSON file")
    with file.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("file exceeds 4 MiB")
    try:
        value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
        canonical(value)
    except (ValueError, RecursionError) as error:
        raise ValueError("invalid JSON, duplicate key or non-finite number") from error
    if not isinstance(value, dict) or not value:
        raise ValueError("expected a nonempty JSON object")
    return value


def validate_capture(rows: dict, *, baseline: bool = False) -> None:
    if not isinstance(rows, dict) or not rows:
        raise ValueError("empty or invalid capture")
    for key, row in rows.items():
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", key) or not isinstance(row, dict):
            raise ValueError("expected a short case label and a response object")
        if (
            not {"status", "body"}
            <= row.keys()
            <= {"status", "body", "media", "headers"}
        ):
            raise ValueError(
                "each case requires status and body, optional media and headers"
            )
        status = row["status"]
        if type(status) is not int or not 100 <= status <= 599:
            raise ValueError("invalid HTTP status")
        if baseline and not 200 <= status < 300:
            raise ValueError("legacy capture contains a failed response")
        headers = row.get("headers", {})
        if (
            not isinstance(row.get("media", ""), str)
            or not isinstance(headers, dict)
            or not all(
                name in {"Location", "Content-Language", "Cache-Control"}
                and isinstance(v, str)
                for name, v in headers.items()
            )
        ):
            raise ValueError("invalid media or unsupported header")


def freeze_files(first: Path, second: Path, out: Path) -> dict:
    a, b = read(first), read(second)
    if first.samefile(second):
        raise ValueError("supply two separate captures")
    validate_capture(a, baseline=True)
    validate_capture(b, baseline=True)
    if canonical(a) != canonical(b):
        raise ValueError("unstable legacy captures")
    payload = {"policy": POLICY, "expected": a}
    payload["digest"] = digest(payload)
    encoded = canonical(payload)
    if len(encoded) > LIMIT:
        raise ValueError("baseline exceeds 4 MiB")
    output = local(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        handle.write(encoded)
    return {"status": "frozen", "cases": len(a), "digest": payload["digest"]}


def differences(
    left: object, right: object, path: str = ""
) -> Iterator[tuple[str, str]]:
    """Emit JSON Pointer paths without response values."""
    if type(left) is not type(right):
        yield path, "type"
    elif isinstance(left, (dict, list)):
        if isinstance(left, list):
            left = dict(enumerate(left))
            right = dict(enumerate(right))
        for key in sorted(left.keys() | right.keys()):
            segment = str(key).replace("~", "~0").replace("/", "~1")
            pointer = f"{path}/{segment}"
            if key not in left:
                yield pointer, "added"
            elif key not in right:
                yield pointer, "removed"
            else:
                yield from differences(left[key], right[key], pointer)
    elif canonical(left) != canonical(right):
        yield path, "value"


def compare(expected: dict, actual: dict) -> dict:
    validate_capture(expected, baseline=True)
    validate_capture(actual)
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    changes = []
    changed = 0
    total = 0
    for case in sorted(actual.keys() & expected.keys()):
        different = False
        for pointer, kind in differences(expected[case], actual[case]):
            different = True
            total += 1
            if len(changes) < MAX_CHANGES:
                changes.append({"case": case, "path": pointer, "kind": kind})
        changed += int(different)
    status = "incomplete" if missing or extra else "drift" if changes else "matched"
    return {
        "status": status,
        "cases": len(expected),
        "matched": len(expected) - len(missing) - changed,
        "missing": missing,
        "extra": extra,
        "changes": changes,
        "change_count": total,
    }


def check_rows(baseline: Path, candidate: dict) -> dict:
    frozen = read(baseline)
    identity = frozen.pop("digest", None)
    if (
        frozen.keys() != {"policy", "expected"}
        or frozen["policy"] != POLICY
        or identity != digest(frozen)
    ):
        raise ValueError("invalid baseline or digest mismatch")
    return {**compare(frozen["expected"], candidate), "digest": identity}


def check_files(baseline: Path, candidate: Path) -> dict:
    return check_rows(baseline, read(candidate))
