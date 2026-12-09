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
    assert wx.shape == (2 * C.GRID_H, 2 * C.GRID_W) and tex.shape == wx.shape
    assert wx.dtype == np.float32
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


def test_paint_factor_scales_every_pixel():
    from modules.antfarm import palette
    from modules.antfarm.render import build_lut, paint
    m = np.full((4, 4), 3, np.uint8)
    s = np.zeros((4, 4), np.uint8)
    f = np.full((4, 4), 100, np.uint8)
    f[0, 0], f[1, 1] = 72, 118
    for light, wet in ((1.0, 0.0), (0.5, 0.0), (1.0, 1.0)):
        lut = build_lut(palette.WORLD, light, wet)
        base = lut[m, s].astype(int)
        out = paint(lut, m, s, f).astype(int)
        assert (out[2, 2] == base[2, 2]).all()
        assert (out[0, 0] <= base[0, 0]).all() and (out[1, 1] >= base[1, 1]).all()
        assert (out[0, 0] < base[0, 0]).any() or not base[0, 0].any()


def test_outline_on_harder_side_and_rim_not_grass():
    c = np.full((24, 24), 3, np.uint8)   # dirt
    c[:, 12:] = STONE
    c[:4] = AIR
    c[4:6, :] = GRASS
    sh = np.ones((24, 24), np.uint8)
    f = B.make_fields(1)
    f = (np.zeros_like(f[0]), np.zeros_like(f[1]), f[2])      # no wobble: straight seam
    m, _, fac = E.build(c, sh, fields=f)
    seam = m[30]                       # a row through dirt | stone
    xs = np.nonzero(seam == STONE)[0].min()
    assert fac[30, xs] == round(C.BLEND_OUTLINE * 100) and fac[30, xs - 1] == 100
    gy, gx = np.nonzero(m == GRASS)
    assert (fac[gy, gx] >= 100).all()


def test_strips_equal_one_piece():
    rng = np.random.default_rng(7)
    whole = B._noise(rng, 5, 3.0, strip=B.PX_H)
    for strip in (1, 7, 64):
        rng = np.random.default_rng(7)
        assert np.array_equal(B._noise(rng, 5, 3.0, strip=strip), whole)
