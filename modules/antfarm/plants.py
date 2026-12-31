"""Plants for the back layer (phase 8 block 2): grass clumps, short tufts, clover and leaf
rosettes. They come from the world seed and are never saved; whether one shows depends on
the world's cells (it needs grass as the top cell under every root column). No pygame here.
Sizes are frame pixels, 2 per cell; a blade's `dx` is from the left edge of the plant's root
column `x` (so its base centre is at frame px 2 * x + dx)."""
import math
import random

from . import config as C
from . import world as W

SEED_MIX = 0x9A57
SHRUB_MIX = 0x5B3D   # shrubs use their own stream, so the grass of a seed stays the same
FLOWER_MIX = 0x3F10   # and so do the spring flowers
SNOW_MIX = 0x5709     # snow depth
FALLEN_MIX = 0x1EAF   # lying autumn leaves
SHRUB_TRIES = 40
SHRUB_FORMS = ("bush", "sapling", "twigs")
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


def flowers(seed):
    """Spring flowers of a world, the same for the same seed; their own random stream. One
    per equal slot across the world: column, stalk length (frame px), colour (0 white,
    1 yellow)."""
    rng = random.Random(seed ^ FLOWER_MIX)
    lo, hi = C.PLANT_EDGE + 4, C.GRID_W - C.PLANT_EDGE - 4
    count = _count(C.FLOWERS_PER_400)
    width = (hi - lo) / count
    return [{"x": int(lo + (i + rng.random()) * width), "h": rng.randint(*C.FLOWER_H),
             "c": 0 if rng.random() < C.FLOWER_WHITE else 1} for i in range(count)]


def snow(seed):
    """Snow depth in frame px per column, a slow random walk from its own stream."""
    rng = random.Random(seed ^ SNOW_MIX)
    lo, hi = C.SNOW_PX
    d, out = (lo + hi) // 2, []
    for _ in range(C.GRID_W):
        if rng.random() < C.SNOW_STEP_P:
            d = max(lo, min(hi, d + rng.choice((-1, 1))))
        out.append(d)
    return out


def fallen(seed):
    """Lying autumn leaves, the same for the same seed; their own random stream. One per equal
    slot across the world: column and colour (0 to 3)."""
    rng = random.Random(seed ^ FALLEN_MIX)
    lo, hi = C.PLANT_EDGE + 4, C.GRID_W - C.PLANT_EDGE - 4
    count = _count(C.FALLEN_PER_400)
    width = (hi - lo) / count
    return [{"x": int(lo + (i + rng.random()) * width), "c": rng.randrange(4)}
            for i in range(count)]


def fallen_shown(world, f):
    """True while the surface cells of the leaf's three columns are solid."""
    return all(world.is_solid(x, int(world.surface[x])) for x in range(f["x"], f["x"] + 3))


def flower_shown(world, f):
    """True while the top cell of the flower's column is grass."""
    x = f["x"]
    return int(world.cells[world.surface[x], x]) == W.GRASS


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


def _shade(rng):
    return rng.randint(0, 2)


def _blob_leaves(rng, n, rx, cy, ry, rmin, rmax, h, reach):
    """n leaves packed in an ellipse (centre height cy up, semi-axes rx, ry), the first at the
    apex so the shrub's top is h. Every leaf stays inside +-reach and up to h."""
    out = [(0, -(h - rmax), rmax, _shade(rng))]
    while len(out) < n:
        r = rng.randint(rmin, rmax)
        a = rng.random() * 6.2832
        d = rng.random() ** 0.5
        dx = int(d * (rx - r) * math.cos(a))
        dy = -int(cy + d * (ry - r) * math.sin(a))
        if abs(dx) + r > reach or -dy + r > h or dy + r > 0:
            continue
        out.append((dx, dy, r, _shade(rng)))
    return out


def _bush(rng, x):
    h = rng.randint(*C.SHRUB_BUSH_H)
    reach = int(h * (0.6 + rng.random() * 0.15))
    stems = []
    n = rng.randint(8, 12)
    for i in range(n):
        t = (i + 0.5) / n * 2 - 1                # -1 .. 1 across the fan
        tx, ty = int(t * reach * 0.7), -int(h * (0.55 + 0.2 * (1 - abs(t))))
        stems.append({"pts": [(0, 0), (int(tx * 0.4), int(ty * 0.5)), (tx, ty)], "w": 2})
    leaves = _blob_leaves(rng, rng.randint(70, 110), reach, h * 0.62, h * 0.38, 4, 6, h, reach)
    return {"form": "bush", "h": h, "reach": reach, "stems": stems, "leaves": leaves}


