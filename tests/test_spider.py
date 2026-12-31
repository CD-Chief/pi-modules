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
    return col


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
