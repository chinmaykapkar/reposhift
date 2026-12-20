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
