import pytest

from modules import load_module


def test_unknown_module_lists_available():
    with pytest.raises(ValueError, match="nope"):
        load_module("nope", {})


def test_antfarm_colony_stats():
    from main import parse_args
    mod = load_module("antfarm", {"seed": 4, "test_workers": 3})
    mod.start()
    for _ in range(100):
        mod.update(0.1)
    s = mod.stats()
    assert s["ants"] == 4
    assert {"walking", "queen", "items", "dug", "spoil", "nav_builds", "nav_ms"} <= set(s)
    assert parse_args(["--test-workers", "7"]).test_workers == 7
