"""Inventory direct Flask declarations without loading application modules."""

import ast
import tokenize
from pathlib import Path

from reposhift.contracts import Inventory, Source

from .graph import resolve
from .routes import discover

EXCLUDED = {".git", ".venv", ".local", "__pycache__", "runs", "node_modules"}


def analyze(root: Path) -> Inventory:
    result = Inventory()
    trees: dict[str, ast.Module] = {}

    def walk_error(error: OSError) -> None:
        result.issues.append(str(error))

    for folder, dirs, names in root.walk(on_error=walk_error):
        dirs[:] = sorted(
            d for d in dirs if d not in EXCLUDED and not (folder / d).is_junction()
        )
        for name in sorted(names):
            path = folder / name
            if path.suffix != ".py" or path.is_symlink() or not path.is_file():
                continue
            source = Source(path.relative_to(root).as_posix())
            result.files.append(source)
            try:
                with tokenize.open(path) as stream:
                    tree = ast.parse(stream.read(), filename=source.path)
                trees[source.path] = tree
            except (OSError, SyntaxError, UnicodeError, RecursionError) as error:
                result.issues.append(f"{source.path}: {error}")
    bindings = resolve(result, trees)
    discover(result, trees, bindings)
    return result
