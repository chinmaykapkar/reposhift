import ast
from pathlib import Path

import pytest

from reposhift.migration import rewrite
from reposhift.workspace import apply_patch, make_patch

DEMO = Path("fixtures/flask_demo/app.py").read_text()


def test_rewrite_preserves_body_and_comment():
    code = DEMO.replace("def hello", "# keep this\ndef hello")
    target = rewrite(code)
    assert "from fastapi import FastAPI" in target
    assert "app = FastAPI()" in target
    assert '@app.get("/hello/{name}")' in target
    assert "# keep this" in target
    assert target.endswith('    return {"hello": name}\n')
    ast.parse(target)


def test_integer_path():
    target = rewrite(DEMO.replace("<name>", "<int:name>"))
    assert "name: int" in target
    assert "{name}" in target


@pytest.mark.parametrize(
    "code",
    [
        DEMO.replace(".get(", ".post("),
        DEMO.replace("<name>", "<path:name>"),
        DEMO.replace("hello(name)", "hello(other)"),
        DEMO.replace("Flask(__name__)", "Flask(__name__,debug=True)"),
    ],
)
def test_refuse_partial_rewrites(code):
    with pytest.raises(ValueError):
        rewrite(code)


def test_patch_roundtrip(tmp_path: Path):
    original = tmp_path / "original.py"
    original.write_text(DEMO)
    patch = tmp_path / "migration.patch"
    make_patch(DEMO, rewrite(DEMO), patch)
    rebuilt = apply_patch(original, patch, tmp_path / "fresh")
    assert rebuilt.read_text() == rewrite(DEMO)
    assert original.read_text() == DEMO


def test_target_drift(monkeypatch, tmp_path: Path):
    import json

    from reposhift import verification
    from reposhift.harness import cases, freeze
    from reposhift.pipeline import reviewed

    folder = Path("fixtures/flask_demo")
    _, sha = reviewed(folder)
    rows = [{"id": "GET /hello/Ada", "status": 200, "body": {"hello": "Ada"}}]
    baseline = freeze(cases(["/hello/<name>"]), rows, rows, sha, "legacy")
    data = json.dumps(baseline)
    (tmp_path / "baseline.json").write_text(data)
    monkeypatch.setattr(verification, "characterize", lambda *_: 1)
    monkeypatch.setattr(
        verification, "observe", lambda *_: [dict(rows[0], body={"name": "Ada"})]
    )
    assert verification.migrate(folder, "legacy", "target", tmp_path) == 1
    assert (tmp_path / "baseline.json").read_text() == data
    assert json.loads((tmp_path / "report.json").read_text())["status"] == "drift"
    fields = json.loads((tmp_path / "report.json").read_text())["history"][0]["fields"]
    assert {field["path"] for field in fields} == {"/body/hello", "/body/name"}
    assert not (tmp_path / "patched").exists()


UPSTREAM = Path("fixtures/awesome_compose/app.py").read_text()


def test_compose_migration():
    result = rewrite(UPSTREAM)
    assert "response_class=HTMLResponse" in result
    assert "uvicorn.run(app, host=" in result
    assert "port=8000" in result
    assert "app.run(" not in result


@pytest.mark.parametrize("change", ["debug=True", "port=get_port()", "**options"])
def test_reject_unknown_launch(change):
    with pytest.raises(ValueError):
        rewrite(UPSTREAM.replace("port=8000", change))
