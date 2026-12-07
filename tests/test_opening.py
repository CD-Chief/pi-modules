import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


def fast(monkeypatch):
    """Brood at 20 s days, with rests and role checks short enough to keep up."""
    monkeypatch.setattr(C, "LIFE_DAY_S", 20.0)
    monkeypatch.setattr(C, "SEALED_REST_S", (0.5, 2.0))
    monkeypatch.setattr(C, "LAY_S", (0.5, 1.0))
    monkeypatch.setattr(C, "TEND_S", (0.5, 1.5))
    monkeypatch.setattr(C, "IDLE_S", (1.0, 3.0))
    monkeypatch.setattr(C, "ROLE_CHECK_S", (5.0, 15.0))
    # Hunger in proportion to task times as at the real pace (864 s days): 8 * 864 / 20.
    monkeypatch.setattr(C, "STARVE_D", 350.0)
    # The queen's upkeep likewise: digging takes sim seconds, about 180 days at this pace.
    monkeypatch.setattr(C, "QUEEN_UPKEEP_D", UPKEEP_D * 20.0 / 864.0)


UPKEEP_D = C.QUEEN_UPKEEP_D


def opened_colony(seed, check=None, limit=9000.0):
    """A colony run from the flight until its nest is open (and the plug fully dug)."""
    w = W.World(seed)
    col = Colony(w, random.Random(seed ^ 0x5A17))
    t = 0.0
    while t < limit:
        col.update(0.5)
        t += 0.5
        if check:
            check(w, col)
        n = col.nest
        if n is not None and n.opened and not any(w.is_solid(*c) for c in n.plug):
            return w, col
    raise AssertionError("never opened")


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_nanitics_open_the_plug(monkeypatch, seed):
    fast(monkeypatch)
    seen = {"opened_at": None}

    def check(w, col):
        q, n = col.queen, col.nest
        if q.phase in ("sealed", "colony"):
            assert q.task != "dig"
            old = max((a.age for a in col.workers), default=0.0) / C.LIFE_DAY_S
            if old < C.OPEN_AGE_D:
                assert all(w.is_solid(*c) for c in n.plug)
            for g in col.grains:
                assert not n.keep[0] <= g[0] <= n.keep[1]
        if n is not None and n.opened and seen["opened_at"] is None:
            seen["opened_at"] = q.phase
            assert q.phase == "colony"
        if n is not None and not n.opened:
            assert q.phase != "colony"

    w, col = opened_colony(seed, check)
    n = col.nest
    assert seen["opened_at"] == "colony"
    assert col.queen.phase == "colony"
    assert all(a.small for a in col.workers)
    for _ in range(200):
        col.update(0.5)
    for c in n.shaft:
        assert w.is_open(*c)
    for x in range(n.keep[0], n.keep[1] + 1):
        for y in range(n.ground[x] - 4, n.ground[x]):
            assert w.material(x, y) != W.SPOIL
