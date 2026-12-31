"""Puddles in the dips after rain and dew on the grass (phase 17 block 1). Nothing is saved,
nothing draws from col.rng. No pygame here."""
import math
import random

from . import config as C
from . import plants as PL


def init(col):
    """Runtime state of a colony (nothing is saved)."""
    col.puddles = []              # dips (first, last column) that can hold water now
    col.puddle_step = 0
    col.dew_step = 0
    col.dew_list = dew_spots(getattr(col.world, "seed", 0) or 0)
    col.water_at = set()          # columns where an ant on the ground finds water
    col.sips = 0
    col.sip_t = 0.0
    col.water_wait = 0.0          # sim s until the next look
    col.dips_key = None
    col.water_key = None


def _flat_runs(surface, lo, hi):
    """Flat runs of lo to hi columns with higher ground on both sides: (first, last)."""
    out, x, n = [], 1, len(surface)
    while x < n:
        a = x
        while x + 1 < n and surface[x + 1] == surface[a]:
            x += 1
        if x < n - 1 and surface[a - 1] < surface[a] and surface[x + 1] < surface[a] \
                and lo <= x - a + 1 <= hi:
            out.append((a, x))
        x += 1
    return out


def pools(world, nest, items):
    """The dips that can hold water: (first, last) column."""
    surface = [int(v) for v in world.surface]
    waste = {}
    for it in items:
        if it["kind"] in C.REFUSE and it["y"] < surface[it["x"]]:
            waste[it["x"]] = waste.get(it["x"], 0) + 1
    out = []
    for a, b in _flat_runs(surface, *C.PUDDLE_W):
        if nest is not None and any(nest.in_keep(x) for x in range(a - 3, b + 4)):
            continue
        if not all(world.is_solid(x, surface[x]) and world.is_solid(x, surface[x] + 1)
                   for x in range(a, b + 1)):
            continue
        if sum(waste.get(x, 0) for x in range(a, b + 1)) >= C.PUDDLE_WASTE:
            continue
        out.append((a, b))
    return out


def blade_x(plant, blade, px):
    """Frame px x of the blade's midrib px up from its base."""
    b = plant["blades"][blade]
    _, mid = PL.blade_outline(b, 2 * plant["x"] + b["dx"], 0)
    for (x0, y0), (x1, y1) in zip(mid, mid[1:]):
        if -y1 >= px:
            t = (px + y0) / (y0 - y1) if y0 != y1 else 0.0
            return x0 + (x1 - x0) * t
    return mid[-1][0]


def dew_spots(seed):
    """Where drops hang, the same for the same seed and in a shuffled order: dicts of plant
    and blade index, height px up the blade, column under the drop, and low (ants reach it)."""
    rng = random.Random(seed ^ C.DEW_MIX)
    plants = PL.make(seed)
    out = []

    def add(i, j, px, low):
        col = int(blade_x(plants[i], j, px) // 2)
        out.append({"plant": i, "blade": j, "px": px, "col": max(0, min(C.GRID_W - 1, col)),
                    "low": low})

    for i, p in enumerate(plants):
        blades = p.get("blades", ())
        if p["kind"] == "tuft":
            if rng.random() < C.DEW_LOW_P:
                px = rng.randint(*C.DEW_LOW_PX)
                add(i, rng.randrange(len(blades)), px, True)
            elif rng.random() < 0.5:
                j = rng.randrange(len(blades))
                add(i, j, int(rng.uniform(0.6, 0.95) * blades[j]["h"]), False)
        else:
            for j, b in enumerate(blades):
                if rng.random() < 0.8:
                    for _ in range(3):
                        add(i, j, int(rng.uniform(0.05, 0.9) * b["h"]), False)
    rng.shuffle(out)
    return out


def level(wet):
    """0 (dry) to PUDDLE_STEPS (full) for the soil wetness."""
    k = (wet - C.PUDDLE_FROM) / (C.PUDDLE_FULL - C.PUDDLE_FROM)
    return max(0, min(C.PUDDLE_STEPS, math.ceil(k * C.PUDDLE_STEPS - 1e-9)))


def span(pool, step):
    """The columns (first, last) still wet at a step, shrinking evenly to the middle."""
    a, b = pool
    n = b - a + 1
    w = min(n, max(2, round(n * step / C.PUDDLE_STEPS)))
    x0 = a + (n - w) // 2
    return x0, x0 + w - 1


def dew_shown(col):
    """The drops hanging now: the first share of the list by dew_step."""
    return col.dew_list[:len(col.dew_list) * col.dew_step // C.DEW_STEPS]


def step(col, dt):
    """Once a sim second: the puddle and dew steps, the dips and water_at."""
    col.sip_t = max(0.0, col.sip_t - dt)
    col.water_wait -= dt
    if col.water_wait > 0.0:
        return
    col.water_wait = 1.0
    winter = getattr(col, "winter", False)
    col.puddle_step = 0 if winter else level(col.wx["wet"])
    col.dew_step = 0 if winter else max(0, min(C.DEW_STEPS, round(col.wx["dew"] * C.DEW_STEPS)))
    w, nest = col.world, col.nest
    if col.puddle_step > 0:
        keeps = None
        if nest is not None:
            b = nest.burrow()
            keeps = (tuple(nest.keep), tuple(tuple(e["keep"]) for e in nest.exits),
                     None if b is None else tuple(b["keep"]))
        key = (w.surface_rev, col.refuse_rev, keeps)
        if key != col.dips_key:
            col.dips_key = key
            col.puddles = pools(w, nest, col.items)
    else:
        col.puddles, col.dips_key = [], None
    key = (col.puddle_step, col.dew_step, tuple(col.puddles), w.surface_rev)
    if key == col.water_key:
        return
    col.water_key = key
    wet = set()
    for p in col.puddles:
        x0, x1 = span(p, col.puddle_step)
        wet.update(range(x0, x1 + 1))
    if col.dew_step:
        plants = PL.make(w.seed)
        wet.update(d["col"] for d in dew_shown(col)
                   if d["low"] and PL.shown(w, plants[d["plant"]]))
    col.water_at = wet


def sip(a, col):
    """Start a drink: longer the thirstier. No random draw."""
    a.sip = C.SIP_S[0] + (C.SIP_S[1] - C.SIP_S[0]) * a.thirst
    a.thirst = 0.0
    a.frame = 0
    col.sips += 1
    if col.sip_t <= 0.0:
        col.sip_t = C.SIP_EVENT_S
        col.events.emit("drink", a.x, a.y, a)


def drink(a, col):
    """A thirsty ant at water on the ground starts to drink, unless another drinks within
    SIP_GAP columns, so they spread along the edge. True when it starts."""
    surface = col.world.surface
    if a.carrying is not None or a.thirst < C.DRINK_AT or a.x not in col.water_at \
            or a.normal != (0, -1) or a.y != surface[a.x] - 1:
        return False
    for b in col.workers:
        if b is not a and b.sip > 0 and abs(b.x - a.x) <= C.SIP_GAP and b.climb <= 0 \
                and b.y < surface[b.x]:
            return False
    sip(a, col)
    return True
