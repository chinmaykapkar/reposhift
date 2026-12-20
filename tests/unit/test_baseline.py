import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reposhift import runner
from reposhift.cli import app
from reposhift.harness import cases, freeze, verify

IMAGE = "sha256:" + "a" * 64
DATA = [
    {
        "id": "GET /a",
        "status": 200,
        "media": "application/json",
        "headers": {},
        "body": [1, 2],
    }
]


def test_cases():
    assert cases(["/z/<int:n>", "/a/<string:name>"]) == [
        {"id": "GET /a/Ada", "path": "/a/Ada"},
        {"id": "GET /z/7", "path": "/z/7"},
    ]
    with pytest.raises(ValueError):
        cases(["/a/<x>", "/a/Ada"])


@pytest.mark.parametrize("body", [[True, 2], [2, 1], [1.0, 2]])
def test_drift(body):
    with pytest.raises(ValueError, match="unstable"):
        freeze(cases(["/a"]), DATA, [dict(DATA[0], body=body)], "source", IMAGE)


def test_digest_and_empty():
    with pytest.raises(ValueError):
        freeze([], [], [], "source", IMAGE)
    frozen = freeze(cases(["/a"]), DATA, DATA, "source", IMAGE)
    verify(frozen, DATA)
    with pytest.raises(ValueError, match="drift"):
        verify(frozen, [dict(DATA[0], status=201)])
    frozen["policy"] = "changed"
    with pytest.raises(ValueError, match="digest"):
        verify(frozen, DATA)


def test_missing_docker(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(runner.shutil, "which", lambda *_: None)
    result = CliRunner().invoke(
        app,
        [
            "characterize",
            "fixtures/flask_demo",
            "--image",
            IMAGE,
            "--out",
            "runs/missing-docker-check",
        ],
    )
    assert result.exit_code == 2
    assert "Docker" in result.output
    assert not Path("runs/missing-docker-check").exists()


def test_limits():
    args = runner.command("sample", Path("app.py"), IMAGE, cases(["/a"]))
    for flag in [
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--user=65534:65534",
        "--pids-limit=32",
        "--pull=never",
        "--memory=128m",
    ]:
        assert flag in args
    assert json.loads(args[-1]) == cases(["/a"])
    with pytest.raises(ValueError):
        runner.command("sample", Path("app.py"), "latest", [])


def test_unapproved(tmp_path: Path):
    result = CliRunner().invoke(
        app,
        [
            "characterize",
            "fixtures/flask_blocked",
            "--image",
            IMAGE,
            "--out",
            str(tmp_path / "out"),
        ],
    )
    assert result.exit_code == 2
    assert "reviewed" in result.output
