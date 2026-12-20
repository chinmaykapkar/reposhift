import ast
import sys
from graphlib import CycleError, TopologicalSorter

from reposhift.contracts import Inventory, Source

type Bindings = dict[str, str]


def cycle_groups(edges: dict[str, list[str]]) -> list[list[str]]:
    """Iterative Kosaraju traversal keeps deep import chains off the call stack."""
    reverse: dict[str, list[str]] = {name: [] for name in edges}
    for name, deps in edges.items():
        for dep in deps:
            reverse[dep].append(name)
    seen: set[str] = set()
    finish: list[str] = []
    for root in edges:
        stack = [(root, False)]
        while stack:
            name, done = stack.pop()
            if done:
                finish.append(name)
            elif name not in seen:
                seen.add(name)
                stack.append((name, True))
                stack.extend((dep, False) for dep in edges[name])
    groups = []
    while finish:
        root = finish.pop()
        if root not in seen:
            continue
        pending = [root]
        group = []
        while pending:
            name = pending.pop()
            if name in seen:
                seen.remove(name)
                group.append(name)
                pending.extend(reverse[name])
        if len(group) > 1 or root in edges[root]:
            groups.append(sorted(group))
    return sorted(groups)


def module_name(path: str) -> str:
    return path.removesuffix(".py").removesuffix("/__init__").replace("/", ".")


def resolve(result: Inventory, trees: dict[str, ast.Module]) -> dict[str, Bindings]:
    modules: dict[str, str] = {}
    for file in result.files:
        key = module_name(file.path)
        if key in modules:
            result.issues.append(f"{file.path}: ambiguous module {key}")
        modules[key] = file.path
    roots = {key.split(".")[0] for key in modules}
    external: set[str] = set()
    bindings: dict[str, Bindings] = {}
    graph = result.graph
    for file in result.files:
        bindings[file.path] = {}
        deps = set()
        tree = trees.get(file.path)
        if tree:
            deps = imports(
                tree, file, modules, roots, external, bindings[file.path], result.issues
            )
        graph.dependencies[file.path] = sorted(deps)
    graph.external = sorted(external)
    try:
        graph.order = list(TopologicalSorter(graph.dependencies).static_order())
    except CycleError:
        graph.cycles = cycle_groups(graph.dependencies)
        result.issues.extend(
            "Import cycle: " + ", ".join(group) for group in graph.cycles
        )
    return bindings


def imports(
    tree: ast.Module,
    file: Source,
    modules: dict[str, str],
    roots: set[str],
    external: set[str],
    bindings: Bindings,
    issues: list[str],
) -> set[str]:
    deps: set[str] = set()
    raw: set[str] = set()
    package = file.path.split("/")[:-1]
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        where = f"{file.path}:{node.lineno}"
        base = ""
        relative = False
        if isinstance(node, ast.ImportFrom):
            raw.add("." * node.level + (node.module or ""))
            relative = node.level > 0
            if node.level > len(package):
                issues.append(
                    f"{where} unresolved relative import {node.module or '.'}"
                )
                continue
            parts = package[: len(package) - node.level + 1] if relative else []
            base = ".".join(parts + ([node.module] if node.module else []))
        for alias in node.names:
            if isinstance(node, ast.Import):
                raw.add(alias.name)
                target = alias.name
                local = alias.asname or target.split(".")[0]
                symbol = target if alias.asname else local
            else:
                symbol = base + "." + alias.name
                local = alias.asname or alias.name
                target = symbol if symbol in modules or not node.module else base
                if alias.name == "*":
                    issues.append(f"{where} wildcard import requires review")
            if node in tree.body:
                bindings[local] = symbol
            root = target.split(".")[0]
            if target in modules:
                deps.add(modules[target])
            elif relative or root in roots:
                issues.append(f"{where} unresolved local import {target}")
            elif root not in sys.stdlib_module_names:
                external.add(target)
            if root in {
                "sqlalchemy",
                "flask_sqlalchemy",
                "sqlite3",
                "pymongo",
                "psycopg",
                "psycopg2",
            }:
                issues.append(f"{where} database dependency {root}")
            if symbol == "flask.session":
                issues.append(f"{where} session requires review")
    file.imports = sorted(raw)
    return deps