def _sapling(rng, x):
    h = rng.randint(*C.SHRUB_SAPLING_H)
    reach = int(h * (0.4 + rng.random() * 0.1))
    bend = rng.randint(-8, 8)
    top = h - 12
    trunk = [(0, 0), (bend // 2, -top // 3), (bend, -2 * top // 3), (bend // 2, -top)]
    stems = [{"pts": trunk, "w": rng.randint(4, 6)}]
    leaves = _blob_leaves(rng, rng.randint(25, 40), reach * 0.6, h - 0.2 * h, 0.2 * h, 4, 6, h,
                          reach)
    for side in (-1, 1, rng.choice((-1, 1))):
        k = rng.randint(2, 3)                     # trunk point the branch leaves from
        bx, by = trunk[k]
        ex = side * int(reach * (0.6 + 0.3 * rng.random()))
        ey = by - rng.randint(20, 40)
        ey = max(ey, -(h - 10))
        stems.append({"pts": [(bx, by), ((bx + ex) // 2, by - 8), (ex, ey)], "w": 2})
        for _ in range(rng.randint(25, 40)):
            r = rng.randint(4, 6)
            dx = ex + rng.randint(-18, 18)
            dy = ey + rng.randint(-14, 8)
            if abs(dx) + r > reach or -dy + r > h or dy + r > 0:
                continue
            leaves.append((dx, dy, r, _shade(rng)))
    return {"form": "sapling", "h": h, "reach": reach, "stems": stems, "leaves": leaves}


def _twigs(rng, x):
    h = rng.randint(*C.SHRUB_TWIGS_H)
    reach = int(h * (0.75 + rng.random() * 0.15))
    stems, leaves = [], []
    n = rng.randint(14, 20)
    for i in range(n):
        t = (i + 0.5) / n * 2 - 1
        ang = t * 1.2                              # lean from vertical, radians
        ln = int(h * (0.7 + 0.3 * rng.random()))
        tx = int(math.sin(ang) * ln * 1.1)
        ty = -int(math.cos(ang) * ln)
        tx = max(-reach + 5, min(reach - 5, tx))
        stems.append({"pts": [(0, 0), (tx // 2 + rng.randint(-4, 4), ty // 2), (tx, ty)],
                      "w": rng.randint(1, 2)})
        for _ in range(rng.randint(4, 7)):
            f = 0.35 + 0.65 * rng.random()
            r = rng.randint(3, 4)
            leaves.append((int(tx * f) + rng.randint(-3, 3), int(ty * f) + rng.randint(-3, 3),
                           r, _shade(rng)))
    leaves.append((0, -(h - 4), 4, _shade(rng)))      # the apex sets h
    leaves = [(dx, max(dy, -(h - 4)), r, s) for dx, dy, r, s in leaves]
    leaves = [(max(-reach + r, min(reach - r, dx)), dy, r, s) for dx, dy, r, s in leaves]
    return {"form": "twigs", "h": h, "reach": reach, "stems": stems, "leaves": leaves}


def _root_lines(rng):
    depth = rng.randint(*C.SHRUB_ROOT_DEPTH)
    spread = rng.randint(*C.SHRUB_ROOT_SPREAD)
    n = rng.randint(*C.SHRUB_ROOTS)
    lines = []
    for i in range(n):
        t = (i + 0.5) / n * 2 - 1
        pts_n = rng.randint(4, 6)
        tx = int(t * spread)
        ty = depth if i == n // 2 else int(depth * (1 - 0.5 * abs(t)) * (0.8 + 0.2 * rng.random()))
        pts = [(int(tx * k / (pts_n - 1) * (0.7 + 0.3 * k / (pts_n - 1))) + rng.randint(-3, 3) * (k > 0),
                int(ty * (k / (pts_n - 1)) ** 0.8)) for k in range(pts_n)]
        pts[0] = (0, 0)
        ws = [max(1, 3 - (3 * k) // (pts_n - 1)) for k in range(pts_n - 1)]
        lines.append({"pts": pts, "w": ws})
        if rng.random() < 0.5:
            k = rng.randint(1, pts_n - 2)
            bx, by = pts[k]
            sx = bx + (1 if t >= 0 else -1) * rng.randint(10, 25)
            sy = min(depth, by + rng.randint(8, 20))
            sx = max(-spread, min(spread, sx))
            lines.append({"pts": [(bx, by), (sx, sy)], "w": [1]})
    return lines


def _root_box(lines):
    xs = [p[0] for ln in lines for p in ln["pts"]]
    ys = [p[1] for ln in lines for p in ln["pts"]]
    return (min(xs) - 2, 0, max(xs) + 2, max(ys) + 2)


def _shrub_cols(rng, count):
    """count base columns at least SHRUB_GAP apart and clear of the sides; fewer if the
    tries run out (never loops forever)."""
    lo, hi = C.PLANT_EDGE + 40, C.GRID_W - C.PLANT_EDGE - 40
    xs = []
    for _ in range(SHRUB_TRIES):
        xs = []
        slots = _slots_in(rng, count, lo, hi)
        for x in slots:
            if all(abs(x - o) >= C.SHRUB_GAP for o in xs):
                xs.append(x)
        if len(xs) == count:
            return xs
    return xs


def _slots_in(rng, count, lo, hi):
    width = (hi - lo) / count
    return [int(lo + (i + rng.random()) * width) for i in range(count)]


def shrubs(seed):
    """The shrubs of a world, the same for the same seed; their own random stream."""
    rng = random.Random(seed ^ SHRUB_MIX)
    count = _count(C.SHRUBS_PER_400)
    xs = _shrub_cols(rng, count)
    forms = []
    while len(forms) < len(xs):
        order = list(SHRUB_FORMS)
        rng.shuffle(order)
        forms += order
    gen = {"bush": _bush, "sapling": _sapling, "twigs": _twigs}
    out = []
    for x, f in zip(xs, forms):
        d = gen[f](rng, x)
        lines = _root_lines(rng)
        d.update({"kind": "shrub", "x": x, "roots": (x - 1, x + 1), "root_lines": lines,
                  "root_box": _root_box(lines)})
        out.append(d)
    return out


def shrub_shown(world, s):
    """True while the top cell of the shrub's base column is solid ground."""
    x = s["x"]
    return int(world.cells[world.surface[x], x]) in (W.GRASS, W.TOPSOIL, W.DIRT, W.CLAY, W.SPOIL)
