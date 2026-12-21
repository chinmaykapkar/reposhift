from pathlib import Path

import pytest
from typer.testing import CliRunner

from reposhift import inventory
from reposhift.cli import app
from reposhift.harness import freeze
from reposhift.migration import rewrite
from reposhift.pipeline import reviewed
from reposhift.repair import repair


def test_stock_transform():
    target = rewrite(Path("fixtures/inventory/app.py").read_text())
    assert "from flask" not in target
    assert "await request.json()" in target
    assert "status_code=status" in target


def test_no_implicit_write_permission():
    with pytest.raises(ValueError):
        rewrite(
            Path("fixtures/inventory/app.py").read_text().replace("reserve", "other")
        )


def test_contract():
    source, _ = reviewed(Path("fixtures/inventory"))
    cases = inventory.scenario()
    assert len(inventory.routes(source.read_text())) == 8
    inventory.validate_coverage(source.read_text(), cases)
    with pytest.raises(ValueError):
        inventory.validate_coverage(source.read_text(), cases[:-1])
    rows = [{"id": c["id"], "status": c["status"]} for c in cases]
    freeze(cases, rows, rows, inventory.APP, "test")
    rows[-2]["status"] = 500
    with pytest.raises(ValueError):
        freeze(cases, rows, rows, inventory.APP, "test")


def test_dependency_drift(tmp_path):
    (tmp_path / "store.py").write_text("# changed")
    with pytest.raises(ValueError):
        inventory.checked_store(tmp_path)


def test_plan():
    result = CliRunner().invoke(
        app, ["migrate", "fixtures/inventory", "--goal", "flask-to-fastapi", "--plan"]
    )
    assert result.exit_code == 0 and "15 ordered" in result.output


def test_repair_inventory():
    source, _ = reviewed(Path("fixtures/inventory"))
    expected = {
        "id": "GET /health #1",
        "status": 200,
        "body": {"ready": True},
        "encoding": "json",
    }
    actual = dict(expected, body=[expected["body"], 200])
    assert "status_code=200" in repair(rewrite(source.read_text()), expected, actual)
