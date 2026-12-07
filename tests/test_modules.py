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
    assert {"eggs", "larvae", "pupae", "nanitics", "reserve", "laid", "eaten"} <= set(s)
    assert parse_args([]).brood_speed == 1.0
    assert parse_args(["--brood-speed", "50"]).brood_speed == 50.0


def test_brood_speed_setting():
    from modules.antfarm import config as C
    try:
        load_module("antfarm", {"seed": 4, "brood_speed": 50})
        assert C.LIFE_DAY_S == C.LIFE_DAY_BASE / 50
    finally:
        C.LIFE_DAY_S = C.LIFE_DAY_BASE
