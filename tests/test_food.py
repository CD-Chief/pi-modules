import json
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.ants import walkable
from modules.antfarm.colony import Colony

from test_opening import fast, opened_colony


def nested_colony(seed):
    """A colony run until its nest exists (founding), food items cleared."""
    w = W.World(seed)
    col = Colony(w, random.Random(seed ^ 0x5A17))
    while col.nest is None:
        col.update(0.5)
    col.foods = []
    return w, col


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_spawn_place_rules(monkeypatch, seed):
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 10 ** 6)
    w, col = nested_colony(seed)
    cx = FD.entrance(col.nest)
    n = 0
    for _ in range(200):
        if len(col.foods) >= 12:
            col.foods = []
        it = FD.spawn(col)
        if it is None:
            continue
        n += 1
        x, y = it["x"], it["y"]
        assert abs(x - cx) <= C.FOOD_RANGE and 3 <= x <= C.GRID_W - 4
        assert not col.nest.keep[0] <= x <= col.nest.keep[1]
        assert all(abs(o["x"] - x) >= C.FOOD_GAP for o in col.foods if o is not it)
        assert w.is_open(x, y) and not w.is_open(x, y + 1)
        assert all(w.is_open(x, yy) for yy in range(0, y))
        assert walkable(w, x, y)
        assert it["left"] == C.FOOD_KINDS[it["kind"]][0] and it["t"] == 0.0
    assert n > 50


def test_cap_and_expiry(monkeypatch):
    monkeypatch.setattr(C, "FOOD_EVERY_S", 5.0)
    w, col = nested_colony(1)
    col.food_next = 0.0
    life = C.FOOD_LIFE_D * C.LIFE_DAY_BASE
    t = 0.0
    while t < life * 2:
        FD.step(col, 1.0)
        t += 1.0
        assert len(col.foods) <= C.FOOD_ITEMS_MAX
        assert all(it["t"] <= life for it in col.foods)
    assert col.food_expired > 0
    assert col.food_spawned == col.food_expired + len(col.foods)


def test_spawns_before_opening(monkeypatch):
    monkeypatch.setattr(C, "FOOD_EVERY_S", 5.0)
    w, col = nested_colony(2)
    col.food_next = 0.0
    for _ in range(200):
        FD.step(col, 1.0)
    assert not col.nest.opened and col.foods


def test_same_seed_same_items():
    out = []
    for _ in range(2):
        w = W.World(3)
        col = Colony(w, random.Random(3 ^ 0x5A17))
        for _ in range(8000):
            col.update(0.5)
        out.append((col.food_spawned, [dict(f) for f in col.foods]))
    assert out[0] == out[1] and out[0][0] > 0


def test_take_until_gone():
    w, col = nested_colony(1)
    col.foods = [{"kind": "insect", "x": 10, "y": 5, "left": 2, "t": 0.0}]
    assert FD.touching(col, 11, 6) is col.foods[0]
    assert FD.touching(col, 12, 5) is None
    it = col.foods[0]
    assert FD.take(col, it) == "prey" and it["left"] == 1 and col.foods
    assert FD.take(col, it) == "prey" and not col.foods


def test_old_save_loads(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    snap = json.loads(json.dumps(state.snapshot(w, col, 1.0)))
    c = snap["colony"]
    for k in ("foods", "food_next", "food_spawned", "food_expired"):
        del c[k]
    c["supply"] = 7.5
    w2, c2, _ = state.restore(snap)
    assert c2.foods == [] and c2.food_next == C.FOOD_EVERY_S
    assert c2.food_spawned == 0 and c2.food_expired == 0
    assert not hasattr(c2, "supply")
    for _ in range(100):
        c2.update(0.5)
