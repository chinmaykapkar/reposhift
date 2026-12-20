import json
import runpy
from pathlib import Path

from reposhift.workspace import apply_patch


def test_dashboard(tmp_path: Path):
    build = runpy.run_path("tools/build_dashboard.py")["build"]
    path = tmp_path / "index.html"
    build(path)
    page = path.read_text(encoding="utf-8")
    assert "connect-src 'none'" in page
    assert "https://" not in page
    data = json.loads(
        page.split('<script id="sample" type="application/json">')[1].split(
            "</script>"
        )[0]
    )
    assert data["ids"] == ["GET /checkout/7", "GET /shipping"]
    patch = tmp_path / "download.patch"
    patch.write_text(data["patch"], encoding="utf-8", newline="\n")
    fresh = apply_patch(
        Path("fixtures/flask_checkout/app.py"), patch, tmp_path / "copy"
    )
    assert "status_code=200" in fresh.read_text()
    assert "return quote, 200" not in fresh.read_text()
    assert "baseline.json" not in page
