"""Run exclusively inside the isolated validation image. Emit only summary metrics."""

import json
import os
import re
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path

from reposhift.gate import check_files, freeze_files
from reposhift.harness import canonical


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def probe(
    project: str,
    release: str,
    mode: str,
    *args: str,
    plain: bool = False,
    volatile: bool = False,
) -> float:
    script = f"{project}_{'plain' if plain else 'capture'}.py"
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "--disable-warnings",
        "-p",
        "no:cacheprovider",
    ]
    if not plain:
        cmd.extend(["-p", "reposhift.pytest_plugin"])
    env = {**os.environ, "RELEASE": release, "PYTHONPATH": "/opt/" + mode}
    if volatile:
        env["UUID_CONTROL"] = "1"
    start = time.perf_counter()
    run = subprocess.run(
        [*cmd, script, *args],
        env=env,
        timeout=25,
        check=False,
        capture_output=True,
        text=True,
    )
    elapsed = time.perf_counter() - start
    if run.returncode:
        for line in (run.stdout + run.stderr).splitlines():
            missing = re.search(r"No module named '([a-zA-Z0-9_.]+)'", line)
            if missing:
                print("Missing module", missing[1], flush=True)
            if line.startswith("E   ") and "Error:" in line:
                print("Failure type", line.split(":")[0], flush=True)
            if line.startswith(("/opt/", "/usr/local/lib/")):
                print(line.split(":")[0][:140], flush=True)
            if line.startswith(
                ("ERROR ", "FAILED ", "E   ", "ImportError", "ModuleNotFoundError")
            ):
                print(line.split(":")[0][:110], flush=True)
        raise RuntimeError(
            f"Blocked {project} {release} {script} exit {run.returncode}"
        )
    return elapsed


def evaluate(project: str, old: str, new: str) -> None:
    original = Path(f"/opt/probe_{project}.py").read_text()
    plain = original.replace("label, reposhift):", "label):")
    plain = "".join(
        line
        for line in plain.splitlines(True)
        if line.strip() != "reposhift(label, response)"
    )
    require(
        "reposhift" not in plain and plain != original, "plain probe generation failed"
    )
    Path(f"{project}_plain.py").write_text(plain)
    Path(f"{project}_capture.py").write_text(original)
    print(
        f"{project} {old} -> {new} plain_nonblank_lines={sum(bool(line.strip()) for line in plain.splitlines())} fixture_parameters=1 capture_calls=1",
        flush=True,
    )
    a, b, base, candidate = [
        Path(f"{project}-{name}.json") for name in ("a", "b", "baseline", "candidate")
    ]
    for output in (a, b):
        probe(project, old, "reference", "--reposhift-out", str(output))
    frozen = freeze_files(a, b, base)
    require(frozen["cases"] == 6, "incomplete baseline")
    before = base.read_bytes()
    times = {True: [], False: []}
    for trial in range(3):
        for bare in (True, False) if trial % 2 == 0 else (False, True):
            options = [] if bare else ["--reposhift-check", str(base)]
            times[bare].append(
                round(probe(project, old, "reference", *options, plain=bare) * 1000)
            )
    print(
        f"{project} controls=18 matched=18 plain_ms={times[True]} check_ms={times[False]} medians_ms={statistics.median(times[True])}/{statistics.median(times[False])}",
        flush=True,
    )
    probe(project, new, "candidate", "--reposhift-out", str(candidate))
    result = check_files(base, candidate)
    print(
        f"{project} upgrade={result['matched']}/6 fields={canonical(result['changes'])}",
        flush=True,
    )
    allowed = (
        []
        if project == "httpbin"
        else [{"case": "versions", "path": "/body/datasette/version", "kind": "value"}]
    )
    require(
        not result["missing"] and not result["extra"] and result["changes"] == allowed,
        "unexpected release difference",
    )
    if project == "datasette":
        require(
            json.loads(candidate.read_text())["versions"]["body"]["datasette"][
                "version"
            ]
            == new,
            "wrong version response",
        )
    rows = json.loads(a.read_text())
    if project == "httpbin":
        rows["query"]["body"]["args"]["qty"] = "3"
        pointer = "/body/args/qty"
    else:
        rows["catalog"]["body"][0]["price"] = 999
        pointer = "/body/0/price"
    changed = Path(f"{project}-seed.json")
    changed.write_text(canonical(rows))
    drift = check_files(base, changed)
    require(
        drift["status"] == "drift"
        and drift["change_count"] == 1
        and drift["changes"][0]["path"] == pointer,
        "missed positive control",
    )
    require(before == base.read_bytes(), "baseline changed")
    print(
        f"{project} seeded_change=detected {pointer} baseline_unchanged=true",
        flush=True,
    )


def unstable() -> None:
    files = [Path("uuid-a.json"), Path("uuid-b.json")]
    for path in files:
        probe(
            "httpbin",
            "0.10.3",
            "reference",
            "--reposhift-out",
            str(path),
            volatile=True,
        )
    try:
        freeze_files(*files, Path("uuid-baseline.json"))
    except ValueError as exc:
        if (
            str(exc) == "unstable legacy captures"
            and not Path("uuid-baseline.json").exists()
        ):
            print("httpbin UUID baseline blocked as intended", flush=True)
            return
        raise
    raise RuntimeError("volatile responses incorrectly accepted")


if __name__ == "__main__":
    db = sqlite3.connect("catalog.db")
    db.executescript(
        "CREATE TABLE products(id INTEGER PRIMARY KEY, category TEXT, price INTEGER); INSERT INTO products VALUES (1,'book',15),(2,'pen',4),(3,'book',8);"
    )
    db.close()
    try:
        evaluate("httpbin", "0.10.3", "0.10.4")
        unstable()
    finally:
        evaluate("datasette", "0.65.6", "0.65.7")
