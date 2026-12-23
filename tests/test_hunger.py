import random
import types

import pytest

from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import workers as WK

from test_death import born, chamber_ceiling
from test_opening import fast, opened_colony


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    return opened_colony(1)


def test_hunger_rises_at_rate(opened, monkeypatch):
    w, col = opened
    monkeypatch.setattr(C, "STARVE_D", 8.0)
    a = born(col, *chamber_ceiling(w, col))
    a.task, a.role = "rest", "idle"
    a.timer = 1e9
    col.food = 0.0
    WK.update(a, C.LIFE_DAY_BASE, col)
    assert a.hunger == pytest.approx(1 / C.STARVE_D)


def test_eating_takes_food(opened):
    w, col = opened
    a = born(col, 0, 0)
    a.hunger = 0.5
    col.food = 1.0
    WK.eat(a, col)
    assert col.food == pytest.approx(1.0 - 0.5 * C.MEAL_FOOD)
    assert a.hunger == pytest.approx(0.0)
    a.hunger = 0.8
    col.food = 0.2 * C.MEAL_FOOD
    WK.eat(a, col)
    assert col.food == 0.0
    assert a.hunger == pytest.approx(0.8 - 0.2)


def test_no_eating_without_food(opened):
    w, col = opened
    col.food = 0.0
    assert not WK.can_eat(col)
    a = born(col, *chamber_ceiling(w, col))
    a.hunger = 0.9
    a.task = ""
    WK.update(a, 0.5, col)
    assert a.task != "eat"


def test_sealed_eat_from_reserve(opened):
    w, col = opened
    col.nest.opened = False
    q = col.queen
    q.reserve = C.FEED_MIN_RESERVE + 0.4 * C.MEAL_FOOD
    a = born(col, 0, 0)
    a.hunger = 1.0
    assert WK.can_eat(col)
    WK.eat(a, col)
    assert q.reserve == pytest.approx(C.FEED_MIN_RESERVE)
    assert a.hunger == pytest.approx(0.6)
    assert not WK.can_eat(col)
    WK.eat(a, col)
    assert q.reserve == pytest.approx(C.FEED_MIN_RESERVE)


def test_starve_without_food(opened, monkeypatch):
    w, col = opened
    # 8 days of the 20 s pace (hunger counts base days).
    monkeypatch.setattr(C, "STARVE_D", 8.0 * C.LIFE_DAY_S / C.LIFE_DAY_BASE)
    monkeypatch.setattr(C, "LARVA_FOOD_BACK", 0.0)   # starved larvae would feed them
    n = sum(1 for a in col.workers if a.role != "test")
    assert n > 0
    monkeypatch.setattr(C, "FOOD_EVERY_S", 1e12)
    col.foods = []
    col.food_next = 1e12
    col.food = 0.0
    for a in col.workers:
        a.carrying = None        # no find on its way in
        a.crop = 0.0             # and no honeydew left in a crop
    for _ in range(int(8.5 * C.LIFE_DAY_S / 0.5)):
        col.update(0.5)
        assert col.food >= 0.0 and col.queen.reserve >= 0.0
    assert col.deaths_hunger >= n


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_food_keeps_workers_fed(monkeypatch, seed):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    # Real hunger against days long enough for the tasks (200 s days); food and
    # spoiling on the same pace, as the old supply was.
    monkeypatch.setattr(C, "LIFE_DAY_S", 200.0)
    monkeypatch.setattr(C, "STARVE_D", 8.0 * C.LIFE_DAY_S / C.LIFE_DAY_BASE)
    monkeypatch.setattr(C, "FOOD_EVERY_S", 200.0 * C.LIFE_DAY_S / C.LIFE_DAY_BASE)
    monkeypatch.setattr(C, "FOOD_LIFE_D", 3.0 * C.LIFE_DAY_S / C.LIFE_DAY_BASE)
    col.food = 0.5
    for _ in range(int(20 * C.LIFE_DAY_S / 0.5)):
        col.update(0.5)
        assert col.food >= 0.0 and col.queen.reserve >= 0.0
    assert col.deaths_hunger == 0


def test_hungry_ants_pick_forage(opened):
    w, col = opened
    col.food = C.FOOD_MAX
    col.brood = []
    a = born(col, 0, 0)
    a.age = 50 * C.LIFE_DAY_S          # old: forage first
    counts = {}
    for hunger in (0.0, 0.9):
        a.hunger = hunger
        col.rng = random.Random(7)
        n = 0
        for _ in range(2000):
            col.pick_role(a)
            n += a.role == "forage"
        counts[hunger] = n
    assert counts[0.9] > counts[0.0] + 500
    assert R.decide(col)["forage"] == C.FORAGE_BASE


@pytest.mark.parametrize("speed", [1, 50])
def test_hunger_ignores_brood_speed(monkeypatch, speed):
    """Hunger rises the same per sim second whatever --brood-speed does to LIFE_DAY_S."""
    monkeypatch.setattr(C, "LIFE_DAY_S", 864.0 / speed)
    a = types.SimpleNamespace(hunger=0.0)
    WK.hunger_step(a, 100.0)
    assert a.hunger == pytest.approx(100.0 / (C.STARVE_D * 864.0))
