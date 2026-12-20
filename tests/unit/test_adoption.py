import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reposhift.cli import app

runner = CliRunner()


def test_init(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    skill = Path(".agents/skills/reposhift/SKILL.md")
    assert runner.invoke(app, ["init", "--dry-run"]).exit_code == 0
    assert not skill.exists()
    assert runner.invoke(app, ["init"]).exit_code == 0
    assert skill.read_text().startswith("---\nname: reposhift\ndescription:")
    assert Path(".reposhift/.gitignore").read_text().strip() == "*"
    assert runner.invoke(app, ["init"]).exit_code == 0
    skill.write_text("custom")
    assert runner.invoke(app, ["init"]).exit_code == 2
    assert skill.read_text() == "custom"


def test_repo_skill_matches_package():
    assert (
        Path(".agents/skills/reposhift/SKILL.md").read_text()
        == Path("src/reposhift/SKILL.md").read_text()
    )


SUITE = """from types import SimpleNamespace

def test_quote(reposhift):
    reply=SimpleNamespace(status_code=200,headers={"Content-Type":"application/json; charset=utf-8"},content=b'{"price":29}')
    reposhift("cart",reply)
"""


def run_suite(folder: Path, *args: str, source: str = SUITE):
    (folder / "test_sample.py").write_text(source)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "reposhift.pytest_plugin", *args],
        cwd=folder,
        env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTEST_ADDOPTS": ""},
        timeout=30,
        capture_output=True,
        text=True,
        check=False,
    )


def test_portable_pytest(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert run_suite(tmp_path).returncode == 0
    assert not Path(".reposhift").exists()
    for name in ["first", "second"]:
        result = run_suite(tmp_path, "--reposhift-out", f".reposhift/{name}.json")
        assert result.returncode == 0, result.stdout
    assert (
        runner.invoke(
            app,
            [
                "freeze",
                ".reposhift/first.json",
                ".reposhift/second.json",
                "--out",
                ".reposhift/gold.json",
            ],
        ).exit_code
        == 0
    )
    args = ("--reposhift-check", ".reposhift/gold.json")
    assert run_suite(tmp_path, *args).returncode == 0
    changed = run_suite(tmp_path, *args, source=SUITE.replace("29", "34"))
    assert changed.returncode == 1
    assert "/body/price" in changed.stdout
    missing = run_suite(tmp_path, *args, source=SUITE.replace("cart", "other"))
    assert missing.returncode == 2


@pytest.mark.parametrize(
    "source",
    [
        SUITE + "    assert False\n",
        SUITE + '    reposhift("cart",reply)\n',
        SUITE.replace("application/json", "text/html"),
        "def test_empty(): pass\n",
    ],
)
def test_fail_closed(tmp_path: Path, source: str):
    result = run_suite(tmp_path, "--reposhift-out", "failed.json", source=source)
    assert result.returncode != 0
    assert not (tmp_path / "failed.json").exists()


@pytest.mark.parametrize("args", [("--collect-only",), ("-p", "no:terminal")])
def test_incomplete_collection(tmp_path: Path, args):
    source = (
        SUITE
        + "\nimport pytest\n@pytest.mark.skip(reason='missing data')\ndef test_later(): pass\n"
    )
    result = run_suite(
        tmp_path, *args, "--reposhift-out", "partial.json", source=source
    )
    assert result.returncode in (2, 4)
    assert not (tmp_path / "partial.json").exists()


def test_conflicting_modes(tmp_path: Path):
    result = run_suite(
        tmp_path, "--reposhift-out", "capture.json", "--reposhift-check", "other.json"
    )
    assert result.returncode == 4
    assert not (tmp_path / "capture.json").exists()
