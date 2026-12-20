from pathlib import Path

from reposhift.analysis import analyze

APP = "import flask as f\napi: f.Flask = f.Flask(__name__)\n"
GET = "@api.get('/ok')\ndef ok(): return {}\n"


def project(root: Path, files: dict[str, str]):
    for name, code in files.items():
        path = root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(code)
    return analyze(root)


def test_relative_graph_and_order(tmp_path: Path):
    report = project(
        tmp_path,
        {
            "pkg/__init__.py": "",
            "pkg/app.py": APP + "from . import helper as h\n" + GET,
            "pkg/helper.py": "import json\nfrom .data import value",
            "pkg/data.py": "value = 1",
        },
    )
    assert report.graph.dependencies["pkg/app.py"] == ["pkg/helper.py"]
    assert report.graph.order.index("pkg/data.py") < report.graph.order.index(
        "pkg/helper.py"
    )
    assert report.readiness.status == "candidate"
    assert report == analyze(tmp_path)


def test_all_cycles_and_self_loop(tmp_path: Path):
    report = project(
        tmp_path,
        {
            "a.py": "import b",
            "b.py": "import a",
            "c.py": "import c",
            "d.py": "import a",
        },
    )
    assert report.graph.cycles == [["a.py", "b.py"], ["c.py"]]
    assert report.graph.order == []
    assert report.readiness.status == "blocked"


def test_referenced_app_and_stacked_routes(tmp_path: Path):
    report = project(
        tmp_path,
        {
            "main.py": APP + "import views",
            "views.py": "from main import api as web\n@web.get('/one')\n"
            "@web.route(rule='/two/<int:id>', methods=('GET',))\ndef view(): pass",
        },
    )
    assert report.readiness.supported_gets == 2
    assert report.graph.cycles == [["main.py", "views.py"]]
    assert report.readiness.status == "blocked"


def test_nested_missing_import(tmp_path: Path):
    report = project(
        tmp_path,
        {"pkg/app.py": APP + GET + "def later():\n    from .missing import thing\n"},
    )
    assert any("pkg/app.py:6" in i and "missing" in i for i in report.issues)


def test_partial_coverage(tmp_path: Path):
    report = project(
        tmp_path,
        {
            "app.py": APP
            + GET
            + "@api.route('/mix', methods=['GET','POST'])\ndef mix(): pass\n"
            "@api.get(dynamic)\ndef other(): pass\n"
            "api.add_url_rule('/more', view_func=ok)\n"
        },
    )
    assert report.readiness.supported_gets == 1
    assert report.readiness.skipped_routes == 3
    assert report.readiness.status == "blocked"


def test_manual_review(tmp_path: Path):
    report = project(
        tmp_path,
        {
            "app.py": APP
            + GET
            + "from flask import Blueprint, session\nimport sqlalchemy\n"
            "bp = Blueprint('blue', __name__)\n@bp.get('/bp')\ndef view(): pass\n"
            "def create_app(): return f.Flask(__name__)\n"
        },
    )
    for reason in ["blueprint", "session", "database", "factory"]:
        assert any(reason in issue.lower() for issue in report.issues)
    assert report.readiness.skipped_routes == 1


def test_detached_routes(tmp_path: Path):
    report = project(
        tmp_path, {"app.py": APP, "views.py": "from app import api\n" + GET}
    )
    assert report.readiness.status == "blocked"
    assert any("unreachable" in issue for issue in report.issues)


def test_unresolved_absolute_local(tmp_path: Path):
    report = project(tmp_path, {"pkg/app.py": APP + GET + "import pkg.missing"})
    assert "pkg/app.py:5 unresolved local import pkg.missing" in report.issues
