"""A prey carrier feeds the larvae at the pile (phase 9 block 3, step 1)."""
import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import state as ST
from modules.antfarm import workers as WK

from test_death import born
from test_opening import fast, opened_colony
from test_share import floor_cells


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    col.brood[:] = []
    col.food = C.FOOD_MAX * 0.5      # a safe store: prey may go to the larvae
    return w, col


def larva(**kw):
    b = {"stage": "larva", "age": 100.0, "fed": 0.0, "pile": 0, "hunger": 0.0, "neglect": 0.0}
    b.update(kw)
    return b


def carrier(col, w):
    (x, y), = floor_cells(w, col, 1)
    a = born(col, x, y)
    a.role, a.task, a.timer, a.hunger = "forage", "home", 1e9, 0.0
    a.carrying = "prey"
    return a


def run(a, col, n, dt=0.25):
    for _ in range(n):
        WK.update(a, dt, col)
        B.feed_open(col, dt)


def test_prey_goes_to_the_pile_when_a_larva_wants_food(opened):
    w, col = opened
    col.brood.append(larva())
    a = carrier(col, w)
    WK.update(a, 0.25, col)
    assert a.task == "prey" and a.prey_left == C.FOOD_LOAD and a.carrying == "prey"
    fed0 = col.brood[0]["fed"]
    for _ in range(200):
        run(a, col, 1)
        if a.share_food:
            break
    assert a.share_food
    run(a, col, 8)
    assert col.brood[0]["fed"] > fed0
    assert a.prey_left < C.FOOD_LOAD
    assert col.prey_fed == 1 and col.prey_food > 0


def test_no_hungry_larva_unloads_into_the_store(opened):
    w, col = opened
    a = carrier(col, w)
    col.food = 0.5
    WK.update(a, 0.25, col)
    assert a.task != "prey"
    assert col.food == pytest.approx(0.5 + C.FOOD_LOAD)
    assert a.carrying is None


def test_eaten_bit_leaves_a_husk(opened):
    w, col = opened
    col.brood.append(larva())
    a = carrier(col, w)
    WK.update(a, 0.25, col)
    husks = sum(1 for it in col.items if it["kind"] == "husk")
    finds = col.finds
    for _ in range(4000):
        run(a, col, 1)
        if a.carrying is None:
            break
    assert a.carrying is None and a.prey_left == 0
    assert col.finds == finds + 1
    assert sum(1 for it in col.items if it["kind"] == "husk") == husks + 1


def test_timeout_carries_the_rest_to_the_store(opened):
    w, col = opened
    col.brood.append(larva())
    a = carrier(col, w)
    start = col.food = C.FOOD_MAX * 0.5
    WK.update(a, 0.25, col)
    for _ in range(200):
        run(a, col, 1)
        if a.share_food:
            break
    a.prey_left = 0.01
    a.timer = 0.0
    WK.update(a, 0.25, col)
    assert a.task == "home" and a.carrying == "prey" and not a.share_food
    for _ in range(400):
        WK.update(a, 0.25, col)
        if a.carrying is None:
            break
    assert a.carrying is None and a.prey_left == 0
    assert col.food == pytest.approx(start + 0.01)


def test_books_balance(opened):
    w, col = opened
    col.brood.append(larva())
    a = carrier(col, w)
    col.food = 0.5
    in0, used0, food0 = col.food_in, col.food_used, col.food
    for _ in range(4000):
        run(a, col, 1)
        if a.carrying is None:
            break
    assert (col.food_in - in0) - (col.food_used - used0) == pytest.approx(col.food - food0)


def test_save_round_trip_keeps_prey_left(opened):
    w, col = opened
    a = carrier(col, w)
    a.prey_left = 0.0123
    col.prey_fed, col.prey_food = 3, 0.04
    d = ST.colony_to_dict(col)
    assert d["prey_fed"] == 3 and d["prey_food"] == 0.04
    b = ST.ant_from_dict(ST.ant_to_dict(a))
    assert b.prey_left == 0.0123


def test_carrier_feeds_from_its_own_place(opened):
    w, col = opened
    col.brood.append(larva())
    a = carrier(col, w)
    for _ in range(300):
        run(a, col, 1)
        if a.share_food:
            break
    assert a.share_food and a.stand == (a.x, a.y)
