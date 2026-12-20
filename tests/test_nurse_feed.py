"""Nurses feed larvae and the queen from their crops (phase 9 block 2)."""
import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import roles as RL
from modules.antfarm import workers as WK

from test_death import born
from test_opening import fast, opened_colony
from test_share import books, floor_cells


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    col.brood[:] = []
    return w, col


def larva(**kw):
    b = {"stage": "larva", "age": 100.0, "fed": 0.0, "pile": 0, "hunger": 0.0, "neglect": 0.0}
    b.update(kw)
    return b


def nurse(col, x, y, crop=0.0, task=""):
    a = born(col, x, y)
    a.role, a.crop, a.task, a.timer, a.hunger = "nurse", crop, task, 1e9, 0.0
    return a


def at_pile(w, col):
    f = col.pile_field(0)
    return next((x, y) for x, y in sorted(col.nest.floor)
                if w.walk[y * C.GRID_W + x] and f.dist[y * C.GRID_W + x] == 0)


def test_nurse_with_empty_crop_fills_at_the_store(opened):
    w, col = opened
    col.brood.append(larva())
    col.food = 1.0
    (x, y), = floor_cells(w, col, 1)
    a = nurse(col, x, y)
    WK._start_nurse(a, col)
    assert a.task == "fill"
    for _ in range(600):
        WK.update(a, 0.25, col)
        if a.task != "fill":
            break
    assert a.crop == pytest.approx(C.NURSE_CROP)
    assert col.food == pytest.approx(1.0 - C.NURSE_CROP)
    assert a.task == "pile"


def test_empty_store_nurse_tends_and_larvae_get_nothing(opened):
    w, col = opened
    col.brood.append(larva())
    col.food = 0.0
    (x, y), = floor_cells(w, col, 1)
    a = nurse(col, x, y)
    WK._start_nurse(a, col)
    assert a.task == "pile"
    for _ in range(40):
        col.update(0.5)
    assert all(b["fed"] == 0 for b in col.brood if b["stage"] == "larva")


def test_nurse_with_crop_feeds_a_larva_at_the_pile(opened):
    w, col = opened
    col.brood.append(larva())
    px, py = at_pile(w, col)
    n0 = col.nurse_feeds
    a = nurse(col, px, py, crop=C.NURSE_CROP, task="pile")
    WK.update(a, 0.25, col)
    assert a.task == "feed"
    WK.update(a, 0.25, col)
    assert a.share_t > 0 and a.share_food
    fed0, crop0 = col.brood[0]["fed"], a.crop
    B.feed_open(col, 1.0)
    assert col.brood[0]["fed"] > fed0 and a.crop < crop0
    assert col.nurse_feeds == n0 + 1


def test_queen_gets_a_meal_from_a_nurse(opened):
    w, col = opened
    q = col.queen
    q.reserve = 0.5
    q.task = "rest"
    q.timer = 0.0
    n0 = col.queen_feeds
    a = nurse(col, q.x - 2, q.y, crop=C.NURSE_CROP, task="queen")
    a.timer = C.FEED_MAX_S
    WK.update(a, 0.25, col)
    assert q.reserve == pytest.approx(0.5 + C.QUEEN_MEAL)
    assert a.crop == pytest.approx(C.NURSE_CROP - C.QUEEN_MEAL)
    assert a.share_t > 0 and q.timer >= C.SHARE_S and col.queen_feeds == n0 + 1


def test_hungry_queen_alone_draws_nurses(opened):
    w, col = opened
    col.brood[:] = []
    col.queen.reserve = 1.0
    assert RL.decide(col)["nurse"] == 0.0
    col.queen.reserve = 0.5
    assert RL.decide(col)["nurse"] > 0.0


def test_books_balance_with_nurse_feeding(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.food = 1.0
    start = books(col) - col.food_in + col.food_used
    (x, y) = sorted(col.nest.floor)[0]
    for _ in range(6):
        a = born(col, x, y)
        a.role = "nurse"
    col.brood.extend(larva(age=float(i)) for i in range(4))
    for _ in range(4000):
        col.update(0.5)
        assert books(col) == pytest.approx(start + col.food_in - col.food_used, abs=1e-9)
    assert col.nurse_food > 0


def test_feed_limit_counts_the_holds(opened):
    """A nurse feeding a hungry larva leaves task feed within FEED_MAX_S plus one hold."""
    w, col = opened
    col.brood.append(larva(hunger=1.0))
    x, y = at_pile(w, col)
    a = nurse(col, x, y, crop=1.0, task="feed")
    a.timer = C.FEED_MAX_S
    t = 0.0
    while a.task == "feed" and t < 10 * C.FEED_MAX_S:
        col.brood[0]["hunger"] = 1.0       # stays hungry
        a.crop = 1.0
        WK.update(a, 0.5, col)
        t += 0.5
    assert a.task != "feed"
    assert t <= C.FEED_MAX_S + C.SHARE_S + 1.0


def test_feed_cover_is_one_without_hungry_larvae(opened):
    w, col = opened
    col.brood.append(larva(stage="pupa"))
    col.cover_need_d = col.cover_given_d = 0.0     # the fixture's own steps left a smoothed value
    for _ in range(20):
        B.step(col, C.BROOD_STEP_S)
    assert col.feed_cover == 1.0
    assert col.stats()["feed_cover"] == 1.0


def test_feed_cover_falls_without_a_nurse(opened):
    w, col = opened
    col.brood.extend(larva() for _ in range(3))
    col.cover_need_d = col.cover_given_d = 0.0
    for _ in range(20):
        B.step(col, C.BROOD_STEP_S)
    assert col.feed_cover < 1.0
