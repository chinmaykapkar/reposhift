import ast
import re

from reposhift.contracts import Inventory, Route, Source

from .graph import Bindings, module_name


def symbol(expr: ast.expr, names: Bindings) -> str:
    if isinstance(expr, ast.Name):
        return names.get(expr.id, expr.id)
    if isinstance(expr, ast.Attribute):
        return symbol(expr.value, names) + "." + expr.attr
    return ""


def path_for(call: ast.Call) -> str | None:
    options = {kw.arg: kw.value for kw in call.keywords}
    if len(options) != len(call.keywords) or len(call.args) > 1:
        return None
    rule = call.args[0] if call.args else options.pop("rule", None)
    if not isinstance(rule, ast.Constant) or not isinstance(rule.value, str):
        return None
    if (
        isinstance(call.func, ast.Attribute)
        and call.func.attr == "route"
        and "methods" in options
    ):
        methods = options.pop("methods")
        match methods:
            case (
                ast.List(elts=[ast.Constant(value="GET")])
                | ast.Tuple(elts=[ast.Constant(value="GET")])
            ):
                pass
            case _:
                return None
    if options or not re.fullmatch(
        r"/(?:[^<>]|<(?:(?:int|string):)?[a-zA-Z_]\w*>)*", rule.value
    ):
        return None
    return rule.value


def discover(
    result: Inventory, trees: dict[str, ast.Module], bindings: dict[str, Bindings]
) -> None:
    apps: set[str] = set()
    blueprints: set[str] = set()
    for file in result.files:
        if file.path not in trees:
            continue
        names = bindings[file.path]
        tree = trees[file.path]
        declarations: set[ast.Call] = set()
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)) or not isinstance(
                node.value, ast.Call
            ):
                continue
            kind = symbol(node.value.func, names)
            if kind not in {"flask.Flask", "flask.Blueprint"}:
                continue
            declarations.add(node.value)
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if not isinstance(target, ast.Name):
                    continue
                key = module_name(file.path) + "." + target.id
                names[target.id] = key
                if kind == "flask.Flask":
                    apps.add(key)
                    file.entries.append(target.id)
                    result.readiness.entry_points.append(
                        f"{file.path}:{node.lineno} {target.id}"
                    )
                else:
                    blueprints.add(key)
                    result.issues.append(
                        f"{file.path}:{node.lineno} blueprint requires review"
                    )
        for item in ast.walk(tree):
            where = f"{file.path}:{getattr(item, 'lineno', 0)}"
            if isinstance(item, ast.Call) and item not in declarations:
                func = symbol(item.func, names)
                if func == "flask.Flask":
                    result.issues.append(
                        f"{where} factory or indirect Flask construction"
                    )
                if func.endswith((".register_blueprint", ".add_url_rule")):
                    result.issues.append(f"{where} dynamic registration {func}")
                    result.readiness.skipped_routes += int(
                        func.endswith(".add_url_rule")
                    )
            if (
                isinstance(item, ast.Attribute)
                and symbol(item, names) == "flask.session"
            ):
                result.issues.append(f"{where} session requires review")
    for file in result.files:
        if file.path in trees:
            inspect_routes(
                trees[file.path], file, bindings[file.path], apps, blueprints, result
            )
    reachable: set[str] = set()
    pending = [file.path for file in result.files if file.entries]
    while pending:
        current = pending.pop()
        if current not in reachable:
            reachable.add(current)
            pending.extend(result.graph.dependencies[current])
    for file in result.files:
        if file.routes and file.path not in reachable:
            result.issues.append(
                f"{file.path}: routes unreachable from Flask entry point"
            )
    ready = result.readiness
    ready.supported_gets = sum(len(file.routes) for file in result.files)
    if len(ready.entry_points) != 1:
        result.issues.append("Expected exactly one Flask entry point")
    if not ready.supported_gets:
        result.issues.append("No supported GET routes found")
    if not result.issues:
        ready.status = "candidate"


def inspect_routes(
    tree: ast.Module,
    file: Source,
    names: Bindings,
    apps: set[str],
    blueprints: set[str],
    result: Inventory,
) -> None:
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for call in node.decorator_list:
            if not isinstance(call, ast.Call) or not isinstance(
                call.func, ast.Attribute
            ):
                continue
            owner = symbol(call.func.value, names)
            method = call.func.attr
            if owner not in apps | blueprints and method not in {
                "route",
                "get",
                "post",
                "put",
                "delete",
                "patch",
            }:
                continue
            reason = ""
            if owner in blueprints:
                reason = "blueprint"
            elif owner not in apps:
                reason = "unresolved owner"
            elif node not in tree.body:
                reason = "nested registration"
            elif method not in {"route", "get"}:
                reason = "method or hook"
            elif (path := path_for(call)) is not None:
                file.routes.append(Route(path, node.name, call.lineno))
                continue
            else:
                reason = "dynamic rule, converter, methods or options"
            result.issues.append(
                f"{file.path}:{call.lineno} unsupported @{owner}.{method}: {reason}"
            )
            result.readiness.skipped_routes += 1
