"""Container entry point. Never import fixture code in the controller."""

import base64
import hashlib
import json
import sys
from pathlib import Path


def main() -> None:
    source = Path("/subject.py").read_text(encoding="utf-8")
    if hashlib.sha256(source.encode()).hexdigest() != sys.argv[1]:
        raise ValueError("Source changed")
    scope = {"__name__": "__main__", "__file__": "/subject.py"}
    exec(compile(source, "/subject.py", "exec"), scope)  # noqa: S102 - execute only the digest-checked buffer inside Docker
    client = scope["app"].test_client()
    records = []
    for case in json.loads(sys.argv[2]):
        response = client.get(case["path"])
        body = (
            response.get_json()
            if response.is_json
            else base64.b64encode(response.data).decode()
        )
        records.append(
            {
                "id": case["id"],
                "status": response.status_code,
                "media": response.mimetype,
                "headers": {
                    key: response.headers[key]
                    for key in ("Location", "Cache-Control", "Content-Language")
                    if key in response.headers
                },
                "body": body,
                "encoding": "json" if response.is_json else "base64",
            }
        )
    print(json.dumps(records, allow_nan=False))


if __name__ == "__main__":
    main()
