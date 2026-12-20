"""In-process requests to the public httpbin distribution, never httpbin.org."""

import os
from importlib.metadata import version

import pytest
from httpbin import app

CASES = {
    "query": "/get?qty=2",
    "echo": "/anything/orders/7",
    "headers": "/headers",
    "agent": "/user-agent",
    "origin": "/ip",
    "slides": "/json",
}
if os.getenv("UUID_CONTROL"):
    CASES = {"volatile": "/uuid"}


@pytest.mark.parametrize("label", CASES)
def test_response(label, reposhift):
    assert version("httpbin") == os.environ["RELEASE"]
    with app.test_client() as client:
        response = client.get(CASES[label], headers={"User-Agent": "RepoShift-Sample"})
        assert response.status_code == 200
        assert response.is_json
        reposhift(label, response)
