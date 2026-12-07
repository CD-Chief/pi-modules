import random

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.ants import Ant
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest


def make(seed=1):
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    col.nest = plan_nest(w, (200, w.surface[200] - 1), random.Random(seed))
    return w, col


def run(col, n=2000):
    for _ in range(n):
        if not col.grains:
            break
        col.settle(C.SETTLE_STEP_S)


def test_grain_falls_and_rests():
    w, col = make()
    x = 330
    y = w.surface[x] - 6
    assert col.spawn_grain(x, y, 1)
    old = list(w.surface)
    run(col)
    assert not col.grains and col.spoil == 1
    gx = next(c for c in range(C.GRID_W) if w.surface[c] != old[c])
    assert w.surface[gx] == old[gx] - 1
    assert w.material(gx, w.surface[gx]) == W.SPOIL
    assert w.material(gx, w.surface[gx] + 1) == W.GRASS


def test_pile_slopes_and_support():
    w, col = make()
    x = 350
    old = list(w.surface)
    for _ in range(60):
        col.spawn_grain(x, w.surface[x] - 8, 0)
        run(col)
    assert col.spoil == 60 and col.lost == 0
    for c in range(300, 400):
        if w.surface[c] < old[c]:
            assert w.material(c, w.surface[c]) == W.SPOIL
            assert w.is_solid(c, w.surface[c] + 1)
        left, right = w.surface[max(0, c - 1)], w.surface[min(C.GRID_W - 1, c + 1)]
        assert w.surface[c] >= min(left, right) - 1


def test_keep_columns_stay_clear():
    w, col = make()
    n = col.nest
    for x in (n.keep[0] - 1, n.keep[1] + 1):
        for _ in range(30):
            col.spawn_grain(x, w.surface[x] - 3, 0)
            run(col)
    for x in range(n.keep[0], n.keep[1] + 1):
        for y in range(C.GRID_H):
            assert w.material(x, y) != W.SPOIL
    assert col.spoil == 60


def test_worker_lifted():
    w, col = make()
    x = 350
    col.workers.append(Ant("worker", x, w.surface[x] - 1, 0, 6.0, random.Random(1), w))
    a = col.workers[0]
    w.set_cell(a.x, a.y, W.SPOIL, 0)
    assert col.lift()
    assert not w.is_solid(a.x, a.y) and a.y == w.surface[x] - 2


def test_drop_x_walks_out():
    w, col = make()
    n = col.nest
    s = -n.side
    base = n.x0 - 10 if s < 0 else n.x1 + 10
    col.rng = random.Random(0)
    x0 = col.drop_x(n)
    assert abs(x0 - (n.x0 if s < 0 else n.x1)) in range(C.MOUND_DIST[0], C.MOUND_DIST[1] + 1)
    assert base
    for c in range(1, C.GRID_W - 1):
        w.surface[c] -= C.MOUND_MAX_H
    cleared = col.drop_x(n)
    assert (cleared - x0) * s > 0 or cleared in (1, C.GRID_W - 2)
