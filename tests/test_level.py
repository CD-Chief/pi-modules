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
    workers = [types.SimpleNamespace(role="nurse", task="feed", crop=1.0)
               for _ in range(nurses)]
    return types.SimpleNamespace(brood=[], brood_acc=0.0, queen=q, workers=workers,
                                 food=food, rng=random.Random(1), nest=None,
                                 food_used=0.0, nurse_food=0.0)


def test_store_does_not_refill_the_queen():
    for food in (0.0, C.FOOD_SPARE, 1.0):
        col = open_colony(food)
        B.feed_open(col, C.LIFE_DAY_S)
        assert col.queen.reserve == 0.5 and col.food == pytest.approx(food)


def test_larvae_fed_from_the_crop():
    col = open_colony(0.0)
    col.brood = [{"stage": "larva", "age": 1.0, "fed": 0.0, "pile": 0, "hunger": 0.0}]
    B.feed_open(col, C.LIFE_DAY_S)
    assert col.brood[0]["fed"] > 0 and col.workers[0].crop < 1.0 and col.food == 0.0


def test_no_food_queen_stops_laying(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    q = col.queen
    q.life_d = 1e6
    q.reserve = 0.6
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


def test_sealed_laying_takes_no_food_rates():
    import inspect
    assert list(inspect.signature(B.want_lay).parameters) == ["queen", "brood"]


def test_full_store_below_need_does_not_lay():
    use = 0.4
    need = B.food_need_d(3, use)
    assert not B.food_ok(3, C.FOOD_MAX, need / C.FULL_HEADROOM * 0.95, use)
    assert not B.food_ok(3, C.FOOD_MAX, 0.0, use)


def test_full_store_above_need_lays():
    use = 0.4
    need = B.food_need_d(3, use)
    assert B.food_ok(3, C.FOOD_MAX, need / C.FULL_HEADROOM * 1.05, use)
    assert B.food_ok(3, C.FOOD_SURPLUS * C.FOOD_MAX, need, use)


def test_full_store_headroom_only_when_near_full():
    use = 0.4
    need = B.food_need_d(3, use)
    inn = need / C.FULL_HEADROOM * 1.05      # enough only with the headroom
    assert B.food_ok(3, C.FOOD_MAX, inn, use)
    assert not B.food_ok(3, 0.5 * C.FOOD_MAX, inn, use)


def test_full_store_stall_case_lays_through_headroom():
    """Intake measured equal to use (idle foragers) still lays a small brood."""
    use = 0.375
    assert B.food_ok(3, C.FOOD_MAX, use, use)
    assert not B.food_ok(60, C.FOOD_MAX, use, use)


def test_brood_cap_edge(monkeypatch):
    monkeypatch.setattr(C, "RAMP_MIN", 0.5)
    workers = 10
    cap = int((C.BROOD_PER_WORKER * workers + C.BROOD_BASE) * B.ramp(workers))
    nurses = 1000                                  # the nurse rule must not bind
    assert B.brood_ok([{}] * cap, nurses, workers)
    assert not B.brood_ok([{}] * (cap + 1), nurses, workers)
    base = int(C.BROOD_BASE * C.RAMP_MIN)
    assert B.brood_ok([{}] * base, nurses, 0)
    assert not B.brood_ok([{}] * (base + 1), nurses, 0)


def test_ramp_off_by_default():
    assert C.RAMP_MIN == 1.0
    for w in (0, 6, 40):
        assert B.ramp(w) == 1.0
    cap = int((C.BROOD_PER_WORKER * 10 + C.BROOD_BASE) * B.ramp(10))
    assert cap == int(C.BROOD_PER_WORKER * 10 + C.BROOD_BASE)


def test_ramp(monkeypatch):
    monkeypatch.setattr(C, "RAMP_MIN", 0.5)
    assert B.ramp(0) == C.RAMP_MIN
    assert B.ramp(C.RAMP_N) == 1.0
    assert B.ramp(10 * C.RAMP_N) == 1.0
    assert C.RAMP_MIN < B.ramp(6) < 1.0
    old = C.BROOD_PER_WORKER * 6 + C.BROOD_BASE
    assert old * B.ramp(6) < old
