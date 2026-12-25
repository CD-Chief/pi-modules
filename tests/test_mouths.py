import json
import random

from modules.antfarm import config as C
from modules.antfarm import mouths as MO
from modules.antfarm import nav as NV
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.ants import Ant, walkable
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest

X = 420          # left column of the test mouth, clear of the founding keep


def make(seed=1):
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    col.nest = plan_nest(w, (200, w.surface[200] - 1), random.Random(seed))
    return w, col


def keep():
    return (X - 1, X + 4)


def heap(w, col, x0, x1, rows):
    """A spoil block `rows` high over the old ground."""
    for x in range(x0, x1 + 1):
        g = col.nest.ground[x]
        for y in range(g - rows, g):
            w.set_cell(x, y, W.SPOIL)
        w.surface[x] = g - rows


def test_record_drops_cells_above_the_ground():
    w, col = make()
    g = col.nest.ground
    cells = [(x, y) for x in (X, X + 1) for y in range(g[x] - 4, g[x] + 6)]
    r = MO.record(col.nest, cells)
    assert all(y >= g[x] for x, y in r["cells"])
    assert r["plug"] == [c for c in r["cells"] if c[1] < g[c[0]] + C.PLUG_ROWS]
    assert (r["x0"], r["x1"]) == (X, X + 1)
    assert r["keep"] == (X - C.EXIT_KEEP, X + 1 + C.EXIT_KEEP)
    assert MO.record(col.nest, [(X, g[X] - 1)]) is None


def test_cone():
    assert [MO.cone(d) for d in (0, 1, 3, 9)] == [0, 1, C.EXIT_MOUND_H, C.EXIT_MOUND_H]


def test_heap_over_a_mouth_is_cleared_to_the_cone():
    w, col = make()
    g = col.nest.ground
    k0, k1 = keep()
    heap(w, col, k0 - 4, k1 + 4, 6)
    below = w.cells.copy()
    n = len(col.nest.ground)
    assert MO.level(col, keep())
    for x in range(k0 - C.EXIT_MOUND_H, k1 + C.EXIT_MOUND_H + 1):
        d = max(k0 - x, x - k1, 0)
        assert w.surface[x] == g[x] - MO.cone(d)
    assert col.washed > 0
    for x in range(n):
        assert (w.cells[g[x]:, x] == below[g[x]:, x]).all()


def test_cone_at_the_limit_stays():
    w, col = make()
    k0, k1 = keep()
    for x in range(k0 - 3, k1 + 4):
        rows = MO.cone(max(k0 - x, x - k1, 0)) + 1
        heap(w, col, x, x, rows)
    before = w.cells.copy()
    assert not MO.level(col, keep())
    assert (w.cells == before).all()
    assert MO.level(col, keep(), force=True)
    assert w.surface[X] == col.nest.ground[X]


def test_ant_comes_down_and_grain_is_not_left_behind():
    w, col = make()
    g = col.nest.ground
    k0, k1 = keep()
    heap(w, col, k0 - 4, k1 + 4, 6)
    a = Ant("worker", X, g[X] - 7, 0, 6.0, random.Random(1), w)
    col.workers.append(a)
    col.grains.append([X, g[X] - 6, 0])
    MO.level(col, keep())
    assert col.grains == []
    assert walkable(w, a.x, a.y) and g[X] - 1 <= a.y <= g[X]


def old_save():
    """A colony with a 2 wide shaft that goes on up through a 6 row heap, records taken at
    its top."""
    w, col = make()
    n = col.nest
    heap(w, col, X - 6, X + 7, 6)
    cells = [(x, y) for y in range(max(n.ground[X], n.ground[X + 1]) + 13,
                                   min(n.ground[X], n.ground[X + 1]) - 7, -1)
             for x in (X, X + 1)]
    for c in cells:
        w.dig(*c)
    top = [c for c in cells if c[1] < w.surface[c[0]] + C.PLUG_ROWS]
    n.exits.append({"cells": cells, "plug": top, "x0": X, "x1": X + 1, "keep": (X - 1, X + 2),
                    "room": 1, "done": True})
    return w, col


def reload(w, col):
    return state.restore(json.loads(json.dumps(state.snapshot(w, col, 1.0))))[:2]


def test_old_save_opens_the_mouth_on_load():
    w, col = old_save()
    ground = col.nest.ground
    old = col.nest.exits[0]["cells"]
    before = w.cells.copy()
    w2, c2 = reload(w, col)
    e = c2.nest.exits[0]
    assert e["cells"] == [c for c in old if c[1] >= ground[c[0]]]
    assert e["plug"] and all(ground[x] <= y < ground[x] + C.PLUG_ROWS for x, y in e["plug"])
    assert (e["x0"], e["x1"]) == (X, X + 1)
    for x in range(len(ground)):
        assert (w2.cells[ground[x]:, x] == before[ground[x]:, x]).all()
    for x in range(X - 1, X + 3):
        assert w2.surface[x] >= ground[x]
    bottom = e["cells"][0]
    for gx in (X - 10, X + 11):
        d = NV.bfs(w2, [(gx, w2.surface[gx] - 1, 0)], C.NAV_MAX_DIST)
        assert d[bottom[1] * C.GRID_W + bottom[0]] >= 0
    w3, c3 = reload(w2, c2)
    assert (w3.cells == w2.cells).all()
    assert c3.nest.exits == c2.nest.exits and c3.washed == c2.washed


def test_save_without_exits_is_untouched():
    w, col = make()
    before = w.cells.copy()
    w2, c2 = reload(w, col)
    assert (w2.cells == before).all() and c2.washed == 0


def test_save_that_needs_no_repair_keeps_its_mound():
    w, col = make()
    col.nest.opened = True
    k0, k1 = col.nest.keep
    heap(w, col, k1 + 1, k1 + 2, 6)
    before = w.cells.copy()
    w2, c2 = reload(w, col)
    assert (w2.cells == before).all() and c2.washed == 0
