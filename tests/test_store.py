"""Store counters: food in, used and over (phase 5 block 3)."""
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import state
from modules.antfarm import store as ST
from modules.antfarm import world as W
from modules.antfarm.colony import Colony

from test_death import born
from test_opening import fast, opened_colony


def used_per_day(n, days=8):
    """food_used per colony day by n idle born workers (no brood, queen reserve full,
    store held full), hunger staggered from EAT_AT down so meals are spread out."""
    w, col = opened_colony(1)
    col.workers = []
    x, y = col.nest.floor[0]
    for i in range(n):
        a = born(col, x, y - 1)
        a.hunger = C.EAT_AT * (1 - i / n)
    col.brood = []
    step = 1.0
    t, start = 0.0, col.food_used
    while t < days * C.LIFE_DAY_BASE:
        col.food = C.FOOD_MAX
        col.queen.reserve = 1.0
        col.update(step)
        t += step
    assert all(a.role != "nurse" for a in col.workers)
    return (col.food_used - start) / days


def test_used_grows_with_size(monkeypatch):
    fast(monkeypatch)
    monkeypatch.setattr(C, "ROLE_CHECK_S", (1e9, 1e9))
    one = used_per_day(3)
    two = used_per_day(6)
    assert one > 0
    assert 1.6 <= two / one <= 2.4, (one, two)


def test_balance_and_never_negative(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(2)
    # Nurses now feed from their crops, so the store only moves when there is a hungry
    # larva (a bare opened nest used to eat from the store through the queen's refill).
    col.food = 1.0
    col.brood.append({"stage": "larva", "age": 100.0, "fed": 0.0, "pile": 0,
                      "hunger": 0.0, "neglect": 0.0})
    f0 = col.food
    for a in col.workers:           # no crop load carried over from the cached colony
        a.crop = 0.0
        if a.carrying == "crop":
            a.carrying = None
    c0 = sum(a.crop for a in col.workers)
    in0, used0, over0 = col.food_in, col.food_used, col.food_over
    t = 0.0
    while t < 4 * C.LIFE_DAY_S:
        col.update(0.5)
        t += 0.5
        assert col.food >= 0.0
    d_in, d_used = col.food_in - in0, col.food_used - used0
    assert d_in > 0 or d_used > 0
    # food in a crop is neither in the store nor used
    d_crop = sum(a.crop for a in col.workers) - c0
    assert (d_in - d_used) == pytest.approx(col.food - f0 + d_crop, abs=0.01)
    assert col.food_over >= over0
    s = col.stats()
    assert {"food_in", "food_used", "food_over"} <= set(s)


def test_counters_saved(tmp_path):
    w = W.World(3)
    col = Colony(w, random.Random(3))
    col.food_in, col.food_used, col.food_over = 1.5, 1.25, 0.125
    d = state.colony_to_dict(col)
    d.pop("food_in")
    c2 = state.colony_from_dict(d, w)
    assert c2.food_in == 0.0 and c2.food_used == 1.25 and c2.food_over == 0.125


def total(col):
    return col.honey + sum(p["left"] for p in col.pieces)


def bit(kind, look=7):
    return {"kind": kind, "look": look, "left": C.FOOD_LOAD}


def test_food_is_always_the_sum(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    for k in range(4):
        assert ST.add(col, bit(ST.KINDS[k], k)) == C.FOOD_LOAD
    seen = set()
    for _ in range(4000):
        col.update(0.5)
        assert col.food == pytest.approx(total(col), abs=1e-9)
        assert 0 <= col.food <= ST.cap(col) + 1e-9
        assert all(0 < p["left"] <= C.FOOD_LOAD for p in col.pieces)
        seen.add(col.food)
    assert len(seen) > 5


def test_honey_goes_first_and_prey_first_for_larvae(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 0.03
    for k, kind in enumerate(("grub", "seed")):
        assert ST.add(col, bit(kind, k))
    assert ST.eat(col, 0.02) == pytest.approx(0.02)
    assert col.honey == pytest.approx(0.01) and len(col.pieces) == 2
    assert ST.eat(col, 0.02) == pytest.approx(0.02)          # the rest of it, then a bite
    assert col.honey == 0 and len(col.pieces) == 2 and col.pieces[-1]["left"] == pytest.approx(0.01)
    col.food = 1.0
    for k, kind in enumerate(("seed", "grub")):
        assert ST.add(col, bit(kind, k))
    honey = col.honey
    ST.eat(col, 0.01, "prey")
    assert col.honey == honey and total(col) == pytest.approx(1.0 + 0.03)
    assert ST.eat(col, 5.0, "prey") == pytest.approx(1.03)   # nobody starves beside food
    assert col.food == 0 and col.pieces == []


def test_a_full_store_takes_no_more(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 0.0
    assert ST.add_honey(col, 9.0) == C.HONEY_MAX and ST.add_honey(col, 1.0) == 0
    n = sum(1 for k in range(80) if ST.add(col, bit("caterpillar", k)))
    assert 0 < n < 80 and n == len(col.pieces) == len(ST.settle(col, 0))


@pytest.mark.parametrize("food", [0.0, 0.37, 1.7, 3.0])
def test_saves(monkeypatch, food):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 0.5
    ST.add(col, bit("worm"))
    ST.eat(col, 0.505)
    d = state.colony_to_dict(col)
    c2 = state.colony_from_dict(d, w)
    assert c2.pieces == col.pieces and c2.pieces[0] is not col.pieces[0]
    assert c2.honey == col.honey and c2.food == col.food == d["food"]
    for k in ("pieces", "honey"):
        del d[k]
    d["food"] = food                                         # a save from before pieces
    c3 = state.colony_from_dict(d, w)
    assert c3.food == pytest.approx(food)
    assert bool(c3.pieces) == (food > C.HONEY_MAX)
