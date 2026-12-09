"""Food trend rates and the laying gate (phase 5 block 4)."""
import random
import types

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.colony import Colony

STEP_D = C.BROOD_STEP_S / C.LIFE_DAY_S


def stub(food_in=0.0, food_used=0.0):
    return types.SimpleNamespace(food_in=food_in, food_used=food_used, food_in_d=0.0,
                                 food_use_d=0.0)


def test_trend_converges_on_a_steady_rate():
    rate = 0.4
    col = stub()
    B._step_trend(col)   # marks the counters
    n = int(3 * C.FOOD_TREND_D / STEP_D)
    for _ in range(n):
        col.food_in += rate * STEP_D
        col.food_used += 0.5 * rate * STEP_D
        B._step_trend(col)
    assert col.food_in_d == pytest.approx(rate, rel=0.06)
    assert col.food_use_d == pytest.approx(0.5 * rate, rel=0.06)


def test_trend_starts_at_zero_and_rises():
    assert B.trend(0.0, 0.0, C.FOOD_TREND_D) == 0.0
    assert 0 < B.trend(0.0, 1.0, C.FOOD_TREND_D) < 1.0 / STEP_D


def test_gate_edge():
    n, use = 10, 0.3
    need = B.food_need_d(n, use)
    assert need == pytest.approx(use + n * C.MEAL_FOOD / C.STARVE_D + C.LAY_MARGIN_D)
    assert B.food_ok(n, C.LAY_FOOD_MIN, need, use)
    assert not B.food_ok(n, C.LAY_FOOD_MIN, need - 1e-6, use)
    assert not B.food_ok(n, C.LAY_FOOD_MIN - 1e-6, need, use)


def test_more_brood_closes_the_gate():
    in_d, use = 0.46, 0.375
    assert B.food_ok(5, 1.0, in_d, use)
    assert not B.food_ok(25, 1.0, in_d, use)


def test_save_round_trip_and_old_save():
    w = W.World(3)
    col = Colony(w, random.Random(3))
    col.food_in_d, col.food_use_d = 0.31, 0.22
    d = state.colony_to_dict(col)
    c2 = state.colony_from_dict(d, w)
    assert (c2.food_in_d, c2.food_use_d) == (0.31, 0.22)
    d.pop("food_in_d")
    d.pop("food_use_d")
    c3 = state.colony_from_dict(d, w)
    assert c3.food_in_d == 0.0 and c3.food_use_d == 0.0


def test_full_store_steady_intake_still_lays():
    """Review finding 1: a full store with intake equal to use must pass the gate."""
    use = 0.375
    col = stub()
    col.food_over = 0.0
    B._step_trend(col)
    for _ in range(int(3 * C.FOOD_TREND_D / STEP_D)):
        col.food_over += use * STEP_D     # store full: every find is turned away
        col.food_used += use * STEP_D
        B._step_trend(col)
    assert col.food_in_d == pytest.approx(use, rel=0.06)
    assert B.food_ok(3, C.FOOD_MAX, col.food_in_d, col.food_use_d)
    assert B.food_ok(3, 0.95 * C.FOOD_MAX, 0.0, use)
    assert not B.food_ok(3, 0.5 * C.FOOD_MAX, 0.0, use)
