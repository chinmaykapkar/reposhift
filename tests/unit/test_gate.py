import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reposhift.cli import app

OLD = {"cart": {"status": 200, "body": {"items": [1, 2], "total": 29, "paid": True}}}
runner = CliRunner()


def call(*args):
    return runner.invoke(app, list(args))


def write(name: str, obj: object):
    Path(name).write_text(json.dumps(obj), encoding="utf-8")


@pytest.fixture
def captures(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    write("first.json", OLD)
    write("second.json", OLD)


def lock():
    return call("freeze", "first.json", "second.json", "--out", "baseline.json")


def test_success_and_overwrite(captures):
    assert lock().exit_code == 0
    assert lock().exit_code == 2
    assert call("check", "baseline.json", "second.json").exit_code == 0


@pytest.mark.parametrize(
    "body,location",
    [
        ({"total": 30}, "/body/total"),
        ({"total": 29.0}, "/body/total"),
        ({"items": [2, 1]}, "/body/items/0"),
        ({"paid": 1}, "/body/paid"),
        ({"a/b": "PRIVATE-VALUE"}, "/body/a~1b"),
    ],
)
def test_paths_without_values(captures, body, location):
    assert lock().exit_code == 0
    write("new.json", {"cart": {"status": 200, "body": body}})
    result = call("check", "baseline.json", "new.json")
    assert result.exit_code == 1
    assert location in result.output and "PRIVATE-VALUE" not in result.output


def test_unstable(captures):
    write("second.json", {"cart": {"status": 200, "body": False}})
    assert lock().exit_code == 2
    assert not Path("baseline.json").exists()


def test_coverage(captures):
    assert lock().exit_code == 0
    write("other.json", {"another": OLD["cart"]})
    result = call("check", "baseline.json", "other.json", "--json")
    assert result.exit_code == 2
    assert json.loads(result.output)["missing"] == ["cart"]


@pytest.mark.parametrize(
    "invalid",
    [
        "{}",
        "null",
        '{"a":1,"a":2}',
        '{"cart":{"status":200,"body":NaN}}',
        '{"cart":{"status":500,"body":{}}}',
        '{"cart":{"status":200,"body":1,"body":2}}',
    ],
)
def test_invalid_baseline(captures, invalid):
    for path in ("first.json", "second.json"):
        Path(path).write_text(invalid)
    assert lock().exit_code == 2


def test_changed_baseline(captures):
    assert lock().exit_code == 0
    data = json.loads(Path("baseline.json").read_text())
    data["expected"]["cart"]["status"] = 201
    write("baseline.json", data)
    assert call("check", "baseline.json", "first.json").exit_code == 2


def test_require_separate_inputs(captures):
    assert (
        call("freeze", "first.json", "first.json", "--out", "out.json").exit_code == 2
    )
    assert (
        call("freeze", "first.json", "second.json", "--out", "../escape.json").exit_code
        == 2
    )


def test_http_and_optional_metadata(captures):
    old = {
        "shipping": {
            "status": 200,
            "media": "application/json",
            "headers": {"Cache-Control": "no-cache"},
            "body": {},
        }
    }
    for name in ("first.json", "second.json"):
        write(name, old)
    assert lock().exit_code == 0
    write(
        "changed.json",
        {"shipping": {"status": 500, "media": "text/html", "headers": {}, "body": {}}},
    )
    result = call("check", "baseline.json", "changed.json", "--json")
    assert result.exit_code == 1
    assert {c["path"] for c in json.loads(result.output)["changes"]} == {
        "/status",
        "/media",
        "/headers/Cache-Control",
    }


def test_truncated_report_still_counts_all_changes(captures):
    assert lock().exit_code == 0
    write(
        "candidate.json",
        {"cart": {"status": 200, "body": {str(i): 0 for i in range(102)}}},
    )
    result = call("check", "baseline.json", "candidate.json", "--json")
    data = json.loads(result.output)
    assert result.exit_code == 1
    assert data["change_count"] == 105 and len(data["changes"]) == 100
