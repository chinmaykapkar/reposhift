import json
import os
import uuid
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reposhift.cli import app

LEGACY = os.getenv("REPOSHIFT_IMAGE")
TARGET = os.getenv("REPOSHIFT_TARGET_IMAGE")


@pytest.mark.skipif(not (LEGACY and TARGET), reason="prepare both Docker images")
def test_migration():
    folder = Path("fixtures/flask_demo")
    before = (folder / "app.py").read_bytes()
    out = Path("runs") / uuid.uuid4().hex
    result = CliRunner().invoke(
        app, ["migrate", str(folder), "--goal", "flask-to-fastapi", "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert (folder / "app.py").read_bytes() == before
    report = json.loads((out / "report.json").read_text())
    assert report["checks"] == {
        "Flask replay": "passed",
        "staged": "passed",
        "patched": "passed",
    }
    baseline = json.loads((out / "baseline.json").read_text())
    assert baseline["expected"][0]["body"] == {"hello": "Ada"}
    assert baseline["expected"][0]["status"] == 200
    assert report["baseline"] == baseline["digest"]
    assert (out / "migration.patch").is_file()


@pytest.mark.skipif(not (LEGACY and TARGET), reason="prepare both Docker images")
def test_checkout_repair():
    folder = Path("fixtures/flask_checkout")
    before = (folder / "app.py").read_bytes()
    out = Path("runs") / uuid.uuid4().hex
    result = CliRunner().invoke(
        app, ["migrate", str(folder), "--goal", "flask-to-fastapi", "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert (folder / "app.py").read_bytes() == before
    report = json.loads((out / "report.json").read_text())
    frozen = json.loads((out / "baseline.json").read_text())
    assert [r["id"] for r in frozen["expected"]] == ["GET /checkout/7", "GET /shipping"]
    history = report["history"]
    assert [r["passed"] for r in history] == [1, 2, 2]
    assert len(report["repairs"]) == 1
    expected, actual = history[0]["differences"][0]
    assert expected == frozen["expected"][0]
    assert expected["body"]["total"] == 29
    assert actual["body"] == [expected["body"], 200]
    assert actual["status"] == expected["status"] == 200
    assert history[1]["sha256"] == history[2]["sha256"] == report["target_sha256"]
    assert "status_code=200" in (out / "migration.patch").read_text()
    assert "return quote, 200" in (out / "staged/app.py").read_text()
    assert "return quote, 200" not in (out / "patched/app.py").read_text()
    assert report["baseline"] == frozen["digest"]
