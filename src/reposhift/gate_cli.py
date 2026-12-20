import json
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import typer

from .gate import check_files, freeze_files


def display(result: dict, as_json: bool) -> None:
    if as_json:
        typer.echo(json.dumps(result, sort_keys=True))
    elif "error" in result:
        typer.echo("Blocked: " + result["error"], err=True)
    elif result["status"] == "frozen":
        typer.echo(f"Frozen {result['cases']} stable cases. Keep the baseline private.")
    else:
        typer.echo(
            f"{result['status'].upper()} | {result['matched']}/{result['cases']} cases matched"
        )
        for key in ("missing", "extra"):
            for name in result[key]:
                typer.echo(f"{key}: {name}")
        for item in result["changes"]:
            pointer = json.dumps(item["path"])[1:-1]
            typer.echo(f"{item['case']}  {pointer}  {item['kind']}")
        if result["change_count"] > len(result["changes"]):
            typer.echo(f"Showing first 100 of {result['change_count']} differences")
    code = {"matched": 0, "frozen": 0, "drift": 1}.get(result["status"], 2)
    if code:
        raise typer.Exit(code)


def run(action: Callable[..., dict], as_json: bool, *paths: Path) -> None:
    try:
        result = action(*paths)
    except FileExistsError:
        result = {"status": "blocked", "error": "output exists, choose a new baseline"}
    except (OSError, RecursionError):
        result = {"status": "blocked", "error": "file unavailable or nesting too deep"}
    except ValueError as exc:
        result = {"status": "blocked", "error": str(exc)}
    display(result, as_json)


def freeze(
    first: Path,
    second: Path,
    out: Annotated[Path, typer.Option()],
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Save a baseline only when two legacy JSON captures agree."""
    run(freeze_files, as_json, first, second, out)


def check(
    baseline: Path,
    candidate: Path,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Compare a JSON test capture against a frozen baseline. Exit 1 on drift, 2 on incomplete input."""
    run(check_files, as_json, baseline, candidate)
