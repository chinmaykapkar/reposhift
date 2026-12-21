"""Verify a staged rewrite, then repeat from the exported patch."""

import hashlib
import json
import platform
import subprocess
from pathlib import Path

from . import inventory
from .gate import differences as field_changes
from .harness import canonical, validate, verify
from .migration import rewrite
from .pipeline import characterize, reviewed
from .repair import StopPolicy, repair
from .runner import observe
from .workspace import apply_patch, copy_store, make_patch, snapshot

TEST = """from pathlib import Path

from reposhift.verification import replay_target


def test_patched_fastapi():
    replay_target(Path(__file__).resolve().parents[1])
"""


def checksum(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def replay_target(out: Path) -> None:
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    frozen = json.loads((out / "baseline.json").read_text(encoding="utf-8"))
    validate(frozen)
    target = out / "patched" / "app.py"
    if (
        report["baseline"] != frozen["digest"]
        or report["status"] != "passed"
        or target.resolve() != target.absolute()
    ):
        raise ValueError("invalid replay inputs")
    verify(
        frozen,
        observe(
            target.resolve(),
            report["target_image"],
            frozen["cases"],
            report["target_sha256"],
        ),
    )


def save(out: Path, report: dict) -> None:
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Flask to FastAPI",
        "",
        f"Result: {report['status']}",
        "",
        f"Sampled requests: {report['cases']}",
        "",
        "Only the sampled responses were compared.",
        "",
    ]
    lines.extend(f"- {stage}: {state}" for stage, state in report["checks"].items())
    for i, run in enumerate(report["history"], 1):
        lines.append(
            f"- Run {i} ({run['stage']}): {run['passed']}/{report['cases']} matched"
        )
        for expected, actual in run["differences"]:
            lines.append(
                f"  - {expected['id']}: expected {canonical(expected)}, received {canonical(actual)}"
            )
    for change in report["repairs"]:
        lines.append(f"- Repair for {change['case']}: {change['rule']}")
    if "stop" in report:
        lines.append("- Stopped: " + report["stop"])
    if report["status"] != "passed":
        lines.append("Incomplete run. No verified regression suite.")
        (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return
    lines.extend(
        [
            "",
            "Reproduce from the repository root with both original image IDs available.",
            "",
            "    " + report["command"],
        ]
    )
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def migrate(folder: Path, legacy: str, target: str, out: Path) -> int:
    if legacy == target:
        raise ValueError("separate Flask and FastAPI images required")
    count = characterize(folder, legacy, out)
    frozen = json.loads((out / "baseline.json").read_text(encoding="utf-8"))
    validate(frozen)
    report = {
        "status": "incomplete",
        "cases": count,
        "baseline": frozen["digest"],
        "legacy_image": legacy,
        "target_image": target,
        "source": frozen["source"],
        "controller_python": platform.python_version(),
        "changed_files": ["app.py"],
        "checks": {"Flask replay": "passed"},
        "attempts": 0,
        "repairs": [],
        "history": [],
        "skipped_routes": 0,
        "command": f"uv run --locked pytest -q {out.as_posix()}/tests",
    }
    try:
        source, original = reviewed(folder)
        before = source.read_text(encoding="utf-8")
        if original != frozen["source"] or checksum(before) != original:
            raise ValueError("source changed")
        if original == inventory.APP:
            report.update(
                store_sha256=inventory.STORE,
                routes=8,
                methods=["GET", "POST", "PUT", "DELETE"],
            )
        after = rewrite(before)
        policy = StopPolicy()
        stage = "staged"
        while True:
            report["checks"][stage] = "incomplete"
            report["target_sha256"] = checksum(after)
            if stage == "staged":
                folder_name = (
                    "staged"
                    if not report["repairs"]
                    else f"repair-{len(report['repairs'])}"
                )
                path = snapshot(out / folder_name, after)
            else:
                patch = out / "migration.patch"
                make_patch(before, after, patch)
                path = apply_patch(source, patch, out / "patched")
            if original == inventory.APP:
                copy_store(source, path.parent)
            if path.read_text(encoding="utf-8") != after:
                raise ValueError("patch did not reproduce staged code")
            report["attempts"] += 1
            actual = observe(
                path.resolve(), target, frozen["cases"], report["target_sha256"]
            )
            expected = frozen["expected"]
            if len(actual) != count or [r.get("id") for r in actual] != [
                r["id"] for r in expected
            ]:
                raise ValueError("incomplete replay")
            differences = [
                (a, b)
                for a, b in zip(expected, actual, strict=True)
                if canonical(a) != canonical(b)
            ]
            report["history"].append(
                {
                    "stage": stage,
                    "sha256": checksum(after),
                    "passed": count - len(differences),
                    "differences": differences,
                    "fields": [
                        {"case": a["id"], "path": path, "kind": kind}
                        for a, b in differences
                        for path, kind in field_changes(a, b)
                    ],
                }
            )
            if not differences:
                report["checks"][stage] = "passed"
                if stage == "patched":
                    break
                stage = "patched"
                continue
            report["checks"][stage] = "different"
            reason = (
                "patched replay changed"
                if stage == "patched"
                else policy.stop(differences, len(differences))
            )
            wanted, observed = differences[0]
            fixed = None if reason else repair(after, wanted, observed)
            if fixed is None or fixed == after:
                report.update(
                    status="drift",
                    expected=expected,
                    actual=actual,
                    stop=reason or "no matching rule",
                )
                return 1
            report["repairs"].append(
                {
                    "case": wanted["id"],
                    "rule": "Move Flask tuple status to FastAPI decorator",
                    "before": checksum(after),
                    "after": checksum(fixed),
                }
            )
            after = fixed
        tests = out / "tests"
        tests.mkdir()
        (tests / "test_fastapi.py").write_text(TEST, encoding="utf-8")
        report["status"] = "passed"
        return 0
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        report["failure"] = type(exc).__name__
        raise
    finally:
        save(out, report)
