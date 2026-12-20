import json
import runpy
from pathlib import Path


def test_static_reports(tmp_path: Path):
    build = runpy.run_path("tools/build_demo.py")["main"]
    build.__globals__["OUT"] = tmp_path
    build()
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert html.count("<article>") == 2
    assert "&lt;name&gt;" in html
    for name, status in [("flask_demo", "candidate"), ("flask_blocked", "blocked")]:
        assert f'href="./{name}.json"' in html
        data = json.loads((tmp_path / f"{name}.json").read_text(encoding="utf-8"))
        assert data["readiness"]["status"] == status
        assert data["readiness"]["skipped_routes"] == int(status == "blocked")
    assert "Simulate a renamed field" in html
    assert "FastAPI()" in html and "/hello/{name}" in html
    assert "<!--after-->" not in html
