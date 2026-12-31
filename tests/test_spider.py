"""The hunting spider in the simulation (phase 16 block 1)."""
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import spider as SP
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest


def make(workers=40, seed=42):
    w = W.World(seed)
    col = Colony(w, random.Random(seed), test_workers=workers)
    for a in col.workers:
        a.role = "idle"
    x = C.GRID_W // 2
    col.nest = plan_nest(w, (x, int(w.surface[x]) - 1), random.Random(seed))
    col.nest.opened = True
    col.queen.phase = "sealed"
    col.spider_wait = 0.0
    for a in col.workers:            # below ground: nothing to hunt
        a.y = int(w.surface[a.x]) + 5
    return col


def place(col, a, x):
    """Put worker a on the ground at column x."""
    a.x, a.y = x, int(col.world.surface[x]) - 1
    a.role = "idle"


def stalking(col, x=300, at=320):
    """A spider at x looking right, with one ant at column at."""
    SP.step(col, 1.0)
    s = col.spider
    s.fx, s.dir, s.way, s.state, s.timer, s.look = float(x), 1, 1, "stop", 100.0, 0.0
    for c in range(x - 20, x + 40):
        col.world.surface[c] = col.world.surface[x]
    SP._place(col, s)
    a = col.workers[0]
    place(col, a, at)
    return s, a


class Roll:
    """A spider_rng whose random() is fixed."""

    def __init__(self, value):
        self.value = value
        self.rng = random.Random(1)

    def random(self):
        return self.value

    def __getattr__(self, name):
        return getattr(self.rng, name)


def until(col, s, state, dt=0.1, n=400):
    for _ in range(n):
        if s.state == state:
            return
        SP.step(col, dt)
    raise AssertionError(f"not {state}: {s.state}")


def cross(col, dt=0.5):
    SP.step(col, dt)
    s = col.spider
    for _ in range(100000):
        if col.spider is None:
            return s
        SP.step(col, dt)
    raise AssertionError("never left")


def test_spawns_when_allowed():
    col = make()
    SP.step(col, 1.0)
    s = col.spider
    assert s is not None and col.spiders == 1
    assert s.fx in (-C.SPIDER_EDGE, C.GRID_W + C.SPIDER_EDGE)
    assert 0 <= s.x < C.GRID_W


def few(col):
    col.workers[0].role = "test"


@pytest.mark.parametrize("block", (
    few,
    lambda col: setattr(col, "winter", True),
    lambda col: setattr(col, "shelter", True),
    lambda col: setattr(col, "rain_plug", True),
    lambda col: setattr(col.nest, "opened", False),
    lambda col: setattr(col, "nest", None),
    lambda col: setattr(col, "ended", lambda: True),
))
def test_each_condition_blocks(block):
    col = make()
    block(col)
    col.spider_wait = 5.0
    for _ in range(20):
        SP.step(col, 1.0)
    assert col.spider is None and col.spider_wait == 5.0


def test_off(monkeypatch):
    monkeypatch.setattr(C, "SPIDER_ON", False)
    col = make()
    SP.step(col, 1.0)
    assert col.spider is None


def test_crossing_ends_and_waits():
    col = make()
    before = col.rng.getstate()
    n = len(col.workers)
    s = cross(col)
    assert s.fx < -C.SPIDER_EDGE or s.fx > C.GRID_W + C.SPIDER_EDGE
    assert C.SPIDER_GAP_S[0] <= col.spider_wait <= C.SPIDER_GAP_S[1]
    assert col.rng.getstate() == before and len(col.workers) == n


def test_finishes_in_bad_weather():
    col = make()
    SP.step(col, 1.0)
    col.winter = True
    cross(col)
    assert col.spider is None


def test_searcher_turns_once():
    col = make()
    SP.step(col, 1.0)
    s = col.spider
    s.fx, s.dir, s.state, s.timer = 300.0, 1, "stop", 100.0
    a = col.workers[0]
    a.x, a.y = 305, int(col.world.surface[305]) - 1
    a.task, a.heading = "search", 0
    s.look = 1000.0
    col.world.surface[300] = col.world.surface[305]
    SP.step(col, 0.1)
    SP.step(col, 0.1)
    assert a.heading == 4 and col.avoids == 0


def test_event_once_per_visit():
    col = make()
    SP.step(col, 1.0)
    s = col.spider
    seen = []
    emit = col.events.emit
    col.events.emit = lambda k, x, y, ant=None: (seen.append((k, ant)), emit(k, x, y, ant))
    cross(col)
    assert [e for e in seen if e[0] == "spider"] == [("spider", s)]


