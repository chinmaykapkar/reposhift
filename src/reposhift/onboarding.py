"""Repository-local onboarding. Never edit test configuration implicitly."""

from importlib.resources import files
from pathlib import Path

import typer

from .gate import local


def init(dry_run: bool = False) -> None:
    """Add a local Codex skill and ignored capture directory without overwriting edits."""
    skill = files("reposhift").joinpath("SKILL.md").read_text(encoding="utf-8")
    try:
        wanted = {
            local(Path(".agents/skills/reposhift/SKILL.md")): skill,
            local(Path(".reposhift/.gitignore")): "*\n",
        }
        for path, content in wanted.items():
            if path.exists() and (
                not path.is_file() or path.read_text(encoding="utf-8") != content
            ):
                raise ValueError(
                    "existing file differs: " + str(path.relative_to(Path.cwd()))
                )
        for path, content in wanted.items():
            status = (
                "unchanged"
                if path.exists()
                else "would create"
                if dry_run
                else "created"
            )
            if not dry_run and not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x", encoding="utf-8", newline="\n") as handle:
                    handle.write(content)
            typer.echo(f"{status} {path.relative_to(Path.cwd())}")
    except (OSError, ValueError) as exc:
        typer.echo(f"Blocked: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(
        "Next: add reposhift('case-name', response) to a test using the reposhift fixture."
    )
    typer.echo(
        "python -m pytest -p reposhift.pytest_plugin --reposhift-out .reposhift/old-a.json"
    )
