import random

import numpy as np
import pytest

from modules.antfarm import blend as B
from modules.antfarm import config as C
from modules.antfarm import edges as E
from modules.antfarm.world import AIR, DIRT, SPOIL, TUNNEL, World

H, W = 24, 24


def grid(fill=DIRT):
    return np.full((H, W), fill, np.uint8), np.ones((H, W), np.uint8)


def quarters(mat2, x, y):
    return mat2[2 * y:2 * y + 2, 2 * x:2 * x + 2]


def is_open(m):
    return (m == AIR) | (m == TUNNEL) | (m == E.LINE)


def test_far_cell_keeps_quarters():
    c, s = grid()
    c[:6] = AIR
    s[15, 15] = 2
    m2, s2 = E.build(c, s)
    assert (quarters(m2, 15, 15) == DIRT).all() and (quarters(s2, 15, 15) == 2).all()
    assert (quarters(m2, 10, 2) == AIR).all()


def test_straight_walls_flip_nothing():
    c, s = grid()
    c[:10] = AIR
    c[:, :5] = AIR
    m2, _ = E.build(c, s)
    # horizontal wall away from the corner
    for x in range(10, 20):
        assert (quarters(m2, x, 9) == AIR).all() and (quarters(m2, x, 10) == DIRT).all()
    for y in range(14, 20):
        assert (quarters(m2, 4, y) == AIR).all() and (quarters(m2, 5, y) == DIRT).all()


def test_convex_corner_opens():
    c, s = grid(AIR)
    c[12:, 12:] = DIRT
    m2, _ = E.build(c, s)
    q = quarters(m2, 12, 12)
    assert q[0, 0] == AIR
    assert q[1, 1] == DIRT


def test_single_dug_cell_and_grain():
    c, s = grid()
    c[12, 12] = TUNNEL
    m2, _ = E.build(c, s)
    assert is_open(quarters(m2, 12, 12)).sum() >= 2
    c, s = grid(AIR)
    c[12:] = DIRT
    c[11, 10] = SPOIL
    m2, _ = E.build(c, s)
    assert (~is_open(quarters(m2, 10, 11))).sum() >= 2


def random_grid(seed):
    rng = np.random.default_rng(seed)
    c = np.where(rng.random((H, W)) < 0.5, TUNNEL, DIRT).astype(np.uint8)
    c[:3] = AIR
    s = rng.integers(0, 3, (H, W)).astype(np.uint8)
    return c, s


@pytest.mark.parametrize("seed", range(5))
def test_flips_and_materials(seed, monkeypatch):
    monkeypatch.setattr(C, "EDGE_LINE", False)
    c, s = random_grid(seed)
    m2, s2 = E.build(c, s)
    openm = (c == AIR) | (c == TUNNEL)
    for y in range(H):
        for x in range(W):
            q = quarters(m2, x, y)
            qo = is_open(q)
            flipped = qo != openm[y, x]
            assert flipped.sum() <= 2
            nbs = [(int(c[yy, xx]), int(s[yy, xx]))
                   for yy in range(max(0, y - 1), min(H, y + 2))
                   for xx in range(max(0, x - 1), min(W, x + 2)) if (xx, yy) != (x, y)]
            for (r, k) in zip(*np.nonzero(flipped)):
                got = (int(q[r, k]), int(quarters(s2, x, y)[r, k]))
                assert got in nbs
                if qo[r, k]:
                    assert got[0] in (AIR, TUNNEL)
                else:
                    assert got[0] not in (AIR, TUNNEL)
            for (r, k) in zip(*np.nonzero(~flipped)):
                assert q[r, k] == c[y, x] and quarters(s2, x, y)[r, k] == s[y, x]


def test_line_only_on_tunnel(monkeypatch):
    c, s = grid(AIR)
    c[8:] = DIRT
    c[14:18, 4:20] = TUNNEL
    m2, _ = E.build(c, s)
    line = m2 == E.LINE
    assert line.any()
    assert not (line[:16]).any()            # never on the AIR side of the surface
    solid = ~is_open(m2)
    p = np.pad(solid, 1)
    near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    assert (near[line]).all()
    monkeypatch.setattr(C, "EDGE_LINE", False)
    m2, _ = E.build(c, s)
    assert not (m2 == E.LINE).any()


def test_incremental_equals_full():
    w = World(42)
    rng = random.Random(1)
    sy = int(w.surface[30])
    for y in range(sy + 2, sy + 30):
        w.dig(30, y)
    for y in range(sy + 25, sy + 32):
        for x in range(25, 45):
            w.dig(x, y)
    m_old, s_old = E.build(w.cells, w.shade)
    w.dirty.clear()
    cells = [(rng.randrange(C.GRID_W), rng.randrange(C.GRID_H)) for _ in range(37)]
    cells += [(0, C.GRID_H - 1), (C.GRID_W - 1, C.GRID_H - 1), (C.GRID_W - 1, 100)]
    for x, y in cells:
        w.set_cell(x, y, TUNNEL)
    for x in (0, 3, 50, 120, 200, 260, 300, 350, 398, 399):
        w.set_cell(x, int(w.surface[x]) - 1, SPOIL, 1)
    full_m, full_s = E.build(w.cells, w.shade)
    m, s = m_old.copy(), s_old.copy()
    for tx, ty in E.tiles_for(w.dirty):
        x0, y0, x1, y1 = E.tile_box(tx, ty)
        tm, ts = E.build(w.cells, w.shade, x0, y0, x1, y1)
        m[2 * y0:2 * y1, 2 * x0:2 * x1] = tm
        s[2 * y0:2 * y1, 2 * x0:2 * x1] = ts
    assert (m == full_m).all() and (s == full_s).all()


def test_strips_equal_one_piece():
    w = World(7)
    f = B.make_fields(7)
    one = E.build(w.cells, w.shade, fields=f)
    strips = E.build_strips(w.cells, w.shade, f)
    assert all((a == b).all() for a, b in zip(one, strips))
    pre = (np.zeros_like(one[0]), np.zeros_like(one[1]), np.zeros_like(one[2]))
    got = E.build_strips(w.cells, w.shade, f, out=pre)
    assert got[0] is pre[0] and (pre[2] == one[2]).all()