def test_demo_starts_at_once_and_repeats():
    col = make(workers=0)
    SP.demo(col)
    col.shelter = True
    home = WK.entrance_x(col.nest)
    SP.step(col, 0.1)
    assert col.spider.fx == home - SP.DEMO_BEHIND and col.spider.dir == 1
    s = cross(col)
    assert s.fx > home + SP.DEMO_AHEAD and col.spider_wait == SP.DEMO_GAP_S


def test_restored_colony_has_none():
    col = make()
    SP.step(col, 1.0)
    w2, c2, _ = state.restore(state.snapshot(col.world, col, 0.0, 0.0, None))
    assert c2.spider is None and c2.spiders == 0 and not c2.spider_demo


def test_stalk_leap_eat_run():
    col = make()
    col.spider_rng = Roll(0.0)
    s, a = stalking(col)
    SP.step(col, 0.1)
    assert s.state == "stalk" and s.prey is a and s.dir == 1
    x0 = s.fx
    SP.step(col, 0.1)
    assert s.fx == pytest.approx(x0 + C.SPIDER_STALK_SPEED * 0.1)
    until(col, s, "leap")
    assert s.leaps == 1 and col.raids == 1 and s.to == a.x - SP.LAND_SHORT
    until(col, s, "eat")
    assert s.fx == s.to and a not in col.workers and col.deaths_spider == 1
    assert s.meal == {"small": a.small} and s.kills == 1 and not col.items
    until(col, s, "run")
    assert s.meal is None and s.dir == s.way
    assert [i["kind"] for i in col.items] == ["body"]


def test_miss():
    col = make()
    col.spider_rng = Roll(0.99)
    s, a = stalking(col)
    until(col, s, "leap")
    until(col, s, "stop")
    assert a in col.workers and col.deaths_spider == 0 and a in s.tried_prey
    assert s.look > 0


@pytest.mark.parametrize("how", ("dead", "below", "climbing"))
def test_prey_lost_in_the_stalk(how):
    col = make()
    s, a = stalking(col)
    SP.step(col, 0.1)
    assert s.state == "stalk"
    if how == "dead":
        col.workers.remove(a)
    elif how == "below":
        a.y += 6
    else:
        a.climb = 4.0
    SP.step(col, 0.1)
    assert s.state == "stop" and s.prey is None


def test_stalk_gives_up():
    col = make()
    s, a = stalking(col)
    SP.step(col, 0.1)
    s.timer = 0.05
    SP.step(col, 0.1)
    assert s.state == "stop"


@pytest.mark.parametrize("cap", ("leaps", "kills"))
def test_caps(cap):
    col = make()
    s, _ = stalking(col)
    setattr(s, cap, getattr(C, f"SPIDER_{cap.upper()}_MAX"))
    SP.step(col, 0.1)
    assert s.state != "stalk"


@pytest.mark.parametrize("what", ("role", "emerge", "climb", "below", "rows", "tried"))
def test_who_may_not_be_taken(what):
    col = make()
    s, a = stalking(col)
    if what == "role":
        a.role = "test"
    elif what == "emerge":
        a.emerge = 1.0
    elif what == "climb":
        a.climb = 2.0
    elif what == "below":
        a.y += 3
    elif what == "rows":
        a.y -= 9
    else:
        s.tried_prey.add(a)
    SP.step(col, 0.1)
    assert s.state != "stalk"


def test_large_dt_lands_at_the_spot():
    col = make()
    col.spider_rng = Roll(0.99)
    s, _ = stalking(col)
    until(col, s, "leap")
    to = s.to
    SP.step(col, 50.0)
    assert s.fx == to and s.state == "stop"


def test_honeydew_carrier_keeps_the_books():
    col = make()
    col.spider_rng = Roll(0.0)
    s, a = stalking(col)
    a.carrying, a.crop = "crop", 0.01
    before = col.food_in, col.food_used
    until(col, s, "eat")
    assert (col.food_in, col.food_used) == before


def test_deaths_spider_round_trip():
    col = make()
    col.deaths_spider = 3
    d = state.snapshot(col.world, col, 0.0, 0.0, None)
    assert state.restore(d)[1].deaths_spider == 3
    del d["colony"]["deaths_spider"]
    assert state.restore(d)[1].deaths_spider == 0
    assert col.summary()["deaths_spider"] == 3 == col.stats()["deaths_spider"]
