import json
import subprocess
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import typer

from reposhift.analysis import analyze as inventory

from .pipeline import characterize as capture
from .verification import migrate as execute_migration

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def main() -> None:
    """Inspect Flask applications before migrating to FastAPI."""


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
    """Freeze repeatable GET observations from a reviewed Docker fixture."""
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
    out: Annotated[Path, typer.Option()],
    image: Annotated[str, typer.Option(envvar="REPOSHIFT_IMAGE")],
    target_image: Annotated[str, typer.Option(envvar="REPOSHIFT_TARGET_IMAGE")],
) -> None:
    """Rewrite a reviewed Flask sample and verify a freshly applied patch."""
    if goal != "flask-to-fastapi":
        raise typer.BadParameter("expected flask-to-fastapi")
    try:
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
            if i < len(report["repairs"]):
                repair = report["repairs"][i]
                typer.echo(f"Repair {repair['case']}: {repair['rule']}")
    if code:
        typer.echo(f"Response changed. Inspect {out}/report.json")
        raise typer.Exit(code)
    typer.echo(
        f"FastAPI matched the frozen Flask sample before and after patch application. See {out}/report.md"
    )
