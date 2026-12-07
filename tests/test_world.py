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
    if mat == W.TUNNEL:
        w.set_cell(5, 5, W.TUNNEL)
        w.dirty.clear()
        return 5, 5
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
    for mat in (W.STONE, W.AIR, W.TUNNEL):
        x, y = find(w, mat)
        assert w.dig(x, y) is None
        assert w.material(x, y) == mat
    assert not w.dirty


def test_dig_grass_and_spoil():
    w = W.World(4)
    x, y = find(w, W.GRASS)
    assert w.dig(x, y) == W.GRASS
    w.set_cell(x, y, W.SPOIL, 2)
    old = w.dig(x, y)
    assert old == W.SPOIL_DIG + 2
    assert W.spoil_shade(old) == 2
    assert W.spoil_shade(W.CLAY) == 2 and W.spoil_shade(W.DIRT) == 1


def test_version_rises():
    w = W.World(4)
    v = w.version
    x, y = find(w, W.DIRT)
    w.dig(x, y)
    assert w.version > v
    v = w.version
    w.set_cell(x, y, W.SPOIL, 1)
    assert w.version == v + 1


def _walk_rule(w):
    op = (w.cells == W.AIR) | (w.cells == W.TUNNEL)
    solid = ~op
    below = np.zeros_like(op)
    below[:-1] = solid[1:]
    left = np.zeros_like(op)
    left[:, 1:] = solid[:, :-1]
    right = np.zeros_like(op)
    right[:, :-1] = solid[:, 1:]
    above = np.zeros_like(op)
    above[1:] = solid[:-1]
    return op & (below | left | right | above) | (w.cells == W.TUNNEL)


def test_tunnel_walkable_air_not():
    w = W.World(1)
    for y in range(100, 105):
        for x in range(100, 105):
            w.dig(x, y)
    from modules.antfarm.ants import walkable
    assert walkable(w, 102, 102)              # dug, no solid neighbour
    x = 50
    assert not walkable(w, x, w.surface[x] - 3)   # sky, nothing near


def test_walk_cache_matches_rule():
    import random
    w = W.World(3)
    assert np.array_equal(np.frombuffer(bytes(w.walk), dtype=np.uint8).reshape(
        C.GRID_H, C.GRID_W) == 1, _walk_rule(w))
    rng = random.Random(1)
    for _ in range(300):
        x = rng.randrange(C.GRID_W)
        y = rng.randrange(40, 120)
        if rng.random() < 0.5:
            w.dig(x, y)
        else:
            w.set_cell(x, y, W.SPOIL, rng.randrange(3))
    got = np.frombuffer(bytes(w.walk), dtype=np.uint8).reshape(C.GRID_H, C.GRID_W) == 1
    assert np.array_equal(got, _walk_rule(w))
