"""Reviewed stateful scenario. No implicit approval for other database apps."""

import ast
import hashlib
from pathlib import Path

APP = "d6f0f30488f403d2bedffbc19aea283aaa9f4cda2fe90ba3e0a7af72196b7a1c"
STORE = "06eb31b8e44ed95422177e800d3a60e25e00be69257503c0e7c85080dc03c51a"


def checked_store(folder: Path) -> Path:
    path = folder / "store.py"
    if (
        path.is_symlink()
        or path.resolve() != path.absolute()
        or hashlib.sha256(path.read_bytes()).hexdigest() != STORE
    ):
        raise ValueError("unapproved inventory dependency")
    return path


def scenario() -> list[dict]:
    steps = [
        ("GET", "/health", None, 200),
        ("GET", "/items", None, 200),
        ("POST", "/items", True, 400),
        ("POST", "/items", 5, 201),
        ("GET", "/items/1", None, 200),
        ("PUT", "/items/1", -1, 400),
        ("PUT", "/items/1", 8, 200),
        ("POST", "/items/1/reserve", 3, 200),
        ("POST", "/items/1/reserve", 6, 409),
        ("GET", "/stock", None, 200),
        ("GET", "/items", None, 200),
        ("DELETE", "/items/1", None, 200),
        ("GET", "/items/1", None, 404),
        ("DELETE", "/items/1", None, 404),
        ("GET", "/stock", None, 200),
    ]
    return [
        dict(
            id=method + " " + path + f" #{i}",
            method=method,
            path=path,
            status=status,
            **({"json": {"qty": qty}} if qty is not None else {}),
        )
        for i, (method, path, qty, status) in enumerate(steps, 1)
    ]


def routes(source: str) -> set[tuple[str, str]]:
    result = set()
    for fn in ast.parse(source).body:
        if isinstance(fn, ast.FunctionDef):
            call = fn.decorator_list[0]
            result.add(
                (call.func.attr.upper(), call.args[0].value.replace("<int:item>", "1"))
            )
    return result


def validate_coverage(source: str, requests: list[dict]) -> None:
    if (
        routes(source) != {(r["method"], r["path"]) for r in requests}
        or requests != scenario()
    ):
        raise ValueError("incomplete inventory scenario")


def transform(source: str) -> str:
    """Edit only the HTTP layer of the approved app."""
    if hashlib.sha256(source.encode()).hexdigest() != APP:
        raise ValueError("inventory source changed")
    lines = source.splitlines(keepends=True)
    lines[1] = (
        "from fastapi import FastAPI, Request\nfrom fastapi.responses import JSONResponse\n"
    )
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign):
            lines[node.lineno - 1] = "app = FastAPI()\n"
        if not isinstance(node, ast.FunctionDef):
            continue
        deco = node.decorator_list[0]
        lines[deco.lineno - 1] = lines[deco.lineno - 1].replace("<int:item>", "{item}")
        args = [arg.arg + ": int" for arg in node.args.args]
        expr = ast.unparse(node.body[0].value)
        if "request.get_json()" in expr:
            args.append("request: Request")
            expr = expr.replace("request.get_json()", "await request.json()")
        lines[node.lineno - 1] = (
            f"async def {node.name}({', '.join(args)}):\n"
            if node.name != "health"
            else lines[node.lineno - 1]
        )
        if expr.startswith("store."):
            lines[node.body[0].lineno - 1] = (
                f"    body, status = {expr}\n    return JSONResponse(body, status_code=status)\n"
            )
    result = "".join(lines)
    compile(result, "app.py", "exec")
    return result
