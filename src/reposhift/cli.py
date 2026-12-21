import json
import subprocess
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import typer

from reposhift.analysis import analyze as inventory

from .gate_cli import check, freeze
from .onboarding import init
from .pipeline import characterize as capture
from .verification import migrate as execute_migration

app = typer.Typer(no_args_is_help=True, add_completion=False)


app.command()(init)
app.command()(freeze)
app.command()(check)


@app.callback()
def main() -> None:
    """Check API behavior across upgrades and migrate reviewed Flask samples."""


@app.command()
def analyze(
    path: Annotated[Path, typer.Argument(exists=True, file_okay=False, readable=True)],
) -> None:
    """Print a static JSON inventory without importing the target."""
    if path.is_symlink() or path.is_junction():
        raise typer.BadParameter("Choose a physical source directory")
    result = inventory(path)
    typer.echo(json.dumps(asdict(result), indent=2))
    if result.issues:
        raise typer.Exit(2)


@app.command()
def characterize(
    path: Path,
    image: Annotated[str, typer.Option()],
    out: Annotated[Path, typer.Option()],
) -> None:
    """Freeze repeatable GET observations from a reviewed Docker fixture (source checkout only)."""
    try:
        count = capture(path, image, out)
    except (ValueError, OSError, subprocess.SubprocessError, KeyError) as error:
        typer.echo(f"Blocked: {error}", err=True)
        raise typer.Exit(2) from error
    typer.echo(f"Baseline replay passed for {count} case(s) in {out}")


@app.command()
def migrate(
    path: Path,
    goal: Annotated[str, typer.Option()],
    out: Annotated[Path | None, typer.Option()] = None,
    image: Annotated[str, typer.Option(envvar="REPOSHIFT_IMAGE")] = "",
    target_image: Annotated[str, typer.Option(envvar="REPOSHIFT_TARGET_IMAGE")] = "",
    plan: Annotated[
        bool, typer.Option(help="Show scope and approvals without Docker execution.")
    ] = False,
) -> None:
    """Rewrite a reviewed Flask sample and verify its patch (source checkout only)."""
    if goal != "flask-to-fastapi":
        raise typer.BadParameter("expected flask-to-fastapi")
    try:
        from .inventory import APP
        from .pipeline import reviewed

        _, sha = reviewed(path)
        if plan:
            typer.echo(
                "Reviewed inventory only. 8 routes, 15 ordered requests, disposable SQLite."
                if sha == APP
                else "Reviewed fixture. GET requests only."
            )
            typer.echo(
                "Execution needs separate REPOSHIFT_IMAGE and REPOSHIFT_TARGET_IMAGE IDs. Output stays under runs/."
            )
            return
        if not image or not target_image:
            raise ValueError(
                "Prepare both Docker images and set REPOSHIFT_IMAGE and REPOSHIFT_TARGET_IMAGE. Use --plan to preview."
            )
        out = out or Path("runs") / uuid.uuid4().hex
        code = execute_migration(path, image, target_image, out)
    except (ValueError, OSError, subprocess.SubprocessError, KeyError) as error:
        typer.echo(f"Blocked: {error}", err=True)
        raise typer.Exit(2) from error
    report_path = out / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        for i, run in enumerate(report["history"]):
            typer.echo(
                f"Run {i + 1} ({run['stage']}): {run['passed']}/{report['cases']} matched"
            )
            for field in run["fields"]:
                typer.echo(f"  {field['case']}  {field['path']}  {field['kind']}")
            if i < len(report["repairs"]):
                repair = report["repairs"][i]
                typer.echo(f"Repair {repair['case']}: {repair['rule']}")
    if code:
        typer.echo(f"Response changed. Inspect {out}/report.json")
        raise typer.Exit(code)
    typer.echo(
        f"FastAPI matched the frozen Flask sample before and after patch application. See {out}/report.md"
    )
