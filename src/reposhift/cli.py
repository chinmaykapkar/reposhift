import json
import subprocess
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import typer

from reposhift.analysis import analyze as inventory

from .pipeline import characterize as capture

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
