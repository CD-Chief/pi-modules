"""The earthworm in the soil (phase 18 block 2)."""
import json
import random

from modules.antfarm import config as C
from modules.antfarm import earthworm as EW
from modules.antfarm import hollows as HO
from modules.antfarm import world as W
from modules.antfarm.nav import bfs

from test_flood import DEEP, UPPER, scene

N4 = EW.N4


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
