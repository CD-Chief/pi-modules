import json
import random

from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.nest import Nest, plan_nest


def make(seed=1):
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    col.nest = plan_nest(w, (200, w.surface[200] - 1), random.Random(seed))
    return w, col


def add_exit(col, x0, done=False, w=None):
    """A bare exit record at columns x0, x0 + 1 (no cells needed for the keep rules)."""
    e = {"cells": [(x0, 100), (x0 + 1, 100)], "plug": [(x0, 60), (x0 + 1, 60)],
         "keep": (x0 - C.EXIT_KEEP, x0 + 1 + C.EXIT_KEEP), "x0": x0, "x1": x0 + 1,
         "room": 1, "done": done}
    col.nest.exits.append(e)
    return e


def test_in_keep_and_near_entrance():
    w, col = make()
    n = col.nest
    assert n.exits == []
    far = n.keep[1] + 100
    assert n.in_keep(n.keep[0]) and n.in_keep(n.keep[1]) and not n.in_keep(far)
    e = add_exit(col, far)
    assert n.in_keep(far - 1) and n.in_keep(far + 2) and not n.in_keep(far + 3)
    assert n.open_exits() == []
    assert n.near_entrance(far + 5) == (n.x0, n.x1)     # planned, not open: not an entrance
    e["done"] = True
    assert n.near_entrance(far + 5) == (far, far + 1)
    assert n.near_entrance(n.x0 + 3) == (n.x0, n.x1)


def test_settle_never_enters_exit_keep():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    add_exit(col, far)
    for x in (far - 3, far + 5):
        for _ in range(60):
            col.spawn_grain(x, w.surface[x] - 3, 0)
            for _ in range(2000):
                if not col.grains:
                    break
                col.settle(C.SETTLE_STEP_S)
    for x in range(far - 1, far + 3):
        for y in range(C.GRID_H):
            assert w.material(x, y) != W.SPOIL


def test_spawn_grain_side_away_from_nearest_entrance():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 80
    add_exit(col, far, done=True)
    x = far + 2
    y = w.surface[x] - 1
    col.spawn_grain(x, y, 0)
    gx = col.grains[-1][0]
    assert gx > x - 1 and gx >= far + 2        # right of the exit, not toward the founding shaft


def test_food_avoids_exit_keep(monkeypatch):
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 10 ** 6)
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    add_exit(col, far)
    for _ in range(400):
        col.foods = []
        it = FD.spawn(col)
        if it is not None:
            assert not n.in_keep(it["x"])
    col.foods = []
    it = FD.drop(col, far, 0)
    assert it is not None and not n.in_keep(it["x"])
    assert it["x"] in (far - 2, far + 3)


def test_drop_in_founding_keep_unchanged():
    w, col = make()
    n = col.nest
    k0, k1 = n.keep
    it = FD.drop(col, k0, 0)
    assert it is not None and it["x"] == k0 - 1


def test_out_field_has_no_source_in_exit_keep():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    add_exit(col, far)
    f = WK.out_field(col, 0)
    for x in range(far - 1, far + 3):
        y = w.surface[x] - 1
        assert f.dist[y * C.GRID_W + x] != 0       # 0 marks a source cell


def roundtrip(snap):
    return json.loads(json.dumps(snap))


def test_nest_roundtrip_with_exits():
    w, col = make()
    far = col.nest.keep[1] + 60
    add_exit(col, far)
    add_exit(col, far + 100, done=True)
    d = roundtrip(state.nest_to_dict(col.nest))
    n2 = state.nest_from_dict(d)
    assert n2.exits == col.nest.exits
    e = n2.exits[0]
    assert isinstance(e["keep"], tuple) and all(isinstance(c, tuple) for c in e["cells"])
    assert all(isinstance(c, tuple) for c in e["plug"])
    assert state.nest_to_dict(n2) == state.nest_to_dict(col.nest)


def test_old_nest_dict_without_exits():
    w, col = make()
    d = roundtrip(state.nest_to_dict(col.nest))
    del d["exits"]
    assert state.nest_from_dict(d).exits == []
    assert Nest().exits == []
