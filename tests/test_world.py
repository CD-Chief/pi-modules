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
        lo = C.SKY_TOP + C.SURFACE_MIN * C.GROUND_H - 1
        hi = C.SKY_TOP + C.SURFACE_MAX * C.GROUND_H + 1
        assert all(lo <= v <= hi for v in s)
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
    y0 = C.SKY_TOP + 100
    for y in range(y0, y0 + 5):
        for x in range(100, 105):
            w.dig(x, y)
    from modules.antfarm.ants import walkable
    assert walkable(w, 102, y0 + 2)              # dug, no solid neighbour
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


def _turns(s):
    """Surface direction changes, ignoring flat stretches."""
    d = [b - a for a, b in zip(s, s[1:]) if b != a]
    return sum(1 for a, b in zip(d, d[1:]) if (a > 0) != (b > 0))


def test_sky_above_the_hills():
    for seed in range(5):
        w = W.World(seed)
        assert min(w.surface) >= C.SKY_TOP + 0.18 * C.GROUND_H - 1
        assert (w.cells[:min(w.surface)] == W.AIR).all()


def test_hills_keep_their_width():
    # direction changes over a 400 column stretch stay near the old world's count
    for seed in range(5):
        s = W.World(seed).surface
        per_block = [_turns(s[i:i + 400]) for i in (0, 400, 800)]
        total = _turns(s)
        assert abs(total - 3 * (sum(per_block) / 3)) <= 4
        old = _turns(W.World(seed).surface[:400])
        assert all(abs(n - old) <= max(2, 0.2 * old) + 2 for n in per_block)


def test_pinned_surface_is_kept():
    vals = [C.SKY_TOP + 60 + abs((i // 7) % 8 - 4) for i in range(400)]   # a zigzag, step 1
    s = W.World(9, pin=(400, vals)).surface
    assert s[400:800] == vals
    assert all(abs(s[i] - s[i + 1]) <= C.MAX_STEP for i in range(len(s) - 1))


def test_stones_cover_the_width():
    w = W.World(4)
    cols = np.where((w.cells == W.STONE).any(axis=0))[0]
    for third in range(3):
        lo = third * C.GRID_W // 3
        assert ((cols >= lo) & (cols < lo + C.GRID_W // 3)).any()
