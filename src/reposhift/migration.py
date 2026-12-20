"""Conservative source-span edits for the reviewed single-module Flask subset."""

import ast
import re


def rewrite(source: str) -> str:
    tree = ast.parse(source)
    lines = source.encode().splitlines(keepends=True)
    edits: list[tuple[int, int, bytes]] = []

    def replace(node: ast.AST, text: str) -> None:
        start = sum(map(len, lines[: node.lineno - 1])) + node.col_offset
        segment = ast.get_source_segment(source, node)
        if segment is None:
            raise ValueError("missing source span")
        edits.append((start, start + len(segment.encode()), text.encode()))

    if len(tree.body) < 3:
        raise ValueError("expected a Flask app and routes")
    imports, assignment, *handlers = tree.body
    if (
        ast.unparse(imports) != "from flask import Flask"
        or ast.unparse(assignment) != "app = Flask(__name__)"
    ):
        raise ValueError("unsupported Flask initialization")
    replace(imports, "from fastapi import FastAPI")
    replace(assignment.value, "FastAPI()")
    for fn in handlers:
        if not isinstance(fn, ast.FunctionDef) or len(fn.decorator_list) != 1:
            raise ValueError("expected a single route decorator")
        call = fn.decorator_list[0]
        if (
            not isinstance(call, ast.Call)
            or ast.unparse(call.func) not in {"app.get", "app.route"}
            or len(call.args) != 1
            or call.keywords
        ):
            raise ValueError("unsupported route declaration")
        rule = call.args[0]
        if (
            not isinstance(rule, ast.Constant)
            or not isinstance(rule.value, str)
            or not rule.value.startswith("/")
        ):
            raise ValueError("expected literal path")
        types = {}

        def parameter(match: re.Match[str], parameters: dict[str, str] = types) -> str:
            name = match[2]
            parameters[name] = "int" if match[1] == "int" else "str"
            return "{" + name + "}"

        path = re.sub(r"<(?:(int|string):)?([a-zA-Z_]\w*)>", parameter, rule.value)
        if any(c in path for c in "<>") or any(c in rule.value for c in "{}"):
            raise ValueError("unsupported path converter")
        args = fn.args
        if (
            set(types) != {a.arg for a in args.args}
            or args.defaults
            or args.posonlyargs
            or args.kwonlyargs
            or args.vararg
            or args.kwarg
        ):
            raise ValueError("path parameters do not match handler")
        for arg in args.args:
            replace(arg, f"{arg.arg}: {types[arg.arg]}")
        replace(
            call,
            f'app.get("{path}")'
            if '"' not in path and "\\" not in path
            else f"app.get({path!r})",
        )
    data = source.encode()
    for start, end, text in sorted(edits, reverse=True):
        data = data[:start] + text + data[end:]
    result = data.decode()
    compile(result, "app.py", "exec")
    return result
