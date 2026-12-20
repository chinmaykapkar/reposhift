"""Build a single offline checkout walkthrough without reading any run files."""

import difflib
import json
from pathlib import Path

from reposhift.analysis import analyze
from reposhift.harness import cases
from reposhift.migration import rewrite
from reposhift.pipeline import reviewed
from reposhift.repair import repair
from reposhift.verification import checksum


def build(output: Path) -> None:
    folder = Path("fixtures/flask_checkout")
    source, identity = reviewed(folder)
    inventory = analyze(folder)
    if inventory.issues:
        raise ValueError("Checkout fixture blocked")
    requests = cases([r.path for f in inventory.files for r in f.routes])
    original = source.read_text(encoding="utf-8")
    staged = rewrite(original)
    # Synthetic illustration of the recorded response shape, never a host Flask run.
    expected = {
        "id": requests[0]["id"],
        "encoding": "json",
        "status": 200,
        "body": {"total": 29},
    }
    fixed = repair(staged, expected, {**expected, "body": [expected["body"], 200]})
    if not fixed:
        raise ValueError("The example no longer matches the repair rule")
    patch = "".join(
        difflib.unified_diff(
            original.splitlines(True), fixed.splitlines(True), "a/app.py", "b/app.py"
        )
    )
    sample = {
        "ids": [r["id"] for r in requests],
        "source": identity,
        "first": checksum(staged),
        "final": checksum(fixed),
        "patch": patch,
    }
    assets = Path("tools/dashboard")
    html = (assets / "index.html").read_text(encoding="utf-8")
    for name in ("style.css", "app.js"):
        html = html.replace(
            "<!--" + name + "-->", (assets / name).read_text(encoding="utf-8")
        )
    html = html.replace("<!--sample-->", json.dumps(sample).replace("<", r"\u003c"))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build(Path("build/dashboard.html"))
