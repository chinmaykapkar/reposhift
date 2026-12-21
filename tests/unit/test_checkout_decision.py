"""Exercise the decision at the pipeline boundary without running any app code."""

import json
from pathlib import Path

import pytest

from reposhift import verification
from reposhift.harness import cases, freeze
from reposhift.pipeline import reviewed


@pytest.mark.parametrize("price", [29, 34])
def test_checkout_decision(price: int, monkeypatch, tmp_path: Path):
    folder = Path("fixtures/flask_checkout")
    _, sha = reviewed(folder)
    requests = cases(["/checkout/<int:cart_id>", "/shipping"])
    original = [
        {"id": case["id"], "status": 200, "encoding": "json", "body": body}
        for case, body in zip(requests, [{"total": 29}, {"standard": 4}], strict=True)
    ]
    baseline = tmp_path / "baseline.json"
    saved = json.dumps(freeze(requests, original, original, sha, "legacy")).encode()
    baseline.write_bytes(saved)
    monkeypatch.setattr(verification, "characterize", lambda *_: len(requests))
    calls = []

    def observe(source, image, rows, checksum):
        assert rows == requests
        assert baseline.read_bytes() == saved
        calls.append(source.parent.name)
        if "return quote, 200" in source.read_text():
            return [dict(original[0], body=[{"total": price}, 200]), original[1]]
        return [dict(original[0], body={"total": price}), original[1]]

    monkeypatch.setattr(verification, "observe", observe)
    status = verification.migrate(folder, "legacy", "target", tmp_path)
    report = json.loads((tmp_path / "report.json").read_text())
    assert baseline.read_bytes() == saved
    if price == 34:
        assert status == 1 and report["status"] == "drift"
        assert calls == ["staged"] and not report["repairs"]
        assert not (tmp_path / "migration.patch").exists()
        assert not (tmp_path / "tests").exists()
    else:
        assert status == 0 and report["status"] == "passed"
        assert calls == ["staged", "repair-1", "patched"]
        assert len(report["repairs"]) == 1
        assert (tmp_path / "migration.patch").is_file()
