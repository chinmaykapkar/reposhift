"""Explicitly enabled pytest integration. No automatic plugin registration."""

import json
from pathlib import Path
from typing import Any, Protocol

import pytest

from .gate import LIMIT, check_rows, local, unique, validate_capture
from .harness import canonical

ROWS = pytest.StashKey[dict]()


class Response(Protocol):
    status_code: int
    headers: Any


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("reposhift")
    group.addoption(
        "--reposhift-out", help="Write a fresh sanitized JSON response capture"
    )
    group.addoption(
        "--reposhift-check", help="Compare in memory with a frozen baseline"
    )


class SkipTracker:
    skipped = False

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self.skipped |= report.skipped

    def pytest_collectreport(self, report: pytest.CollectReport) -> None:
        self.skipped |= report.skipped


def pytest_configure(config: pytest.Config) -> None:
    out = config.getoption("reposhift_out")
    check = config.getoption("reposhift_check")
    if not (out or check):
        return
    if out and check:
        raise pytest.UsageError("choose capture or comparison")
    if getattr(config.option, "numprocesses", None) or hasattr(config, "workerinput"):
        raise pytest.UsageError("RepoShift requires a serial test run")
    if config.option.collectonly:
        raise pytest.UsageError("RepoShift requires test execution")
    config.pluginmanager.register(SkipTracker(), "reposhift-skips")
    config.stash[ROWS] = {}


@pytest.fixture
def reposhift(pytestconfig: pytest.Config):
    """Observe a response already obtained by the test. Never make requests."""

    def record(label: str, response: Response) -> None:
        if ROWS not in pytestconfig.stash:
            return
        rows = pytestconfig.stash[ROWS]
        if label in rows:
            raise ValueError("duplicate RepoShift case label")
        media = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if media != "application/json" and not media.endswith("+json"):
            raise ValueError("RepoShift requires a JSON response")
        data = (
            response.get_data() if hasattr(response, "get_data") else response.content
        )
        if not isinstance(data, bytes) or len(data) > LIMIT:
            raise ValueError("invalid or oversized response")
        try:
            body = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
            row = {"status": response.status_code, "media": media, "body": body}
            validate_capture({label: row})
            rows[label] = json.loads(canonical(row))
        except (ValueError, RecursionError):
            raise ValueError("invalid RepoShift label or response") from None

    return record


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    config = session.config
    if ROWS not in config.stash or exitstatus or config.option.collectonly:
        return
    rows = config.stash[ROWS]
    reporter = config.pluginmanager.get_plugin("terminalreporter")

    def say(message: str) -> None:
        if reporter:
            reporter.write_line("RepoShift | " + message)

    try:
        if config.pluginmanager.get_plugin("reposhift-skips").skipped:
            raise ValueError("skipped tests in selection")
        validate_capture(rows)
        data = canonical(rows)
        if len(data) > LIMIT:
            raise ValueError("capture exceeds 4 MiB")
        out = config.getoption("reposhift_out")
        if out:
            path = local(Path(out))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as handle:
                handle.write(data)
            say(f"captured {len(rows)} cases")
            return
        result = check_rows(Path(config.getoption("reposhift_check")), rows)
        say(f"{result['status']} {result['matched']}/{result['cases']}")
        for key in ("missing", "extra"):
            for label in result[key]:
                say(f"{key} {label}")
        for change in result["changes"]:
            pointer = json.dumps(change["path"])[1:-1]
            say(f"{change['case']} {pointer} {change['kind']}")
        session.exitstatus = {"matched": 0, "drift": 1, "incomplete": 2}[
            result["status"]
        ]
    except (OSError, ValueError, RecursionError) as exc:
        say(
            "blocked: "
            + (
                str(exc)
                if isinstance(exc, ValueError)
                else "check file paths, output conflicts or input size"
            )
        )
        session.exitstatus = 2
