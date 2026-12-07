import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.nest import next_cell, plan_nest, stand_cells


def plan(seed, w=None, x=200):
    w = w or W.World(seed)
    return w, plan_nest(w, (x, w.surface[x] - 1), random.Random(seed))


@pytest.mark.parametrize("seed", range(1, 21))
def test_plan(seed):
    w, n = plan(seed)
    lo, hi = C.NEST_MARGIN, C.GRID_W - 1 - C.NEST_MARGIN
    cols = [c for c, _ in n.shaft + n.chamber]
    assert min(cols) >= lo and max(cols) <= hi
    assert len(n.chamber) == 118
    assert len(n.plug) == 12
    assert len(n.floor) == C.CHAMBER_W - 1
    for y in range(n.base, n.ctop):
        assert sum(1 for _, yy in n.shaft if yy == y) == C.SHAFT_W
    for j in range(C.CHAMBER_H):
        assert (n.back, n.ctop + j) in n.chamber
    assert all(w.material(x, y) != W.STONE for x, y in n.todo)
    assert len(n.todo) == len(n.shaft) + len(n.chamber)


def test_stone_shifts_plan():
    w = W.World(2)
    _, n0 = plan(2, w)
    assert n0.shift == 0
    cx = (n0.x0 + n0.x1) // 2
    for y in range(n0.ctop - 3, n0.ctop + 2):
        for x in range(cx - 2, cx + 3):
            w.set_cell(x, y, W.STONE, 0)
    _, n = plan(2, w)
    assert n.shift != 0 or n.side != n0.side
    assert all(w.material(x, y) != W.STONE for x, y in n.todo)


def test_next_cell_fresh():
    w, n = plan(3)
    c = next_cell(w, n)
    assert c in n.shaft and w.material(*c) == W.GRASS
    top = min(w.surface[x] for x in range(n.x0, n.x1 + 1))
    if w.surface[n.back] == top:
        assert c == (n.back, top)


def test_stand_cells():
    w = W.World(5)
    x = next(x for x in range(30, 300)
             if len({w.surface[c] for c in range(x - 6, x + 7)}) == 1)
    y = w.surface[x] - 1
    cells = {(sx, sy): st for sx, sy, st in stand_cells(w, x, y)}
    assert cells[(x + 1, y)] == 0
    assert cells[(x + 5, y)] == 4
    assert (x, y) not in cells
    low = {(sx, sy) for sx, sy, _ in stand_cells(w, x, y, y + 1)}
    assert not low
