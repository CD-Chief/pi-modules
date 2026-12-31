import json

import pytest

from modules.antfarm import config as C
from modules.antfarm import crossing as CX
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.ants import DX, DY, moves

from test_forage import foragers

SIDES = (-1, 1)
MOUTHS = ("founding", "exit")


def add_exit(w, col):
    """A second open entrance: two columns dug 12 rows down, well away from the first."""
    x0 = col.nest.keep[1] + 40
    cells = [(x, y) for x in (x0, x0 + 1) for y in range(w.surface[x], w.surface[x] + 12)]
    for c in cells:
        w.dig(*c)
    e = {"cells": cells, "plug": [], "x0": x0, "x1": x0 + 1,
         "keep": (x0 - C.EXIT_KEEP, x0 + 1 + C.EXIT_KEEP), "room": 0, "done": True}
    col.nest.exits.append(e)
    return e


def scene(monkeypatch, mouth="founding", seed=1):
    """(w, col, ant, (x0, x1, keep)) with one forager and no food about."""
    w, col = foragers(monkeypatch, seed=seed, every=1e12)
    col.foods, col.food_next = [], 1e12
    col.creature = col.quarry = None
    a = col.workers[0]
    col.workers = [a]
    if mouth == "exit":
        e = add_exit(w, col)
        return w, col, a, (e["x0"], e["x1"], e["keep"])
    return w, col, a, (col.nest.x0, col.nest.x1, col.nest.keep)


def put(w, a, m, side, task="search"):
    """The ant on the rim beside mouth m, heading into it (side -1: left of it)."""
    a.x = m[0] - 1 if side < 0 else m[1] + 1
    a.y = w.surface[a.x] - 1
    a.heading = 0 if side < 0 else 4
    a.task, a.timer, a.reach, a.trail_wait, a.over = task, 500.0, 5.0, 1e6, None
    a.pause, a.bout, a.hunger, a.liberty = 0.0, 1e9, 0.0, 0.0


def on_far_side(a, m, side):
    return a.x > m[2][1] if side < 0 else a.x < m[2][0]


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("mouth", MOUTHS)
def test_path(monkeypatch, mouth, side):
    w, col, a, m = scene(monkeypatch, mouth)
    put(w, a, m, side)
    path = CX.plan(col, a)
    assert path
    x, y = a.x, a.y
    for nx, ny in path:
        assert any((x + DX[d], y + DY[d]) == (nx, ny) for d in moves(w, x, y))
        x, y = nx, ny
    rim = max(w.surface[m[0] - 1], w.surface[m[1] + 1])
    assert max(cy for _, cy in path) >= rim + 1
    assert x == (m[2][1] + 1 if side < 0 else m[2][0] - 1) and y < w.surface[x]


def test_no_path(monkeypatch):
    w, col, a, m = scene(monkeypatch)
    n = col.nest
    put(w, a, m, -1)
    a.x, a.y = n.x0, max(w.surface[n.x0 - 1], w.surface[n.x1 + 1]) + C.CROSS_DEEP + 1
    assert CX.plan(col, a) is None
    e = add_exit(w, col)
    e["done"] = False
    put(w, a, (e["x0"], e["x1"], e["keep"]), -1)
    assert CX.plan(col, a) is None                      # a planned exit is no entrance
    put(w, a, m, -1)
    for x in range(n.x0 - 4, n.x1 + 5):                 # the mouth plugged
        for y in range(w.surface[x], w.surface[x] + 5):
            w.set_cell(x, y, W.SPOIL)
    assert CX.plan(col, a) is None and not CX.begin(a, col) and a.over is None


def test_save_in_a_crossing(monkeypatch):
    w, col, a, m = scene(monkeypatch)
    put(w, a, m, -1)
    assert CX.begin(a, col)
    d = json.loads(json.dumps(state.ant_to_dict(a)))
    assert state.ant_from_dict(d).over == a.over
    del d["over"]                                       # a save from before crossings
    assert state.ant_from_dict(d).over is None
