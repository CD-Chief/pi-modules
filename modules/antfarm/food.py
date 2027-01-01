"""Food on the surface: seeds, dead insects and honeydew spots that foragers find by touch.

No pygame here. Items are dicts {"kind", "x", "y", "left", "t"} in colony.foods.
"""
import math

from . import config as C
from .brood import chamber_top, pile_floor
from .ants import walkable
from .nest import fall


def entrance(nest):
    return (nest.x0 + nest.x1) // 2


def loads(kind):
    big = C.BIG_PREY.get(kind)
    return big[0] if big else C.FOOD_KINDS[kind][0]


def span(it):
    """(first, last) column of an item: its x, or what is left of a big prey's body, from the
    tail towards the head."""
    big = C.BIG_PREY.get(it["kind"])
    if big is None:
        return it["x"], it["x"]
    n, half = big[0], big[1]
    length = max(1, round((2 * half + 1) * it["left"] / n))
    tail = it["x"] - it["dir"] * half
    head = tail + it["dir"] * (length - 1)
    lo, hi = sorted((tail, head))
    return max(0, lo), min(C.GRID_W - 1, hi)


def _columns(it):
    """Every column of an item's full length (the index keys)."""
    big = C.BIG_PREY.get(it["kind"])
    half = big[1] if big else 0
    return range(max(0, it["x"] - half), min(C.GRID_W - 1, it["x"] + half) + 1)


def _near(it, x):
    """Whether column x is closer than FOOD_GAP to the item."""
    lo, hi = span(it)
    return max(lo - x, x - hi, 0) < C.FOOD_GAP


def step(col, dt):
    """Count down to the next spawn, spawn under the cap, spoil old items. Spawning waits
    until a nest exists (its entrance is the centre). Returns True when items changed."""
    changed = False
    if col.nest is not None and not getattr(col, "winter", False):   # no spawns in winter
        col.food_next -= dt
        if col.food_next <= 0:
            spawned = sum(1 for it in col.foods
                          if not it.get("dropped") and it["kind"] not in C.BIG_PREY)
            if spawned < C.FOOD_ITEMS_MAX and spawn(col):
                changed = True
            col.food_next += col.rng.expovariate(1.0 / C.FOOD_EVERY_S)
            if col.food_next <= 0:
                col.food_next = col.rng.expovariate(1.0 / C.FOOD_EVERY_S)
    life = C.FOOD_LIFE_D * C.LIFE_DAY_BASE
    old = 0
    for it in col.foods:
        t = it["t"] = it["t"] + dt
        if t > life:
            old += 1
    if old:
        col.food_expired += old
        changed = True
        col.foods = [it for it in col.foods if it["t"] <= life]
        reindex(col)
    return changed


def reindex(col):
    """Rebuild col.food_at, {x: [items]}, from col.foods. Runtime only, never saved."""
    at = {}
    for it in col.foods:
        for x in _columns(it):
            at.setdefault(x, []).append(it)
    col.food_at = at
    col.food_key = (id(col.foods), len(col.foods))
    col.food_rest = None


def _index_add(col, it):
    if getattr(col, "food_key", None) != (id(col.foods), len(col.foods) - 1):
        reindex(col)
        return
    for x in _columns(it):
        col.food_at.setdefault(x, []).append(it)
    col.food_key = (id(col.foods), len(col.foods))
    col.food_rest = None


def _kind(rng):
    names = list(C.FOOD_KINDS)
    return rng.choices(names, weights=[C.FOOD_KINDS[k][1] for k in names])[0]


def _outside_keep(nest, x):
    """The nearest column outside every keep, stepping outward both ways (right first on a
    tie, as the founding rule did); -1 when none is in range."""
    for d in range(1, C.GRID_W):
        for cx in (x + d, x - d):
            if 0 <= cx < C.GRID_W and not nest.in_keep(cx):
                return cx
    return -1


