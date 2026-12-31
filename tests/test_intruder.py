"""The digging beetle (phase 16 block 4)."""
import json
import random

import pytest

from modules.antfarm import alarm as AL
from modules.antfarm import bigprey as BP
from modules.antfarm import burrow as BR
from modules.antfarm import captions
from modules.antfarm import config as C
from modules.antfarm import intruder as IN
from modules.antfarm import shelter as SH
from modules.antfarm import spider as SP
from modules.antfarm import state
from modules.antfarm import workers as WK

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


def inside(col, x0):
    s = come(col, x0)
    until(col, s, "in")
    return s


def tick(col, seconds, dt=0.5):
    """The beetle, the alarm and the attackers, nothing else."""
    for _ in range(int(seconds / dt)):
        IN.step(col, dt)
        AL.step(col, dt)
        for a in list(col.workers):
            if a.task == "attack":
                AL.attack(a, dt, col)


def brood(col, n, pile=1, stage="larva"):
    col.brood[:] = [{"stage": stage, "age": 0.0, "pile": pile, "fed": 0.0, "hunger": 0.0,
                     "neglect": 0.0} for _ in range(n)]


def fighters(col, s, n):
    """n attackers standing on the room's floor beside it."""
    floor = AL._floor(col, s)
    out = col.workers[:n]
    for i, a in enumerate(out):
        want = int(s.track.pts[2][0]) + C.ATTACK_SLOTS[i]
        a.x, a.y = min(floor, key=lambda c: abs(c[0] - want))
        a.task, a.timer, a.role = "attack", 1000.0, "idle"
        s.foes.append(a)
    return out


def test_reaching_the_room_raises_the_alarm_and_ants_come(monkeypatch):
    col, x0 = ready()
    monkeypatch.setattr(C, "ATTACK_P", 1.0)
    monkeypatch.setattr(C, "ATTACK_P_OLD", 1.0)
    monkeypatch.setattr(C, "BEETLE_STRIKE_P", 0.0)
    monkeypatch.setattr(C, "BEETLE_STAY_S", 1000.0)
    s = inside(col, x0)
    assert col.alarms
    a = col.workers[0]
    hx, hy = s.track.point(s.s)
    floor = AL._floor(col, s)
    a.x, a.y = min(floor, key=lambda c: abs(c[0] - hx))
    a.task, a.role = "", "idle"
    for _ in range(6):                          # the scent spreads
        AL.step(col, C.ALARM_CHECK_S)
    assert a.task == "attack" and a in s.foes
    assert captions._step(a, col) == "attacking the beetle"
    for _ in range(400):
        if s.state != "in":
            break
        tick(col, 0.5)
        a.timer = 100.0
    assert s.state == "flee" and s.nerve <= 0
    AL.attack(a, 0.5, col)
    assert a.task == "home"


def test_alarm_reaches_below_only_with_a_beetle_inside():
    col, x0 = ready()
    a = col.workers[0]
    a.task, a.role = "", "idle"
    a.y = col.world.surface[a.x] + C.ALARM_DEPTH + 5
    assert not AL._can_react(col, a)
    inside(col, x0)
    assert AL._can_react(col, a)


def test_caps_on_kills_and_brood(monkeypatch):
    col, x0 = ready()
    monkeypatch.setattr(C, "BEETLE_STRIKE_P", 1.0)
    monkeypatch.setattr(C, "BEETLE_BITE_NERVE", 0.0)
    brood(col, 10)
    col.brood[0]["pile"] = 0
    held = {"stage": "larva", "pile": 1}
    col.workers[-1].held = held
    s = inside(col, x0)
    queen = col.queen.phase
    n = len(col.workers)
    fighters(col, s, 4)
    tick(col, C.BEETLE_STAY_S - 1)
    assert s.kills == C.BEETLE_KILLS_MAX == col.deaths_beetle == n - len(col.workers)
    assert s.ate == C.BEETLE_BROOD_MAX == col.beetle_ate == col.dead_larvae
    assert len(col.brood) == 10 - C.BEETLE_BROOD_MAX
    assert any(b["pile"] == 0 for b in col.brood) and col.workers[-1].held is held
    assert col.queen.phase == queen


@pytest.mark.parametrize("way", ["timer", "gone", "not_a_foe", "leaving"])
def test_every_way_out_of_the_attack(way):
    col, x0 = ready()
    s = inside(col, x0)
    a = fighters(col, s, 1)[0]
    if way == "timer":
        a.timer = 0.1
    elif way == "gone":
        col.intruder = None
    elif way == "not_a_foe":
        s.foes.remove(a)
    else:
        IN.flee(col, s)
    AL.attack(a, 0.5, col)
    assert a.task == "home" and (way == "gone" or a not in s.foes)


