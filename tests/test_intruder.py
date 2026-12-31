"""The digging beetle (phase 16 block 4)."""
import json
import random

import pytest

from modules.antfarm import bigprey as BP
from modules.antfarm import burrow as BR
from modules.antfarm import config as C
from modules.antfarm import intruder as IN
from modules.antfarm import spider as SP
from modules.antfarm import state

from test_burrow import ANGLE, G, scene


def ready(workers=60):
    """A colony with a beetle due now and a line that fits, the workers far from it."""
    col, x0 = scene(workers)
    col.spider_wait = col.big_wait = 1e9
    col.beetle_wait = 0.0
    col.wx["rain"] = 0.0
    for a in col.workers:
        a.x, a.y = col.nest.x0, G + 20
    return col, x0


def come(col, x0):
    s = IN.spawn(col, x0, ANGLE, 1)
    assert s.state == "walk"
    return s


def until(col, s, state_, dt=0.5, n=2000):
    for _ in range(n):
        if s.state == state_ or col.intruder is None:
            break
        IN.step(col, dt)
    assert s.state == state_


def gone(col, dt=0.5, n=4000):
    for _ in range(n):
        if col.intruder is None:
            return
        IN.step(col, dt)
    assert col.intruder is None


@pytest.mark.parametrize("why", ["off", "nest", "shut", "few", "indoors", "plug", "spider",
                                 "quarry", "burrow", "wait"])
def test_each_condition_alone_stops_it(monkeypatch, why):
    col, x0 = ready()
    monkeypatch.setattr(BR, "find", lambda c, r: (x0, ANGLE, 1, None))
    if why == "off":
        monkeypatch.setattr(C, "BEETLE_ON", False)
    elif why == "nest":
        col.nest = None
    elif why == "shut":
        col.nest.opened = False
    elif why == "few":
        del col.workers[C.BEETLE_MIN_WORKERS - 1:]
    elif why == "indoors":
        monkeypatch.setattr(IN, "indoors", lambda c: True)
    elif why == "plug":
        col.rain_plug = True
    elif why == "spider":
        SP.spawn(col)
    elif why == "quarry":
        col.quarry = object()
    elif why == "burrow":
        BR.record(col.nest, BR.trace(col, x0, ANGLE, 1))
    else:
        col.beetle_wait = 100.0
    IN.step(col, 1.0)
    assert col.intruder is None


def test_it_comes_and_the_others_stay_away(monkeypatch):
    col, x0 = ready()
    monkeypatch.setattr(BR, "find", lambda c, r: (x0, ANGLE, 1, None))
    IN.step(col, 1.0)
    assert col.intruder is not None and col.beetles == 1
    col.spider = None
    assert not SP.allowed(col) and not BP.allowed(col)


def test_no_line_waits(monkeypatch):
    col, _ = ready()
    monkeypatch.setattr(BR, "find", lambda c, r: None)
    for _ in range(C.BEETLE_TRIES):
        IN.step(col, 1.0)
    assert col.beetle_wait == C.BEETLE_RETRY_S


def test_demo_needs_little():
    col, _ = ready(workers=3)
    IN.demo(col)
    assert IN.allowed(col)
    col.rain_plug = True
    assert IN.allowed(col)
    col.nest.opened = False
    assert not IN.allowed(col)


@pytest.mark.parametrize("dt", [0.1, 7.0])
def test_walk_dig_in_flee_gone(dt):
    col, x0 = ready()
    s = come(col, x0)
    assert s.x == 0 or s.s < -C.SPIDER_EDGE
    rng = col.rng.getstate()
    seen = ["walk"]
    heads, inside = [], []
    for _ in range(int(3000 / dt)):
        IN.step(col, dt)
        if col.intruder is None:
            break
        if s.state != seen[-1]:
            seen.append(s.state)
        if s.state in ("dig", "in"):
            heads.append(s.s)
        if s.state == "in":
            inside.append(s.s)
    assert col.intruder is None and seen == ["walk", "dig", "in", "flee"]
    assert col.rng.getstate() == rng
    b = col.nest.burrow()
    assert b is not None and b["fill"]
    assert all(not col.world.is_solid(*c) for c in b["cells"][-10:])
    assert s.track.at[1] <= max(inside) <= s.track.end + 1e-6
    if dt < 1.0:
        assert heads[0] < 2.0 and len(set(inside)) > 20
    assert s.s <= s.start and col.beetle_wait >= C.BEETLE_GAP_S[0]
    assert col.events is not None


def test_the_line_both_ways():
    col, x0 = ready()
    s = come(col, x0)
    x, y, angle = s.pose()
    assert x < x0 and y < col.world.surface[max(0, int(x))] and abs(angle) < 20
    until(col, s, "in")
    x, y, angle = s.pose()
    assert x > x0 and y > G and angle < -10
    head = s.s
    IN.flee(col, s)
    assert s.dir == -1
    IN.step(col, 0.5)
    assert s.s < head
    gone(col)


def test_a_changed_nest_makes_it_give_up():
    col, x0 = ready()
    s = come(col, x0)
    col.world.set_cell(x0 + 10, G + 10, 5)          # stone on the line
    until(col, s, "flee")
    assert col.nest.burrow() is None
    gone(col)


def test_a_change_while_it_digs():
    col, x0 = ready()
    s = come(col, x0)
    until(col, s, "dig")
    col.nest.shaft.append((x0 + 12, G + 12))
    until(col, s, "flee")
    gone(col)
    assert col.nest.burrow()["fill"]


@pytest.mark.parametrize("why", ["indoors", "plug"])
def test_bad_weather_sends_it_out(monkeypatch, why):
    col, x0 = ready()
    s = come(col, x0)
    until(col, s, "dig")
    if why == "plug":
        col.rain_plug = True
    else:
        monkeypatch.setattr(IN, "indoors", lambda c: True)
    IN.step(col, 0.5)
    assert s.state == "flee"


def test_a_save_in_the_middle():
    col, x0 = ready()
    s = come(col, x0)
    until(col, s, "in")
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    again = state.colony_from_dict(d, col.world)
    assert again.intruder is None and again.nest.burrow()["fill"]
    assert isinstance(again.beetle_rng, random.Random)
