"""Container entry point. Never import fixture code in the controller."""

import base64
import hashlib
import json
import os
import sys
from pathlib import Path


def main() -> None:
    source = Path("/subject.py").read_text(encoding="utf-8")
    if hashlib.sha256(source.encode()).hexdigest() != sys.argv[1]:
        raise ValueError("Source changed")
    if len(sys.argv) == 4:
        import types

        module = types.ModuleType("store")
        code = Path("/store.py").read_bytes()
        if hashlib.sha256(code).hexdigest() != sys.argv[3]:
            raise ValueError("store changed")
        exec(compile(code, "/store.py", "exec"), module.__dict__)  # noqa: S102 - reviewed dependency inside restricted Docker only
        sys.modules["store"] = module
    scope = {"__name__": "subject", "__file__": "/subject.py"}
    exec(compile(source, "/subject.py", "exec"), scope)  # noqa: S102 - execute only the digest-checked buffer inside Docker
    fastapi = os.getenv("REPOSHIFT_TARGET") == "fastapi"
    if fastapi:
        from fastapi.testclient import TestClient

        client = TestClient(scope["app"], follow_redirects=False)
    else:
        client = scope["app"].test_client()
    records = []
    for case in json.loads(sys.argv[2]):
        kwargs = {"json": case["json"]} if "json" in case else {}
        method = case.get("method", "GET")
        if method not in {"GET", "POST", "PUT", "DELETE"}:
            raise ValueError("unsupported method")
        response = getattr(client, method.lower())(case["path"], **kwargs)
        media = response.headers.get("content-type", "").split(";")[0].strip()
        data = response.content if fastapi else response.data
        is_json = media == "application/json" or media.endswith("+json")
        body = json.loads(data) if is_json else base64.b64encode(data).decode()
        records.append(
            {
                "id": case["id"],
                "status": response.status_code,
                "media": media,
                "headers": {
                    key: response.headers[key]
                    for key in ("Location", "Cache-Control", "Content-Language")
                    if key in response.headers
                },
                "body": body,
                "encoding": "json" if is_json else "base64",
            }
        )
    print(json.dumps(records, allow_nan=False))


if __name__ == "__main__":
    main()
