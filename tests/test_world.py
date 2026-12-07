import numpy as np

from modules.antfarm import config as C
from modules.antfarm import world as W


def test_same_seed_identical():
    a, b = W.World(7), W.World(7)
    assert np.array_equal(a.cells, b.cells)
    assert np.array_equal(a.shade, b.shade)
    assert a.surface == b.surface


def test_different_seeds_differ():
    assert not np.array_equal(W.World(1).cells, W.World(2).cells)


def test_surface_band_and_step():
    for seed in range(5):
        s = W.World(seed).surface
        assert len(s) == C.GRID_W
        assert all(C.SURFACE_MIN * C.GRID_H - 1 <= v <= C.SURFACE_MAX * C.GRID_H + 1 for v in s)
        assert all(abs(s[i] - s[i + 1]) <= C.MAX_STEP for i in range(len(s) - 1))


def test_column_order():
    w = W.World(3)
    for x in range(C.GRID_W):
        col = [int(v) for v in w.cells[:, x]]
        s = w.surface[x]
        assert all(v == W.AIR for v in col[:s])
        assert col[s] == W.GRASS
        assert col[s + 1] == W.TOPSOIL
        rest = col[s + 1:]
        # Order never goes back: topsoil, then dirt/stone, then clay/stone.
        rank = {W.TOPSOIL: 0, W.DIRT: 1, W.CLAY: 2}
        last = 0
        for v in rest:
            if v == W.STONE:
                continue
            assert v in rank
            assert rank[v] >= last
            last = rank[v]
        assert W.TUNNEL not in col


def test_stone_only_in_dirt_and_clay_zone():
    w = W.World(5)
    assert int((w.cells == W.STONE).sum()) > 0
    for x in range(C.GRID_W):
        top = np.where(w.cells[:, x] == W.TOPSOIL)[0]
        stone = np.where(w.cells[:, x] == W.STONE)[0]
        if len(stone):
            assert stone.min() > top.max()


def find(w, mat):
    ys, xs = np.where(w.cells == mat)
    return int(xs[0]), int(ys[0])


def test_dig():
    w = W.World(4)
    x, y = find(w, W.DIRT)
    assert w.dig(x, y) == W.DIRT
    assert w.material(x, y) == W.TUNNEL and w.is_open(x, y)
    assert (x, y) in w.dirty


def test_dig_refuses():
    w = W.World(4)
    for mat in (W.STONE, W.AIR, W.GRASS):
        x, y = find(w, mat)
        assert w.dig(x, y) is None
        assert w.material(x, y) == mat
    assert not w.dirty
