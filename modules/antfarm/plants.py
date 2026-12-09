"""Plants for the back layer (phase 8 block 2): grass clumps, short tufts, clover and leaf
rosettes. They come from the world seed and are never saved; whether one shows depends on
the world's cells (it needs grass as the top cell under every root column). No pygame here.
Sizes are frame pixels, 2 per cell; a blade's `dx` is from the left edge of the plant's root
column `x` (so its base centre is at frame px 2 * x + dx)."""
import random

from . import config as C
from . import world as W

SEED_MIX = 0x9A57
EDGE_STEPS = 8      # points on each quadratic edge


def _slots(rng, count):
    """count columns, one random column in each of count equal slots across the world."""
    lo, hi = C.PLANT_EDGE + 24, C.GRID_W - C.PLANT_EDGE - 24
    width = (hi - lo) / count
    return [int(lo + (i + rng.random()) * width) for i in range(count)]


def _count(per_400):
    return max(1, round(C.GRID_W * per_400 / 400))


def _roots(x, left_px, right_px):
    """Root columns (x0, x1) for a plant at column x whose base spans px offsets from the
    left edge of column x."""
    return (x + int(left_px // 2), x + int((right_px - 1) // 2))


def _clump(rng, x):
    n = rng.randint(*C.PLANT_CLUMP_BLADES)
    blades = []
    for i in range(n):
        h = rng.randint(2 * C.PLANT_BLADE_H[0], 2 * C.PLANT_BLADE_H[1])
        w = rng.randint(2 * C.PLANT_BLADE_W[0], 2 * C.PLANT_BLADE_W[1])
        dx = int(((i - (n - 1) / 2) * 10 * (0.6 + rng.random() * 0.6)) + 1)
        lean = int((rng.random() - 0.5) * h * 0.45)
        blades.append({"dx": dx, "w": w, "h": h, "lean": lean, "shade": rng.randint(0, 3)})
    blades.sort(key=lambda b: -b["h"])       # tallest first: drawn behind
    left = min(b["dx"] - b["w"] / 2 for b in blades)
    right = max(b["dx"] + b["w"] / 2 for b in blades)
    return {"kind": "clump", "x": x, "roots": _roots(x, left, right), "blades": blades}


def _tuft(rng, x):
    n = rng.randint(3, 6)
    blades = []
    for i in range(n):
        h = rng.randint(2 * C.PLANT_TUFT_H[0], 2 * C.PLANT_TUFT_H[1])
        blades.append({"dx": int((i - n / 2) * 3) + 1, "w": 2, "h": h,
                       "lean": int((rng.random() - 0.5) * h * 0.5),
                       "shade": rng.randint(0, 3)})
    blades.sort(key=lambda b: -b["h"])
    left = min(b["dx"] - 1 for b in blades)
    right = max(b["dx"] + 1 for b in blades)
    return {"kind": "tuft", "x": x, "roots": _roots(x, left, right), "blades": blades}


def _clover(rng, x):
    """Three stems from one base, each ending in three round leaflets (radius r)."""
    stems = [{"dx": (i - 1) * 28, "h": rng.randint(32, 56)} for i in range(3)]
    return {"kind": "clover", "x": x, "roots": (x - 1, x + 1), "r": 10, "stems": stems}


def _rosette(rng, x):
    """Flat leaves lying out from a base: (side -1 or 1, length px, rise px)."""
    leaves = [{"side": s, "len": rng.randint(24, 40), "rise": rng.randint(2, 8)}
              for s in (-1, 1, -1, 1)]
    return {"kind": "rosette", "x": x, "roots": (x - 1, x + 1), "leaves": leaves}


def make(seed):
    """The plants of a world: a list of dicts, the same for the same seed."""
    rng = random.Random(seed ^ SEED_MIX)
    out = []
    for x in _slots(rng, _count(C.PLANT_CLUMPS_PER_400)):
        out.append(_clump(rng, x))
    for x in _slots(rng, _count(C.PLANT_TUFTS_PER_400)):
        out.append(_tuft(rng, x))
    for x in _slots(rng, _count(C.PLANT_LOW_PER_400)):
        out.append(_clover(rng, x) if rng.random() < 0.5 else _rosette(rng, x))
    return out


def _bezier(p0, c, p1, steps, start=0):
    pts = []
    for k in range(start, steps + start):
        t = k / steps
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0],
                    u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1]))
    return pts


def blade_outline(b, x0, y0):
    """(polygon, midrib) of a blade in frame px, from its base centre (x0, y0): the polygon
    runs up the left edge (8 points from the base corner), the tip, then down the right edge
    (8 points ending at the base corner); it closes by itself. The midrib is a polyline of
    8 points from the base centre toward the tip."""
    w, h = b["w"], b["h"]
    tip = (x0 + b["lean"], y0 - h)
    cx, cy = x0 + b["lean"] * 0.25, y0 - h * 0.55
    left = _bezier((x0 - w / 2, y0), (cx - w * 0.45, cy), tip, EDGE_STEPS)
    right = _bezier(tip, (cx + w * 0.45, cy), (x0 + w / 2, y0), EDGE_STEPS, start=1)
    mid = _bezier((x0, y0), (cx, cy), tip, EDGE_STEPS)
    return left + [tip] + right, mid


def shown(world, p):
    """True while the top cell of every root column is grass."""
    x0, x1 = p["roots"]
    surface, cells = world.surface, world.cells
    for x in range(x0, x1 + 1):
        if int(cells[surface[x], x]) != W.GRASS:
            return False
    return True
