"""The earthworm in the soil (phase 18 block 2)."""
import json
import os
import random
import sys

import pytest

import main
from modules.antfarm import captions
from modules.antfarm import config as C
from modules.antfarm import earthworm as EW
from modules.antfarm import hollows as HO
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.nav import bfs

from test_flood import DEEP, UPPER, scene

HERE = os.path.dirname(os.path.abspath(__file__))


def nest():
    col = scene()
    col.world.hollows.clear()
    return col


def found(col, visit, seeds=range(200)):
    out = []
    for s in seeds:
        r = EW.find(col, random.Random(s), visit)
        if r is not None:
            out.append(r)
    return out


def test_routes_keep_the_rules():
    col = nest()
    w = col.world
    zones = EW.forbidden(col)
    shut, under = zones
    for visit in (False, True):
        routes = found(col, visit)
        assert routes, visit
        for r in routes:
            assert r.points[0][1] >= C.GRID_H
            for c, k in r.cells:
                assert EW.refused(w, c, zones) is None
                assert c not in shut and not (c in under and not w.is_open(*c))
                assert not any((c[0] + a, c[1] + b) in shut for a, b in EW.DISC)
                assert c[1] >= w.surface[c[0]] + C.WORM_TOP
                assert w.material(*c) != W.STONE


def test_a_visit_ends_at_an_allowed_side_wall():
    col = nest()
    w = col.world
    aims = {c for c, _ in EW.walls(col)}
    assert aims
    for r in found(col, True):
        x, y = (int(round(v)) for v in r.points[-1])
        assert any((x + dx + e, y + dy) in aims for dx, dy in EW.DISC for e in (-1, 0, 1))
        assert all(not w.is_open(*c) for c, _ in r.cells)


def test_no_visit_when_all_rooms_are_kept():
    col = nest()
    col.nest.spurs = []
    col.brood = [{"stage": "egg", "pile": i, "age": 0.0} for i in (0, DEEP, UPPER)]
    assert EW.walls(col) == []
    assert EW.find(col, random.Random(1), True) is None


def test_same_seed_same_route():
    col = nest()
    for visit in (False, True):
        s = next(s for s in range(200) if EW.find(col, random.Random(s), visit))
        a, b = (EW.find(col, random.Random(s), visit) for _ in range(2))
        assert a.points == b.points and a.cells == b.cells


def first(col, visit):
    return next(r for r in (EW.find(col, random.Random(s), visit) for s in range(200)) if r)


def open_tunnel(col, visit=True):
    """A visit's whole tunnel, dug into the world."""
    r = first(col, visit)
    h = EW.new_tunnel()
    col.world.hollows.append(h)
    EW.extend(col.world, h, r.cells)
    return r, h


def test_sealed_digging_keeps_the_nav_version():
    col = nest()
    w = col.world
    r = first(col, False)
    h = EW.new_tunnel()
    w.hollows.append(h)
    v = w.version
    EW.extend(w, h, r.cells)
    assert w.version == v and not h["open"] and len(h["cells"]) == len(r.cells)
    assert all(w.material(*c) == W.HOLLOW and w.is_solid(*c) for c in h["cells"])
    n = len(h["cells"])
    low, was = min(h["at"]), h["at"].count(min(h["at"]))
    assert EW.fall(col, h) and w.version == v
    assert len(h["cells"]) == n - 1 == len(h["at"]) and h["at"].count(low) == was - 1
    while EW.fall(col, h):
        pass
    assert h["cells"] == [] and h["at"] == [] and not EW.falling(col, h)


def test_a_break_in_by_the_worm():
    col = nest()
    w = col.world
    r, h = open_tunnel(col)
    assert h["open"] and h["by"] and w.is_open(*h["by"]) and w.breaches == [0]
    assert all(w.is_open(*c) for c in h["cells"])
    assert EW.contacts(w, h)


