"""The earthworm in the soil (phase 18 block 2)."""
import random

from modules.antfarm import config as C
from modules.antfarm import earthworm as EW
from modules.antfarm import world as W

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
