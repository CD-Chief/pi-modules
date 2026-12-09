"""Fixed per-world fields for blended terrain: two smooth offset fields (pixels) and a
texture variant per pixel, all at 2 px per cell. Built from the world seed, never saved."""
import numpy as np

from . import config as C

PX_H, PX_W = 2 * C.GRID_H, 2 * C.GRID_W
# (scale in px, share of the total); the total offset is 2 * BLEND_WARP px (1 cell = 2 px)
AMP = ((5, 2.2 / 3.0), (2, 0.8 / 3.0))


STRIP = 64        # rows of pixels per piece, so the temporary arrays stay small


def _noise(rng, scale, amp, strip=STRIP):
    """Smooth value noise, float32 (PX_H, PX_W), built in row strips of at most `strip`
    pixels; the result does not depend on the strip height."""
    g = rng.uniform(-1, 1, (PX_H // scale + 2, PX_W // scale + 2)).astype(np.float32)
    xs = np.arange(PX_W) / scale
    x0 = xs.astype(int)
    fx = (xs - x0).astype(np.float32)[None, :]
    amp = np.float32(amp)
    out = np.empty((PX_H, PX_W), np.float32)
    for r0 in range(0, PX_H, strip):
        r1 = min(PX_H, r0 + strip)
        ys = np.arange(r0, r1) / scale
        y0 = ys.astype(int)
        fy = (ys - y0).astype(np.float32)[:, None]
        top, bot = g[y0], g[y0 + 1]
        a, b = top[:, x0], top[:, x0 + 1]
        c, e = bot[:, x0], bot[:, x0 + 1]
        out[r0:r1] = amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + e * fx) * fy)
    return out


def make_fields(seed):
    """(wx, wy, tex): float32 offsets in pixels and uint8 texture variants 0..2."""
    rng = np.random.default_rng(int(seed or 0))
    k = 2.0 * C.BLEND_WARP
    wx = sum(_noise(rng, s, a * k) for s, a in AMP)
    wy = sum(_noise(rng, s, a * k) for s, a in AMP)
    tex = rng.integers(0, 3, (PX_H, PX_W)).astype(np.uint8)
    return wx, wy, tex