def test_a_break_in_by_a_digger():
    col = nest()
    w = col.world
    r = first(col, False)
    h = EW.new_tunnel()
    w.hollows.append(h)
    EW.extend(w, h, r.cells[:len(r.cells) // 2])
    x, y = h["cells"][0]
    w.dig(x, y)
    assert h["open"]
    EW.extend(w, h, r.cells[len(r.cells) // 2:])
    assert all(w.is_open(*c) for c in h["cells"]) and set(h["cells"]) == w.hollow_open


def test_the_fall_leaves_a_stump_the_ants_reach():
    col = nest()
    w = col.world
    r, h = open_tunnel(col)
    by = h["by"]
    while EW.fall(col, h):
        dist = bfs(w, [(*by, 0)])
        assert all(dist[y * C.GRID_W + x] >= 0 for x, y in h["cells"])
    assert not EW.falling(col, h)
    ends = [h["at"][i] for i in EW.contacts(w, h)]
    assert h["cells"] and ends
    assert all(min(abs(k - e) for e in ends) <= C.WORM_KEEP for k in h["at"])
    assert all(w.is_open(*c) for c in h["cells"])


def test_it_never_falls_onto_an_ant():
    col = nest()
    r, h = open_tunnel(col)
    far, i = max(EW._loose(col, h))
    a = col.workers[0]
    a.x, a.y = h["cells"][i]
    assert not EW.fall(col, h) and col.world.is_open(a.x, a.y)


def test_a_spur_touched_second_is_marked():
    col = nest()
    r, h = open_tunnel(col)
    by = sorted({c for _, c in EW._beside(col.world, h)})
    col.nest.spurs = [{"cells": [by[0]], "done": True, "room": 0},
                      {"cells": [by[-1]], "done": False, "room": 0},
                      {"cells": [(1, 1)], "done": True, "room": 0}]
    EW.mark(col, h)
    assert [s.get("hollow", False) for s in col.nest.spurs] == [True, True, False]
    assert not HO.adopt(col)


def test_round_trip_and_an_old_world():
    col = nest()
    col.world.worms = True
    r, h = open_tunnel(col)
    d = json.loads(json.dumps(col.world.to_state()))
    back = W.World.from_state(d)
    assert back.worms and back.hollows == col.world.hollows and back.hollow_open == set(h["cells"])
    del d["worms"]
    assert W.World.from_state(d).worms is False


def run(col, sim_s, dt=0.5):
    """Only the worm's step."""
    for _ in range(int(sim_s / dt)):
        col.nav.tick(dt)
        EW.step(col, dt)
        col.world.breaches.clear()


def visit_of(kind):
    col = nest()
    col.world.worms = True
    col.worm_wait = 0.0
    col.worm_rng = random.Random(5)
    col.worm_kind = kind
    for _ in range(200):
        EW.step(col, 1.0)
        if col.worm is not None:
            return col
    raise AssertionError("no worm")


@pytest.mark.parametrize("kind", (False, True))
def test_a_whole_visit(kind):
    col = visit_of(kind)
    h = col.worm.hole
    run(col, 1200)
    assert col.worm is None and col.worms == 1 and h["cells"]
    assert h["open"] is kind
    assert [e["kind"] for e in col.events.items] == ["worm"]
    before = len(h["cells"])
    run(col, C.WORM_STAND_S + before * C.WORM_FALL_S + 100, 1.0)
    assert not EW.falling(col, h)
    assert bool(h["cells"]) is kind and (h in col.world.hollows) is kind


def test_it_turns_back_half_way():
    col = visit_of(False)
    run(col, 60)
    s = col.worm
    n = len(s.hole["cells"])
    rest = {c for c, k in s.route.cells if k > s.s}
    col.nest.work = list(rest)
    run(col, 10)
    assert s.state == "back" and len(s.hole["cells"]) == n
    run(col, 600)
    assert col.worm is None


def test_each_reason_against():
    col = nest()
    col.world.worms = True
    assert EW.allowed(col)
    for name, value in (("rain_plug", True), ("intruder", object()), ("flood", {}),
                        ("flight", object()), ("worm", object())):
        was = getattr(col, name)
        setattr(col, name, value)
        assert not EW.allowed(col), name
        setattr(col, name, was)
    col.nest.opened = False
    assert not EW.allowed(col)
    col.nest.opened = True
    col.world.worms = False
    assert not EW.allowed(col)
    EW.demo(col)
    assert EW.allowed(col)
    col.winter = True
    assert not EW.allowed(col)
    col.winter = False
    col.nest.spurs.append({"cells": [], "done": False, "room": 0, "beetle": True})
    assert not EW.allowed(col)
    col.nest.spurs.pop()
    col.ended = lambda: True
    assert not EW.allowed(col)
    del col.ended
    assert EW.allowed(col)
    col.world.hollows.append(dict(EW.new_tunnel(), cells=[(1, 1)], at=[0]))
    assert not EW.allowed(col)


def test_a_finished_stump_is_not_walked_every_tick(monkeypatch):
    col = nest()
    col.world.worms = True
    r, h = open_tunnel(col)
    while EW.fall(col, h):
        pass
    h["t"] = C.WORM_STAND_S
    col.worm_left.clear()           # as after a load
    calls = []
    real = EW._loose
    monkeypatch.setattr(EW, "_loose", lambda *a: calls.append(1) or real(*a))
    col.worm_wait = 1e9
    run(col, 600, 0.1)
    assert len(calls) <= 2 + 600 / C.WORM_CHECK_S
    assert col.worm_wait < 1e9 - 500        # the wait runs beside a finished stump


def test_the_wait_starts_when_the_last_cell_has_fallen():
    col = nest()
    col.world.worms = True
    r, h = open_tunnel(col)
    h["t"] = C.WORM_STAND_S
    col.worm_wait = 1e9
    run(col, 10, 1.0)
    assert col.worm_wait == 1e9
    run(col, len(h["cells"]) * C.WORM_FALL_S + 100, 1.0)
    assert not EW.falling(col, h) and col.worm_wait < 1e9


def test_the_present_farm_never_gets_one():
    col = nest()
    state_ = col.rng.getstate()
    col.worm_wait = 0.0
    run(col, 100)
    assert col.worm is None and col.worms == 0 and col.rng.getstate() == state_


def test_a_save_in_the_middle():
    col = visit_of(False)
    run(col, 120)
    n = len(col.worm.hole["cells"])
    assert n
    back = state.restore(json.loads(json.dumps(state.snapshot(col.world, col, 0.0, 0.0, None))))[1]
    assert back.worm is None and len(back.world.hollows[-1]["cells"]) == n
    run(back, C.WORM_STAND_S + n * C.WORM_FALL_S + 100, 1.0)
    assert not back.world.hollows


def test_the_record_waits_for_explorers():
    col = nest()
    w = col.world
    w.hollows.append(EW.new_tunnel())
    a = col.workers[0]
    a.task = "explore"
    run(col, 2)
    assert len(w.hollows) == 1
    a.task = ""
    run(col, 2)
    assert not w.hollows


def test_captions():
    col = nest()
    r, h = open_tunnel(col)
    HO.step(col, 0.1)
    a = next(a for a in col.workers if a.task == "explore")
    assert captions.caption(a, col)[1] == "exploring a worm's tunnel"


def test_the_stats_leave_the_worm_out_of_the_hollows():
    col = nest()
    open_tunnel(col)
    st = col.stats()
    assert (st["worm_tunnels"], st["worm_open"], st["worm"], st["worms"]) == (1, 1, 0, 0)
    assert (st["hollows"], st["hollows_open"]) == (0, 0)


def test_the_flag():
    assert main.parse_args(["--worm"]).worm


def test_the_tool_on_the_test_save():
    sys.path.insert(0, os.path.join(HERE, "..", "tools"))
    import worms
    worms.run(os.path.join(HERE, "data", "save-400x240.json.gz"), limit=3.0)
