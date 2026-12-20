from pathlib import Path

import pytest

from reposhift.migration import rewrite
from reposhift.repair import StopPolicy, repair

CODE = rewrite(Path("fixtures/flask_checkout/app.py").read_text())
EXPECTED = {
    "id": "GET /checkout/7",
    "status": 200,
    "body": {"total": 29},
    "headers": {},
    "media": "application/json",
    "encoding": "json",
}
ACTUAL = dict(EXPECTED, body=[{"total": 29}, 200])


def test_tuple_repair_preserves_calculation():
    fixed = repair(CODE, EXPECTED, ACTUAL)
    assert fixed == CODE.replace("return quote, 200", "return quote").replace(
        'app.get("/checkout/{cart_id}")',
        'app.get("/checkout/{cart_id}", status_code=200)',
    )
    assert repair(fixed, EXPECTED, ACTUAL) is None


@pytest.mark.parametrize(
    "bad",
    [
        {"body": [{"total": 30}, 200]},
        {"status": 500},
        {"body": [{"total": 29}, True]},
        {"headers": {"Location": "/"}},
        {"id": "GET /shipping"},
    ],
)
def test_unrelated_drift_stops(bad):
    assert repair(CODE, EXPECTED, {**ACTUAL, **bad}) is None


def test_budget():
    policy = StopPolicy()
    for index in range(3):
        assert policy.stop([index], 4 - index) is None
    assert policy.stop([3], 1) == "repair budget exhausted"


def test_repeat_and_no_progress():
    policy = StopPolicy()
    assert policy.stop([1], 2) is None
    assert policy.stop([1], 2) == "repeated failure"
    assert policy.stop([2], 2) == "no progress"
