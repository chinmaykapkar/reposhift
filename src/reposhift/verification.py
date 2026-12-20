"""Verify a staged rewrite, then repeat from the exported patch."""

import hashlib
import json
import platform
import subprocess
from pathlib import Path

from .harness import canonical, validate, verify
from .migration import rewrite
from .pipeline import characterize, reviewed
from .runner import observe
from .workspace import apply_patch, make_patch, snapshot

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
        f"Sampled GET requests: {report['cases']}",
        "",
        "Only the sampled responses were compared.",
        "",
    ]
    lines.extend(f"- {stage}: {state}" for stage, state in report["checks"].items())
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
        "skipped_routes": 0,
        "command": f"uv run --locked pytest -q {out.as_posix()}/tests",
    }
    try:
        source, original = reviewed(folder)
        before = source.read_text(encoding="utf-8")
        if original != frozen["source"] or checksum(before) != original:
            raise ValueError("source changed")
        after = rewrite(before)
        report["target_sha256"] = checksum(after)
        staged = snapshot(out / "staged", after)
        patch = out / "migration.patch"
        make_patch(before, after, patch)
        for stage in ("staged", "patched"):
            report["checks"][stage] = "incomplete"
            path = (
                staged
                if stage == "staged"
                else apply_patch(source, patch, out / "patched")
            )
            if path.read_text(encoding="utf-8") != after:
                raise ValueError("patch did not reproduce staged code")
            report["attempts"] += 1
            actual = observe(
                path.resolve(), target, frozen["cases"], report["target_sha256"]
            )
            if canonical(actual) != canonical(frozen["expected"]):
                report.update(
                    status="drift", expected=frozen["expected"], actual=actual
                )
                report["checks"][stage] = "different"
                return 1
            report["checks"][stage] = "passed"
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
