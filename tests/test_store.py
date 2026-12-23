"""Store counters: food in, used and over (phase 5 block 3)."""
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import state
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
