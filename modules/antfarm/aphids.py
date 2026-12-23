"""Aphids on stems (phase 11 block 2). The climbable stems of a world and the clusters on a
few of them come from the world seed (own random stream) and are never saved; only the
honeydew stock of each cluster is. Sizes are frame pixels, 2 per cell. No pygame here.

A stem is one polyline from the base centre up (dy < 0). `x` is the base column, `bx` the
base centre in frame px minus 2 * x, so the base centre is at 2 * x + bx."""
import math
import random

from . import config as C
from . import plants as PL

APHID_MIX = 0xA71D


def _length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def stems(seed):
    """The climbable stems of a world: the tallest blade of every grass clump, and a stem
    (the trunk and highest branch for a sapling) of every shrub. Reads plants only."""
    out = []
    for i, p in enumerate(PL.make(seed)):
        if p["kind"] != "clump":
            continue
        b = p["blades"][0]                       # tallest first
        poly, mid = PL.blade_outline(b, 0, 0)
        pts = [(round(a, 1), round(c, 1)) for a, c in mid] + [(float(b["lean"]), float(-b["h"]))]
        base = 2 * p["x"] + b["dx"]
        out.append({"src": ("clump", i), "x": base // 2, "bx": base - 2 * (base // 2),
                    "pts": pts, "len": _length(pts), "p": p})
    for i, sh in enumerate(PL.shrubs(seed)):
        if sh["form"] == "sapling":
            trunk = sh["stems"][0]["pts"]
            branch = min(sh["stems"][1:], key=lambda s: s["pts"][-1][1])
            k = trunk.index(branch["pts"][0])
            pts = list(trunk[:k + 1]) + list(branch["pts"][1:])
        else:
            pts = max(sh["stems"], key=lambda s: _length(s["pts"]))["pts"]
        pts = [(float(a), float(c)) for a, c in pts]
        out.append({"src": ("shrub", i), "x": sh["x"], "bx": 1, "pts": pts,
                    "len": _length(pts), "p": sh})
    return out


def point(stem, s):
    """Frame px offset (dx, dy) from the base centre at path length s, clamped to the stem."""
    s = max(0.0, min(stem["len"], s))
    pts = stem["pts"]
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= seg and seg > 0:
            t = s / seg
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        s -= seg
    return pts[-1]


def clusters(seed, sts):
    """(clusters, stem_cluster): the aphid clusters, the same for the same seed, and a map
    from stem index to cluster index."""
    rng = random.Random(seed ^ APHID_MIX)
    count = max(1, round(C.APHID_CLUSTERS * C.GRID_W / 1200))
    shrub = [i for i, s in enumerate(sts) if s["src"][0] == "shrub"]
    clump = [i for i, s in enumerate(sts) if s["src"][0] == "clump"]
    want = min(len(shrub), count // 2)
    picked = rng.sample(shrub, want)
    picked += rng.sample(clump, min(len(clump), count - want))
    rest = [i for i in shrub if i not in picked]
    while len(picked) < count and rest:
        picked.append(rest.pop(rng.randrange(len(rest))))
    out, by_stem = [], {}
    for i in picked:
        st = sts[i]
        s0 = st["len"] * rng.uniform(*C.APHID_AT)
        n = rng.randint(*C.APHID_N)
        aphids, s = [], s0 - n
        for k in range(n):
            s += rng.randint(2, 4)
            px, py = point(st, s)
            aphids.append((round(px) + (2 if k % 2 == 0 else 4), round(py)))
        by_stem[i] = len(out)
        out.append({"stem": i, "s": s0, "aphids": aphids})
    return out, by_stem


def shown(world, stem):
    return PL.shown(world, stem["p"]) if stem["src"][0] == "clump" \
        else PL.shrub_shown(world, stem["p"])


def setup(col):
    """Runtime tables of a colony from its world seed (not saved)."""
    seed = getattr(col.world, "seed", 0) or 0
    col.stems = stems(seed)
    col.clusters, col.stem_cluster = clusters(seed, col.stems)
    col.stem_at = {}
    for i, st in enumerate(col.stems):
        col.stem_at.setdefault(st["x"], []).append(i)


def step(col, dt):
    """Clusters make honeydew again, one load per APHID_DEW_S, up to APHID_DEW_MAX."""
    d = col.aphid_dew
    gain = dt / C.APHID_DEW_S
    for i, v in enumerate(d):
        if v < C.APHID_DEW_MAX:
            d[i] = min(float(C.APHID_DEW_MAX), v + gain)
