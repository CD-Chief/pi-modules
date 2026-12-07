import random

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


def sealed_colony(seed):
    w = W.World(seed)
    col = Colony(w, random.Random(seed ^ 0x5A17))
    q = col.queen
    for _ in range(20000):
        col.update(0.5)
        if q.phase == "sealed":
            return w, col
    raise AssertionError("never sealed")


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_first_brood(monkeypatch, seed):
    monkeypatch.setattr(C, "LIFE_DAY_S", 20.0)
    # Her rests and visits shrink with the pace, or she could not keep up with 20 s days.
    monkeypatch.setattr(C, "SEALED_REST_S", (0.5, 2.0))
    monkeypatch.setattr(C, "LAY_S", (0.5, 1.0))
    monkeypatch.setattr(C, "TEND_S", (0.5, 1.5))
    monkeypatch.setattr(C, "OPEN_AGE_D", 1e9)    # block 2 opens the nest; not here
    # The queen's upkeep in proportion, as in test_opening.fast (digging takes sim seconds).
    monkeypatch.setattr(C, "QUEEN_UPKEEP_D", C.QUEEN_UPKEEP_D * 20.0 / 864.0)
    w, col = sealed_colony(seed)
    q, n = col.queen, col.nest
    ax, ay = col.pile_anchor()
    # Below the plug in its own column (the plug follows the ground, so its rows vary).
    plug_bottom = {}
    for x, y in n.plug:
        plug_bottom[x] = max(y, plug_bottom.get(x, y))
    order = []
    stage_of = {"egg": "egg", "larva": "larva", "pupa": "pupa"}
    end = 62 * C.LIFE_DAY_S
    while q.sealed_t < end:
        assert q.phase != "dead"
        before = len(col.brood)
        laid = q.laid
        col.update(0.5)
        if q.laid != laid:
            assert len(col.brood) == before + 1
            assert q.y == ay and C.PILE_STAND[0] <= abs(q.x - ax) <= C.PILE_STAND[1]
        for b in col.brood:
            if stage_of[b["stage"]] not in order:
                order.append(stage_of[b["stage"]])
        if col.born and "nanitic" not in order:
            order.append("nanitic")
            assert q.laid == C.FIRST_CLUTCH + C.SECOND_BATCH
        for a in col.workers:
            assert a.y > plug_bottom.get(a.x, n.plug_below - 1)
            assert a.y >= n.ground[a.x]
            assert not w.is_solid(a.x, a.y)
    assert order == ["egg", "larva", "pupa", "nanitic"]
    assert q.eaten == C.EAT_EGGS
    assert col.born == C.FIRST_CLUTCH - C.EAT_EGGS
    assert q.laid == C.FIRST_CLUTCH + C.SECOND_BATCH
    assert B.counts(col.brood)["eggs"] + B.counts(col.brood)["larvae"] == C.SECOND_BATCH
    assert all(a.small for a in col.workers)
    for c in n.plug:
        assert w.is_solid(*c)
    s = col.stats()
    assert s["nanitics"] == 6 and s["laid"] == 12 and s["eaten"] == 2
    assert 0 < s["reserve"] < 1
