"""Render only the two reviewed synthetic fixtures for static hosting."""

import json
from dataclasses import asdict
from html import escape
from pathlib import Path

from reposhift.analysis import analyze
from reposhift.migration import rewrite

OUT = Path("dist")


def render(folder: str, expected: str) -> str:
    report = analyze(Path("fixtures") / folder)
    ready = report.readiness
    if ready.status != expected or ready.supported_gets != 1:
        raise ValueError(f"Unexpected fixture report for {folder}")
    data = json.dumps(asdict(report), indent=2)
    (OUT / f"{folder}.json").write_text(data, encoding="utf-8")
    rows = "".join(
        f"<p><b>GET</b> <code>{escape(route.path)}</code> &middot; "
        f"{escape(file.path)} line {route.line}</p>"
        for file in report.files
        for route in file.routes
    )
    issues = "".join(f"<li>{escape(i)}</li>" for i in report.issues)
    order = " &rarr; ".join(map(escape, report.graph.order))
    guidance = (
        "Review the POST behavior on /profile before splitting this route."
        if report.issues
        else "Next, capture responses from the legacy app before changing it."
    )
    return f"""<article><strong class="{expected}">{expected}</strong>
    <h2>{escape(folder)}</h2><p>{ready.supported_gets} supported GET &middot;
    {ready.skipped_routes} skipped</p>{rows}<h3>Dependency order</h3>
    <code>{order}</code><ul>{issues}</ul><p>{guidance}</p>
    <details><summary>Inspect JSON</summary><pre>{escape(data)}</pre></details>
    <a href="./{folder}.json" download>Download report &darr;</a></article>"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    cards = render("flask_demo", "candidate") + render("flask_blocked", "blocked")
    template = Path("tools/demo.html").read_text(encoding="utf-8")
    before = Path("fixtures/flask_demo/app.py").read_text(encoding="utf-8")
    template = template.replace("<!--before-->", escape(before)).replace(
        "<!--after-->", escape(rewrite(before))
    )
    (OUT / "index.html").write_text(
        template.replace("<!--cards-->", cards), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
