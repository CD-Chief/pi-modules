"""Fixed per-world fields for blended terrain: two smooth offset fields (pixels) and a
texture variant per pixel, all at 2 px per cell. Built from the world seed, never saved."""
import numpy as np

from . import config as C

PX_H, PX_W = 2 * C.GRID_H, 2 * C.GRID_W
# (scale in px, share of the total); the total offset is 2 * BLEND_WARP px (1 cell = 2 px)
AMP = ((5, 2.2 / 3.0), (2, 0.8 / 3.0))


def _noise(rng, scale, amp):
    g = rng.uniform(-1, 1, (PX_H // scale + 2, PX_W // scale + 2))
    ys = np.arange(PX_H) / scale
    xs = np.arange(PX_W) / scale
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    a, b = g[y0][:, x0], g[y0][:, x0 + 1]
    c, e = g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
    return amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + e * fx) * fy)


def make_fields(seed):
    """(wx, wy, tex): float32 offsets in pixels and uint8 texture variants 0..2."""
    rng = np.random.default_rng(int(seed or 0))
    k = 2.0 * C.BLEND_WARP
    wx = sum(_noise(rng, s, a * k) for s, a in AMP).astype(np.float32)
    wy = sum(_noise(rng, s, a * k) for s, a in AMP).astype(np.float32)
    tex = rng.integers(0, 3, (PX_H, PX_W)).astype(np.uint8)
    return wx, wy, tex
