"""CI only. Exercise the patched script inside the offline target container."""

import subprocess
import sys
import time
from http.client import HTTPConnection


def main() -> None:
    with subprocess.Popen(
        [sys.executable, "-IB", "/subject.py"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as server:
        try:
            for _ in range(50):
                if server.poll() is not None:
                    raise RuntimeError("server exited during startup")
                client = HTTPConnection("127.0.0.1", 8000, timeout=2)
                try:
                    client.request("GET", "/")
                    response = client.getresponse()
                    if (
                        response.status != 200
                        or response.headers.get_content_type() != "text/html"
                        or response.read(128) != b"Hello World!"
                    ):
                        raise RuntimeError("unexpected HTTP response")
                    print("Patched launch passed on port 8000")
                    return
                except ConnectionRefusedError:
                    time.sleep(0.1)
                finally:
                    client.close()
            raise RuntimeError("server startup timed out")
        finally:
            server.terminate()


if __name__ == "__main__":
    main()
