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


def _flat_spoil(w, x0, x1):
    """A flat spoil top one row above the ground between x0 and x1."""
    y = min(w.surface[x] for x in range(x0, x1 + 1)) - 1
    for x in range(x0, x1 + 1):
        for yy in range(y, w.surface[x]):
            w.set_cell(x, yy, W.SPOIL)
        w.surface[x] = y
    return y


def relax(col, secs=10):
    for _ in range(secs * 10):
        col.relax(0.1)


def test_spike_relaxes():
    w, col = make()
    x0 = 340
    y = _flat_spoil(w, x0 - 6, x0 + 6)
    w.set_cell(x0, y - 1, W.SPOIL)
    w.set_cell(x0, y - 2, W.SPOIL)
    w.surface[x0] = y - 2
    col.relax_mark(x0)
    relax(col)
    assert col.relaxed >= 1
    for x in range(x0 - 6, x0 + 6):
        assert abs(col._land(x) - col._land(x + 1)) <= 1
    n = sum(1 for x in range(x0 - 6, x0 + 7) for yy in range(y - 3, y)
            if w.material(x, yy) == W.SPOIL)
    assert n == 2


def test_relax_skips_keep_and_busy():
    w, col = make()
    n = col.nest
    k = n.keep[1] + 1 if n.side > 0 else n.keep[0] - 1
    s = 1 if n.side > 0 else -1     # away from the keep
    y = _flat_spoil(w, min(k, k + 8 * s), max(k, k + 8 * s))
    for x in (k, k + 3 * s):
        w.set_cell(x, y - 1, W.SPOIL)
        w.set_cell(x, y - 2, W.SPOIL)
        w.surface[x] = y - 2
    b = k + 6 * s                   # a spike with an ant on top
    w.set_cell(b, y - 1, W.SPOIL)
    w.set_cell(b, y - 2, W.SPOIL)
    w.surface[b] = y - 2
    for ax, ay in ((k + 2 * s, y - 1), (b, y - 3)):
        a = Ant("worker", ax, ay, 0, 6.0, random.Random(1), w)
        a.role = "test"
        col.workers.append(a)
    a = col.workers[0]
    col.relax_all()
    relax(col)
    for x in range(n.keep[0], n.keep[1] + 1):
        for yy in range(C.GRID_H):
            assert w.material(x, yy) != W.SPOIL
    assert w.material(a.x, a.y) == W.AIR and w.material(a.x, a.y - 1) == W.AIR
    assert w.material(b, y - 2) == W.SPOIL     # under an ant: waits, still marked
    assert b in col.relax_cols | col.relax_busy


def test_relax_rate():
    w, col = make()
    x0 = 340
    y = _flat_spoil(w, x0 - 20, x0 + 20)
    for x in range(x0 - 18, x0 + 19, 3):
        w.set_cell(x, y - 1, W.SPOIL)
        w.set_cell(x, y - 2, W.SPOIL)
        w.surface[x] = y - 2
    col.relax_all()
    col.relax(1.0)
    assert col.relaxed <= C.RELAX_MAX


def test_relax_waits_while_all_busy():
    """With every marked column busy, relax scans no column for a second."""
    w, col = make()
    x0 = 340
    y = _flat_spoil(w, x0 - 6, x0 + 6)
    w.set_cell(x0, y - 1, W.SPOIL)
    w.set_cell(x0, y - 2, W.SPOIL)
    w.surface[x0] = y - 2
    for x in (x0 - 1, x0, x0 + 1):
        a = Ant("worker", x, y - 3, 0, 6.0, random.Random(1), w)
        a.role = "test"
        col.workers.append(a)
    col.relax_cols = set()
    col.relax_mark(x0)
    calls = []
    real = col._free_fn

    def spy(nest):
        f = real(nest)

        def free(x):
            calls.append(x)
            return f(x)
        return free
    col._free_fn = spy
    seen = []
    for _ in range(30):
        col.relax(0.1)
        seen.append(len(calls))
    first = next(i for i, n in enumerate(seen) if n)
    assert seen[first] == 3                         # the three marked columns, all busy
    assert seen[first + 9] == 3                     # nothing scanned for the next 0.9 s
    assert seen[first + 12] > 3                     # rechecked after a sim s


def test_relax_all_marks_mound_only():
    w, col = make()
    x0 = 340
    _flat_spoil(w, x0 - 4, x0 + 4)
    col.relax_all()
    assert col.relax_cols == set(range(x0 - 4, x0 + 5))


def exit_record(col, x0):
    """A bare exit at columns x0 .. x0 + TUNNEL_W - 1."""
    x1 = x0 + C.TUNNEL_W - 1
    e = {"cells": [], "plug": [], "x0": x0, "x1": x1,
         "keep": (x0 - C.EXIT_KEEP, x1 + C.EXIT_KEEP), "room": 1, "done": False}
    col.nest.exits.append(e)
    return e


def test_founding_heap_stays_off_an_exit_in_its_path():
    w, col = make()
    n = col.nest
    s = -n.side
    e = exit_record(col, n.x0 - 17 if s < 0 else n.x1 + 14)
    k0, k1 = e["keep"]
    for _ in range(300):
        x = col.drop_x(n)
        col.spawn_grain(x, w.surface[x] - 1, 0)
        run(col)
    for x in range(k0 - 3, k1 + 4):
        d = max(k0 - x, x - k1, 0)
        rows = n.ground[x] - w.surface[x]
        assert rows <= (min(C.EXIT_MOUND_H, d) if d else 0), (x, rows)


def settle_drops(w, col, e, n=300):
    for _ in range(n):
        x = col.exit_drop_x(e)
        col.spawn_grain(x, w.surface[x] - 1, 0)
        run(col)


def lip_exit(col, x0, lip):
    e = exit_record(col, x0)
    e["lip"] = lip
    return e


def test_drops_follow_the_lips():
    w, col = make()
    n = col.nest
    e = lip_exit(col, n.keep[1] + 60, (1, 3))
    k0, k1 = e["keep"]
    loose = 0
    for _ in range(300):
        x = col.exit_drop_x(e)
        assert not n.in_keep(x)
        loose += max(k0 - x, x - k1) >= C.LOOSE_DIST[0]
        col.spawn_grain(x, w.surface[x] - 1, 0)
        run(col)
    assert loose

    def rows(x):
        return n.ground[x] - w.surface[x]
    for x in range(k0, k1 + 1):
        assert rows(x) == 0
    for d in range(1, 4):
        assert rows(k0 - d) <= e["lip"][0]
        assert rows(k1 + d) <= e["lip"][1]
    assert max(rows(k1 + d) for d in range(1, 6)) > max(rows(k0 - d) for d in range(1, 6))


def test_exit_without_lip_drops_as_before(monkeypatch):
    w, col = make()
    e = exit_record(col, col.nest.keep[1] + 60)
    k0, k1 = e["keep"]
    xs = {col.exit_drop_x(e) for _ in range(200)}
    assert all(1 <= max(k0 - x, x - k1) <= max(C.EXIT_MOUND_DIST) for x in xs)