def test_deaths_beetle_round_trip():
    col, _ = ready()
    col.kill(col.workers[0], "beetle")
    assert col.deaths_beetle == 1 and col.summary()["deaths_beetle"] == 1
    assert col.stats()["deaths_beetle"] == 1
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    assert state.colony_from_dict(d, col.world).deaths_beetle == 1
    del d["deaths_beetle"]
    assert state.colony_from_dict(d, col.world).deaths_beetle == 0


def deeper(col, x0):
    """A second room well below the first, and the burrow's room is 1."""
    left = x0 + 25
    cells = [(x, y) for x in range(left, left + 30) for y in range(G + 50, G + 58)]
    for c in cells:
        col.world.dig(*c)
    col.nest.rooms.append({"cells": cells, "done": True, "side": 1,
                           "floor": [(x, G + 57) for x in range(left, left + 30)]})


def walkable_down(col, x0):
    """A shaft from room 1 down into room 2."""
    for x in range(x0 + 40, x0 + 44):
        for y in range(G + 33, G + 51):
            col.world.dig(x, y)


def total(col):
    return len(col.brood) + sum(1 for a in col.workers if a.held is not None) + col.beetle_ate


def test_the_refuge_and_the_order():
    col, x0 = ready()
    deeper(col, x0)
    s = inside(col, x0)
    assert IN.danger(col) and s.room == 1 and IN.refuge(col) == 2
    brood(col, 3, pile=1)
    col.brood += [dict(col.brood[0], pile=p) for p in (0, 2)]
    assert IN.threatened(col, 2) == [1, 0]          # the founding chamber lies above
    col.nest.rooms[1]["shape"] = "pantry"
    assert IN.refuge(col) is None


def test_no_refuge_with_one_room_deep_enough():
    col, x0 = ready()
    inside(col, x0)
    brood(col, 3)
    IN.step(col, 2.0)
    assert IN.refuge(col) is None and not any(a.task == "rescue" for a in col.workers)


def test_brood_goes_down_and_none_is_lost(monkeypatch):
    col, x0 = ready()
    deeper(col, x0)
    walkable_down(col, x0)
    monkeypatch.setattr(C, "BEETLE_STAY_S", 200.0)
    monkeypatch.setattr(C, "ATTACK_P", 0.0)
    monkeypatch.setattr(C, "ATTACK_P_OLD", 0.0)
    brood(col, 12)
    s = come(col, x0)
    until(col, s, "in")
    floor = AL._floor(col, s)
    for i, a in enumerate(col.workers):
        a.x, a.y = floor[i % len(floor)]
        a.role, a.task = "nurse", "tend"
    most, told = 0, False
    for _ in range(3000):
        if col.intruder is None:
            break
        IN.step(col, 0.5)
        busy = [a for a in col.workers if a.task in ("rescue", "move")]
        most = max(most, len(busy))
        told = told or any(captions._step(a, col) == "carrying the brood deeper" for a in busy
                           if IN.danger(col))
        for a in busy:
            WK.update(a, 0.5, col)
        assert total(col) == 12
    assert col.rescued > 0 and most <= C.BEETLE_CARRIERS and told
    assert any(b["pile"] == 2 for b in col.brood)


def test_nobody_carries_brood_back_in_danger():
    col, x0 = ready()
    deeper(col, x0)
    inside(col, x0)
    brood(col, 3, pile=2, stage="egg")
    assert not WK._take_brood(col.workers[0], col)
    col.intruder = None
    assert WK._take_brood(col.workers[0], col)      # home again later
    assert col.workers[0].target[0] == col.home()


def test_a_carrier_that_dies_and_one_recalled():
    col, x0 = ready()
    deeper(col, x0)
    inside(col, x0)
    brood(col, 4)
    IN.step(col, 2.0)
    a, b = [w for w in col.workers if w.task == "rescue"][:2]
    a.x, a.y = col.pile_stand(1)[0][:2]
    IN.run_rescue(a, 0.1, col)
    assert a.task == "move" and a.held is not None and a.target[0] == 2 and total(col) == 4
    col.kill(a, "beetle")
    assert len(col.brood) == 4
    SH.recall(col)
    assert b.task == "home"


def test_a_restart_with_both_tasks():
    col, x0 = ready()
    deeper(col, x0)
    inside(col, x0)
    brood(col, 4)
    IN.step(col, 2.0)
    a, b = [w for w in col.workers if w.task == "rescue"][:2]
    b.task = "attack"
    b.timer = 30.0
    again = state.colony_from_dict(json.loads(json.dumps(state.colony_to_dict(col))), col.world)
    for w in again.workers:
        if w.task == "rescue":
            WK.update(w, 0.5, again)
        elif w.task == "attack":
            WK.update(w, 0.5, again)
    assert not any(w.task in ("rescue", "attack") for w in again.workers)