def drop(col, x, y):
    """A tap at cell (x, y): one item dropped on the surface of column x when the tap is in
    the sky or at most FOOD_TAP_BELOW cells under the surface. A column in the nest's keep
    moves to the nearest column outside it; nothing within FOOD_GAP of an item, nothing past
    FOOD_DROP_MAX dropped items. Returns the item or None."""
    world, nest = col.world, col.nest
    if nest is None or not 0 <= x < C.GRID_W:
        return None
    if y >= world.surface[x] + C.FOOD_TAP_BELOW:
        return None
    if nest.in_keep(x):
        x = _outside_keep(nest, x)
    if not 0 <= x < C.GRID_W:
        return None
    if sum(1 for it in col.foods if it.get("dropped")) >= C.FOOD_DROP_MAX:
        return None
    if any(_near(it, x) for it in col.foods):
        return None
    if not world.is_open(x, 0):
        return None
    x, y = fall(world, x, 0)
    if not walkable(world, x, y):
        return None
    kind = _kind(col.rng)
    it = {"kind": kind, "x": x, "y": y, "left": loads(kind), "t": 0.0, "dropped": True}
    col.foods.append(it)
    _index_add(col, it)
    col.food_dropped += 1
    col.version += 1
    col.events.emit("drop", x, y)
    return it


def spawn(col):
    """One item anywhere on the surface (x 3 to GRID_W - 4), outside the keep, FOOD_GAP from
    others, resting on the ground on a walkable cell. Returns the item or None."""
    rng, world, nest = col.rng, col.world, col.nest
    kind = _kind(rng)
    lo, hi = 3, C.GRID_W - 4
    for _ in range(C.FOOD_TRIES):
        x = rng.randint(lo, hi)
        if nest.in_keep(x):
            continue
        if any(_near(it, x) for it in col.foods):
            continue
        if not world.is_open(x, 0):
            continue
        x, y = fall(world, x, 0)
        if not walkable(world, x, y):
            continue
        it = {"kind": kind, "x": x, "y": y, "left": loads(kind), "t": 0.0}
        col.foods.append(it)
        _index_add(col, it)
        col.food_spawned += 1
        return it
    return None


def lay_prey(col, kind, x, direction):
    """A dead big prey with its middle at column x, facing direction: a full food item."""
    it = {"kind": kind, "x": x, "y": int(col.world.surface[x]) - 1, "left": loads(kind),
          "t": 0.0, "dir": direction}
    col.foods.append(it)
    _index_add(col, it)
    return it


def touching(col, x, y):
    """The item within FOOD_TOUCH of (x, y), looked up in the column index. The index is
    rebuilt when col.foods was replaced or resized outside this module (tests, loads)."""
    if getattr(col, "food_key", None) != (id(col.foods), len(col.foods)):
        reindex(col)
    at = col.food_at
    full = getattr(col, "full_s", 0.0) > 0
    for cx in range(x - C.FOOD_TOUCH, x + C.FOOD_TOUCH + 1):
        for it in at.get(cx, ()):
            if full and it["kind"] in ("seed", "insect"):
                continue                      # no place at home: left where it lies
            if it["kind"] in C.BIG_PREY:
                lo, hi = span(it)
                if (lo - C.FOOD_TOUCH <= x <= hi + C.FOOD_TOUCH and 0 <= x < C.GRID_W
                        and abs(int(col.world.surface[x]) - 1 - y) <= C.FOOD_TOUCH):
                    return it
            elif abs(it["y"] - y) <= C.FOOD_TOUCH:
                return it
    return None


def take(col, item):
    """One load off the item (removed at 0); returns what the forager carries."""
    item["left"] -= 1
    big = item["kind"] in C.BIG_PREY
    if item["left"] <= 0 and big:
        col.foods.remove(item)
        reindex(col)
    elif item["left"] <= 0:
        col.foods.remove(item)
        lst = col.food_at.get(item["x"]) if hasattr(col, "food_at") else None
        if lst is not None and item in lst:
            lst.remove(item)
            if not lst:
                del col.food_at[item["x"]]
            col.food_key = (id(col.foods), len(col.foods))
        else:
            reindex(col)
    return "prey" if big else C.FOOD_KINDS[item["kind"]][2]


def lift(col):
    """Items in a cell turned solid move up; an item over an open cell falls to rest. Looks
    again only when a cell changed (world.version) or the list of items did."""
    w, foods = col.world, col.foods
    seen = getattr(col, "food_rest", None)
    if seen is not None and seen[0] is foods and seen[1] == len(foods) and seen[2] == w.version:
        return False
    changed = False
    for it in foods:
        x, y = it["x"], it["y"]
        while y > 0 and w.is_solid(x, y):
            y -= 1
        x, y = fall(w, x, y)
        if y != it["y"]:
            it["y"] = y
            changed = True
    if changed:
        reindex(col)
    col.food_rest = (foods, len(foods), w.version)
    return changed


