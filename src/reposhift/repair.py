"""A narrow repair for Flask's (JSON object, HTTP status) convention."""

import ast
import re
from dataclasses import dataclass, field

from .harness import canonical, digest


@dataclass
class StopPolicy:
    signatures: set[str] = field(default_factory=set)
    previous: int | None = None

    def stop(self, failures: list, count: int) -> str | None:
        signature = digest(failures)
        if signature in self.signatures:
            return "repeated failure"
        if len(self.signatures) >= 3:
            return "repair budget exhausted"
        if self.previous is not None and count >= self.previous:
            return "no progress"
        self.signatures.add(signature)
        self.previous = count
        return None


def repair(code: str, expected: dict, actual: dict) -> str | None:
    """Only unwrap a pair when the status, body and source independently agree."""
    if expected.get("encoding") != "json" or not isinstance(expected.get("body"), dict):
        return None
    status = expected["status"]
    wrapped = {**expected, "body": [expected["body"], status], "status": 200}
    if canonical(actual) != canonical(wrapped):
        return None
    candidates = []
    for fn in ast.parse(code).body:
        if not isinstance(fn, ast.FunctionDef) or len(fn.decorator_list) != 1:
            continue
        call = fn.decorator_list[0]
        if (
            not isinstance(call, ast.Call)
            or call.keywords
            or ast.unparse(call.func) != "app.get"
        ):
            continue
        if len(call.args) != 1 or not isinstance(call.args[0], ast.Constant):
            continue
        path = call.args[0].value
        if not isinstance(path, str):
            continue
        for arg in fn.args.args:
            value = (
                "7"
                if arg.annotation and ast.unparse(arg.annotation) == "int"
                else "Ada"
            )
            path = path.replace("{" + arg.arg + "}", value)
        if "GET " + path == expected["id"].removesuffix(" #1") and not re.search(
            r"[{}]", path
        ):
            candidates.append((fn, call))
    if len(candidates) != 1:
        return None
    fn, call = candidates[0]
    returns = [node for node in ast.walk(fn) if isinstance(node, ast.Return)]
    if returns != [fn.body[-1]]:
        return None
    pair = returns[0].value
    if not isinstance(pair, ast.Tuple) or len(pair.elts) != 2:
        return None
    body, marker = pair.elts
    if (
        not isinstance(marker, ast.Constant)
        or type(marker.value) is not int
        or marker.value != status
    ):
        return None
    if (
        not isinstance(body, (ast.Name, ast.Dict))
        or pair.lineno != pair.end_lineno
        or call.lineno != call.end_lineno
    ):
        return None
    lines = code.encode().splitlines(keepends=True)
    line = lines[pair.lineno - 1]
    lines[pair.lineno - 1] = (
        line[: pair.col_offset]
        + line[body.col_offset : body.end_col_offset]
        + line[pair.end_col_offset :]
    )
    line = lines[call.lineno - 1]
    pos = call.end_col_offset - 1
    lines[call.lineno - 1] = (
        line[:pos] + f", status_code={status}".encode() + line[pos:]
    )
    fixed = b"".join(lines).decode()
    compile(fixed, "app.py", "exec")
    return fixed
