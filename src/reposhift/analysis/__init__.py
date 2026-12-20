"""Inventory direct Flask declarations without loading application modules."""

import ast
import tokenize
from pathlib import Path

from reposhift.contracts import Inventory, Route, Source

EXCLUDED = {".git", ".venv", ".local", "__pycache__", "runs", "node_modules"}


def route_path(call: ast.Call, method: str) -> str | None:
    match call.args:
        case [ast.Constant(value=str(path))] if path.startswith("/"):
            pass
        case _:
            return None
    if not call.keywords:
        return path
    if method == "route" and len(call.keywords) == 1:
        option = call.keywords[0]
        if option.arg == "methods" and isinstance(option.value, (ast.List, ast.Tuple)):
            match option.value.elts:
                case [ast.Constant(value="GET")]:
                    return path
    return None


def inspect_module(tree: ast.Module, source: Source, issues: list[str]) -> None:
    constructors: set[str] = set()
    imports: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
                if alias.name == "flask":
                    constructors.add((alias.asname or "flask") + ".Flask")
        elif isinstance(node, ast.ImportFrom):
            imports.add("." * node.level + (node.module or ""))
            if node.module == "flask" and not node.level:
                for alias in node.names:
                    if alias.name == "Flask":
                        constructors.add(alias.asname or "Flask")
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            if ast.unparse(node.value.func) in constructors:
                source.entries.extend(
                    t.id for t in node.targets if isinstance(t, ast.Name)
                )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for call in node.decorator_list:
                if not isinstance(call, ast.Call) or not isinstance(
                    call.func, ast.Attribute
                ):
                    continue
                owner = call.func.value
                if not isinstance(owner, ast.Name) or owner.id not in source.entries:
                    continue
                method = call.func.attr
                path = route_path(call, method) if method in {"get", "route"} else None
                if path is None:
                    issues.append(
                        f"{source.path}:{call.lineno} unsupported @{owner.id}.{method}"
                    )
                else:
                    source.routes.append(Route(path, node.name, call.lineno))
    source.imports = sorted(imports)


def analyze(root: Path) -> Inventory:
    result = Inventory()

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
                inspect_module(tree, source, result.issues)
            except (OSError, SyntaxError, UnicodeError, RecursionError) as error:
                result.issues.append(f"{source.path}: {error}")
    if sum(len(file.entries) for file in result.files) != 1:
        result.issues.append("Expected exactly one Flask entry point")
    if not any(file.routes for file in result.files):
        result.issues.append("No supported GET routes found")
    return result
