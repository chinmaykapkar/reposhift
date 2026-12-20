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
    scope = {"__name__": "__main__", "__file__": "/subject.py"}
    exec(compile(source, "/subject.py", "exec"), scope)  # noqa: S102 - execute only the digest-checked buffer inside Docker
    fastapi = os.getenv("REPOSHIFT_TARGET") == "fastapi"
    if fastapi:
        from fastapi.testclient import TestClient

        client = TestClient(scope["app"], follow_redirects=False)
    else:
        client = scope["app"].test_client()
    records = []
    for case in json.loads(sys.argv[2]):
        response = client.get(case["path"])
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
