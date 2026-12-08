"""Food on the surface: seeds, dead insects and honeydew spots that foragers find by touch.

No pygame here. Items are dicts {"kind", "x", "y", "left", "t"} in colony.foods.
"""
from . import config as C
from .ants import walkable
from .nest import fall


def entrance(nest):
    return (nest.x0 + nest.x1) // 2


def loads(kind):
    return C.FOOD_KINDS[kind][0]


def step(col, dt):
    """Count down to the next spawn, spawn under the cap, spoil old items. Spawning waits
    until a nest exists (its entrance is the centre). Returns True when items changed."""
    changed = False
    if col.nest is not None:
        col.food_next -= dt
        if col.food_next <= 0:
            if len(col.foods) < C.FOOD_ITEMS_MAX and spawn(col):
                changed = True
            col.food_next += col.rng.expovariate(1.0 / C.FOOD_EVERY_S)
            if col.food_next <= 0:
                col.food_next = col.rng.expovariate(1.0 / C.FOOD_EVERY_S)
    life = C.FOOD_LIFE_D * C.LIFE_DAY_BASE
    keep = []
    for it in col.foods:
        it["t"] += dt
        if it["t"] > life:
            col.food_expired += 1
            changed = True
        else:
            keep.append(it)
    if len(keep) != len(col.foods):
        col.foods = keep
    return changed


def spawn(col):
    """One item within FOOD_RANGE of the entrance, outside the keep, FOOD_GAP from others,
    resting on the ground on a walkable cell. Returns the item or None."""
    rng, world, nest = col.rng, col.world, col.nest
    names = list(C.FOOD_KINDS)
    kind = rng.choices(names, weights=[C.FOOD_KINDS[k][1] for k in names])[0]
    cx = entrance(nest)
    lo = max(3, cx - C.FOOD_RANGE)
    hi = min(C.GRID_W - 4, cx + C.FOOD_RANGE)
    for _ in range(C.FOOD_TRIES):
        x = rng.randint(lo, hi)
        if nest.keep[0] <= x <= nest.keep[1]:
            continue
        if any(abs(it["x"] - x) < C.FOOD_GAP for it in col.foods):
            continue
        if not world.is_open(x, 0):
            continue
        x, y = fall(world, x, 0)
        if not walkable(world, x, y):
            continue
        it = {"kind": kind, "x": x, "y": y, "left": loads(kind), "t": 0.0}
        col.foods.append(it)
        col.food_spawned += 1
        return it
    return None


def touching(col, x, y):
    for it in col.foods:
        if abs(it["x"] - x) <= C.FOOD_TOUCH and abs(it["y"] - y) <= C.FOOD_TOUCH:
            return it
    return None


def take(col, item):
    """One load off the item (removed at 0); returns what the forager carries."""
    item["left"] -= 1
    if item["left"] <= 0:
        col.foods.remove(item)
    return C.FOOD_KINDS[item["kind"]][2]


def lift(col):
    """Items in a cell turned solid move up; an item over an open cell falls to rest."""
    w = col.world
    changed = False
    for it in col.foods:
        x, y = it["x"], it["y"]
        while y > 0 and w.is_solid(x, y):
            y -= 1
        x, y = fall(w, x, y)
        if y != it["y"]:
            it["y"] = y
            changed = True
    return changed
