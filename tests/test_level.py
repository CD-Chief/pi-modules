"""Levelling off without hard caps (phase 3 block 7)."""
import random
import types

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C

from test_opening import fast, opened_colony


def open_colony(food, reserve=0.5, nurses=1):
    q = types.SimpleNamespace(phase="colony", reserve=reserve, laid=0, eaten=0,
                              next_lay=0.0, sealed_t=0.0, x=0, y=0)
    workers = [types.SimpleNamespace(role="nurse") for _ in range(nurses)]
    return types.SimpleNamespace(brood=[], brood_acc=0.0, queen=q, workers=workers,
                                 food=food, rng=random.Random(1), nest=None)


def test_no_refill_at_or_below_spare():
    for food in (0.0, C.FOOD_SPARE / 2, C.FOOD_SPARE):
        col = open_colony(food)
        B.feed_open(col, 100.0, 1)
        assert col.queen.reserve == 0.5 and col.food == pytest.approx(food)


def test_refill_above_spare_keeps_the_spare():
    col = open_colony(C.FOOD_SPARE + 0.001)
    B.feed_open(col, C.LIFE_DAY_S, 1)
    assert col.queen.reserve == pytest.approx(0.501)
    assert col.food == pytest.approx(C.FOOD_SPARE)
    col = open_colony(1.0)
    B.feed_open(col, C.LIFE_DAY_S, 1)
    assert col.queen.reserve == pytest.approx(0.5 + C.QUEEN_FEED_D)


def test_no_food_queen_stops_laying(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    q = col.queen
    q.life_d = 1e6
    q.reserve = 0.6
    for _ in range(int(80 * C.LIFE_DAY_S / 0.5)):
        col.food = 0.0
        col.update(0.5)
        if q.reserve <= C.LAY_MIN_RESERVE:
            break
    assert q.reserve <= C.LAY_MIN_RESERVE
    laid = q.laid
    for _ in range(int(10 * C.LIFE_DAY_S / 0.5)):
        col.food = 0.0
        col.update(0.5)
    assert q.laid == laid


def test_hatch_makes_a_worker_for_every_pupa(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    x, y = col.queen.x, col.queen.y
    while sum(1 for a in col.workers if a.role != "test") < 85:
        col.hatch([{"stage": "pupa", "pile": 0, "small": False}])
    n = len(col.workers)
    col.hatch([{"stage": "pupa", "pile": 0, "small": False} for _ in range(5)])
    assert len(col.workers) == n + 5
    assert x == col.queen.x and y == col.queen.y
