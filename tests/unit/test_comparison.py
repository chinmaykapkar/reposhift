import runpy


def test_comparison_controls():
    results = runpy.run_path("tools/compare_checks.py")["experiment"]()
    assert results.pop("control: same data") == (False,) * 4
    assert results["lost discount"] == (False, True, True, True)
    assert results["currency changed"] == (False, False, True, True)
    assert [sum(column) for column in zip(*results.values(), strict=True)] == [
        1,
        4,
        6,
        6,
    ]
