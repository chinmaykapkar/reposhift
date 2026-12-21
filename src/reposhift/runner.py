"""Bounded Docker CLI adapter for approved single-file samples."""

import json
import re
import shutil
import subprocess
import threading
import uuid
from pathlib import Path

from .harness import Records

LIMIT = 65536


def command(
    name: str, source: Path, image: str, requests: Records, checksum: str = ""
) -> list[str]:
    if not re.fullmatch("sha256:[a-f0-9]{64}", image):
        raise ValueError("expected immutable Docker image ID")
    if "," in str(source):
        raise ValueError("unsupported mount path")
    return [
        "run",
        "--name",
        name,
        "--rm",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--pids-limit=32",
        "--memory=128m",
        "--memory-swap=128m",
        "--cpus=0.5",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=8m",
        "--log-driver=none",
        "--mount",
        f"type=bind,src={source},dst=/subject.py,readonly",
        image,
        checksum,
        json.dumps(requests),
    ]


def observe(source: Path, image: str, requests: Records, checksum: str) -> Records:
    docker = shutil.which("docker")
    if not docker:
        raise ValueError("Docker unavailable")
    name = "reposhift-" + uuid.uuid4().hex
    args = command(name, source, image, requests, checksum)
    if any("method" in case for case in requests):
        from .inventory import STORE, checked_store, scenario

        if requests != scenario():
            raise ValueError("unreviewed requests")
        module = checked_store(source.parent)
        args[-3:-3] = ["--mount", f"type=bind,src={module},dst=/store.py,readonly"]
        args.append(STORE)
    output = bytearray()
    with subprocess.Popen(
        [docker, *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        shell=False,
    ) as proc:

        def read() -> None:
            assert proc.stdout is not None
            output.extend(proc.stdout.read(LIMIT + 1))
            if len(output) > LIMIT:
                proc.kill()

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        try:
            proc.wait(timeout=25)
            reader.join(timeout=2)
            if reader.is_alive() or len(output) > LIMIT:
                raise ValueError("Docker output limit")
            if proc.returncode:
                raise ValueError("Docker run failed. Check daemon and prepared image.")
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Docker timeout") from exc
        finally:
            if proc.poll() is None:
                proc.kill()
            if proc.returncode != 0:
                subprocess.run(
                    [docker, "rm", "-f", name],
                    check=False,
                    timeout=5,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
    records = json.loads(output)
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError("invalid Docker response")
    return records