STORE_W = {"S": 4, "H": 3, "P": 3}      # pellet widths in px (seed, honeydew drop, prey bit)
STORE_H = 2
STORE_HT = {"S": 2, "H": 2, "P": 3}     # pellet heights in px


def store_count(food, cap=C.STORE_PELLETS):
    """Pellets in the heap: ceil(cap * food / FOOD_MAX), 0 only at food 0."""
    if food <= 0:
        return 0
    return max(0, min(cap, math.ceil(cap * food / C.FOOD_MAX)))


def store_view(col):
    """(pellet count, pantry index) of the store heap: the pantry heap once it is finished."""
    i = col.pantry() if col.nest is not None else 0
    b = col.traits["pantry_base"]
    return store_count(col.food, b * (b + 1) // 2 if i else C.STORE_PELLETS), i


def _pantry_layout(nest, n, i, pb=None):
    """The pantry heap: a pyramid centred on the middle of the longest flat run of the
    floor (nearest the floor's mean x on a tie). The rooms are ragged, so the base holds as
    many pellets as the run fits (at most PANTRY_ROWS[0]) and each row above is one
    narrower, capped by PANTRY_ROWS."""
    floor = nest.rooms[i - 1]["floor"]
    mx = sum(c[0] for c in floor) / len(floor)
    by_row = {}
    for x, y in floor:
        by_row.setdefault(y, set()).add(x)
    best = None
    for y, xs in by_row.items():
        for x in xs:
            if x - 1 in xs:
                continue
            hi = x
            while hi + 1 in xs:
                hi += 1
            key = (hi - x, -abs((x + hi) / 2 - mx), -y)
            if best is None or key > best[0]:
                best = (key, y, x, hi)
    _, y, lo, hi = best
    centre = lo + hi + 1                  # twice the run's middle, in px (2 px a cell)
    base = max(1, min(pb or C.PANTRY_ROWS[0], (2 * (hi - lo + 1) - STORE_W["S"]) // C.STORE_STEP + 1))
    limit = 2 * chamber_top(nest, i)
    bottom = 2 * y + 2
    out = []
    k = 0
    for r, cap in enumerate(C.PANTRY_ROWS):
        per = min(cap, base - r)
        top = bottom - STORE_H - STORE_H * r
        if per < 1 or top < limit:
            break
        span = (per - 1) * C.STORE_STEP
        for j in range(per):
            if k >= n:
                return out
            kind = C.PANTRY_PATTERN[k % len(C.PANTRY_PATTERN)]
            left = centre - span // 2 + j * C.STORE_STEP - STORE_W[kind] // 2
            k += 1
            if left < 2 * lo or left + STORE_W[kind] > 2 * hi + 2:
                continue
            out.append((kind, left, top - (STORE_HT[kind] - STORE_H)))
    return out


def store_layout(nest, n, i=0, pb=None):
    """[(kind, left, top)] in screen pixels for n pellets: rows of STORE_ROWS from the near
    end of the founding chamber floor (the end opposite the brood pile), bottom row first.
    Rows that do not fit the floor or the chamber are cut, from the top. i a finished
    pantry: its own pyramid heap instead."""
    if i:
        return _pantry_layout(nest, n, i, pb)
    floor, side = pile_floor(nest, 0)
    nx, ny = min(floor, key=lambda c: c[0] * side)
    xs = [c[0] for c in floor]
    max_w = 2 * (max(xs) - min(xs) + 1)
    limit = 2 * chamber_top(nest, 0)
    bottom = 2 * ny + 2
    out = []
    i = 0
    for r, per in enumerate(C.STORE_ROWS):
        top = bottom - STORE_H - 2 * r
        if top < limit:
            break
        for j in range(per):
            if i >= n:
                return out
            kind = C.STORE_PATTERN[i % len(C.STORE_PATTERN)]
            w = STORE_W[kind]
            off = C.STORE_IN + r * (C.STORE_STEP // 2) + j * C.STORE_STEP
            if off + w > max_w:
                break
            left = 2 * nx + off if side > 0 else 2 * nx + 1 - (off + w - 1)
            out.append((kind, left, top))
            i += 1
    return out
