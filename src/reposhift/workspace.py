"""Generate a relative patch and exercise it in a fresh, isolated directory."""

import difflib
import os
import subprocess
from pathlib import Path


def make_patch(before: str, after: str, path: Path) -> None:
    diff = difflib.unified_diff(
        before.splitlines(True), after.splitlines(True), "a/app.py", "b/app.py"
    )
    path.write_text("".join(diff), encoding="utf-8", newline="\n")


def snapshot(folder: Path, code: str) -> Path:
    folder.mkdir()
    target = folder / "app.py"
    target.write_text(code, encoding="utf-8", newline="\n")
    return target


def apply_patch(source: Path, patch: Path, folder: Path) -> Path:
    copy = snapshot(folder, source.read_text(encoding="utf-8"))
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(folder.resolve().parent)}
    subprocess.run(
        ["git", "apply", "--no-index", "--whitespace=error", str(patch.resolve())],
        cwd=folder,
        env=env,
        check=True,
        timeout=10,
        capture_output=True,
    )
    return copy


def copy_store(source: Path, folder: Path) -> None:
    from .inventory import checked_store

    with (folder / "store.py").open("xb") as handle:
        handle.write(checked_store(source.parent).read_bytes())
    checked_store(folder)
