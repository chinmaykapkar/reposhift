import json
from pathlib import Path

from typer.testing import CliRunner

from reposhift.cli import app


def analyze(path: Path):
    return CliRunner().invoke(app, ["analyze", str(path)])


def test_static_inventory(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "from flask import Flask as F\n"
        "raise RuntimeError('must never execute')\n"
        "app = F(__name__)\n"
        "@app.route('/items/<int:id>')\n"
        "def item(id): return {}\n"
    )
    result = analyze(tmp_path)
    assert result.exit_code == 0
    report = json.loads(result.stdout)
    assert report["files"][0]["imports"] == ["flask"]
    assert report["files"][0]["entries"] == ["app"]
    assert report["files"][0]["routes"] == [
        {"path": "/items/<int:id>", "handler": "item", "line": 4}
    ]


def test_demo():
    result = analyze(Path("fixtures/flask_demo"))
    assert result.exit_code == 0
    assert json.loads(result.stdout)["files"][0]["routes"][0]["path"] == "/hello/<name>"


def test_parse_error(tmp_path: Path):
    (tmp_path / "bad.py").write_text("def broken(")
    result = analyze(tmp_path)
    assert result.exit_code == 2
    assert "bad.py" in result.output


def test_no_flask(tmp_path: Path):
    (tmp_path / "other.py").write_text("@client.get('/fake')\ndef fake(): pass")
    assert analyze(tmp_path).exit_code == 2


def test_unsupported_method(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "from flask import Flask\napp=Flask(__name__)\n"
        "@app.route('/write', methods=['POST'])\ndef write(): pass"
    )
    result = analyze(tmp_path)
    assert result.exit_code == 2
    assert "unsupported" in result.output.lower()
