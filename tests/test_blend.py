import numpy as np

from modules.antfarm import blend as B
from modules.antfarm import config as C


def test_same_seed_same_fields():
    a, b = B.make_fields(5), B.make_fields(5)
    assert all((x == y).all() for x, y in zip(a, b))


def test_other_seed_differs():
    a, b = B.make_fields(5), B.make_fields(6)
    assert not (a[0] == b[0]).all() and not (a[2] == b[2]).all()


def test_offsets_within_warp():
    wx, wy, tex = B.make_fields(3)
    assert wx.shape == (480, 800) and tex.shape == (480, 800)
    assert max(abs(wx).max(), abs(wy).max()) <= 2 * C.BLEND_WARP + 1e-6
    assert tex.max() <= 2

from modules.antfarm import edges as E
from modules.antfarm.world import AIR, GRASS, SPOIL, STONE, TUNNEL, World


def _world():
    w = World(42)
    sy = int(w.surface[30])
    for y in range(sy + 2, sy + 30):
        w.dig(30, y)
    return w


def test_open_pixels_match_block3():
    w = _world()
    f = B.make_fields(w.seed)
    m0, s0 = E.build(w.cells, w.shade)
    m, s, fac = E.build(w.cells, w.shade, fields=f)
    op = (m0 == AIR) | (m0 == TUNNEL) | (m0 == E.LINE)
    assert (m[op] == m0[op]).all() and (s[op] == s0[op]).all()
    assert ((m == AIR) | (m == TUNNEL) | (m == E.LINE) == op).all()


def test_solid_pixels_take_near_materials():
    w = _world()
    f = B.make_fields(w.seed)
    m0, _ = E.build(w.cells, w.shade)
    m, _, _ = E.build(w.cells, w.shade, fields=f)
    ys, xs = np.nonzero(m != m0)
    assert len(ys) > 0
    r = int(C.BLEND_WARP) + 1
    for y, x in list(zip(ys, xs))[::37]:
        cy, cx = y // 2, x // 2
        box = w.cells[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1]
        assert m[y, x] in box


def test_incremental_equals_full_blend():
    w = _world()
    f = B.make_fields(w.seed)
    m, s, fac = E.build(w.cells, w.shade, fields=f)
    w.dirty.clear()
    for x, y in ((31, 80), (32, 81), (0, 239), (399, 120), (200, 100), (201, 101)):
        w.set_cell(x, y, TUNNEL)
    w.set_cell(150, int(w.surface[150]) - 1, SPOIL, 1)
    fm, fs, ff = E.build(w.cells, w.shade, fields=f)
    for tx, ty in E.tiles_for(w.dirty):
        x0, y0, x1, y1 = E.tile_box(tx, ty)
        tm, ts, tf = E.build(w.cells, w.shade, x0, y0, x1, y1, fields=f)
        sl = (slice(2 * y0, 2 * y1), slice(2 * x0, 2 * x1))
        m[sl], s[sl], fac[sl] = tm, ts, tf
    assert (m == fm).all() and (s == fs).all() and (fac == ff).all()
