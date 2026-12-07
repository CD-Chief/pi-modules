"""Brood lifecycle: eggs, larvae, pupae (no pygame). Items are plain dicts."""
from . import config as C

STAGES = ("egg", "larva", "pupa")


def new_egg(small=True):
    return {"stage": "egg", "age": 0.0, "fed": 0.0, "pile": 0, "small": small}


def day(queen):
    """Colony days since sealing."""
    return queen.sealed_t / C.LIFE_DAY_S


def larva_size(item):
    d = item["age"] / C.LIFE_DAY_S
    if d < C.LARVA_SIZE_D[0]:
        return 0
    if d < C.LARVA_SIZE_D[1]:
        return 1
    return 2


def callow_level(age):
    """Colour level of a new worker: 0 palest, CALLOW_LEVELS - 1 the normal colours."""
    n = C.CALLOW_LEVELS
    return min(n - 1, int(age / (C.CALLOW_D * C.LIFE_DAY_S) * n))


def counts(brood):
    out = {"eggs": 0, "larvae": 0, "pupae": 0}
    for b in brood:
        out[{"egg": "eggs", "larva": "larvae", "pupa": "pupae"}[b["stage"]]] += 1
    return out


def want_lay(queen, brood):
    if queen.reserve <= C.LAY_MIN_RESERVE:
        return False
    d = day(queen)
    if d < C.LAY_START_D or d < queen.next_lay:
        return False
    if queen.laid < C.FIRST_CLUTCH:
        return True
    return d >= C.SECOND_BATCH_D and queen.laid < C.FIRST_CLUTCH + C.SECOND_BATCH


def want_lay_open(queen, brood):
    """After opening: lay while the reserve allows, on schedule, under the brood cap."""
    return (queen.reserve > C.LAY_MIN_RESERVE and day(queen) >= queen.next_lay
            and len(brood) < C.BROOD_MAX)


def want_eat(queen, brood):
    d = day(queen)
    if not (C.EAT_DAYS[0] <= d < C.EAT_DAYS[1]) or queen.eaten >= C.EAT_EGGS:
        return False
    return sum(1 for b in brood if b["stage"] == "egg") >= C.EAT_MIN_EGGS


def hungry(brood):
    return any(b["stage"] == "larva" and b["fed"] < 1.0 for b in brood)


def _sub(brood, queen, dt, feeding):
    """One step of dt sim seconds. Returns (items out, changed)."""
    days = dt / C.LIFE_DAY_S
    out = []
    changed = False
    keep = []
    for b in brood:
        b["age"] += dt
        st = b["stage"]
        if st == "larva":
            if feeding and b["fed"] < 1.0 and queen.reserve > C.FEED_MIN_RESERVE:
                b["fed"] = min(1.0, b["fed"] + days / C.LARVA_FEED_D)
                queen.reserve = max(0.0, queen.reserve - C.FEED_COST_D * days)
            size = larva_size(b)
            if b["age"] >= C.LARVA_D * C.LIFE_DAY_S and b["fed"] >= 1.0:
                b["stage"], b["age"], b["fed"] = "pupa", 0.0, 0.0
                changed = True
            elif larva_size({"age": b["age"] - dt}) != size:
                changed = True
        elif st == "egg" and b["age"] >= C.EGG_D * C.LIFE_DAY_S:
            b["stage"], b["age"], b["fed"] = "larva", 0.0, 0.0
            changed = True
        elif st == "pupa" and b["age"] >= C.PUPA_D * C.LIFE_DAY_S:
            out.append(b)
            changed = True
            continue
        keep.append(b)
    brood[:] = keep
    return out, changed


def feed_open(colony, dt, nurses):
    """Open nest: nurses feed larvae (oldest first, NURSE_LARVAE each) and refill the
    queen's reserve, all from colony.food, which stays within 0 to FOOD_MAX."""
    days = dt / C.LIFE_DAY_S
    q = colony.queen
    food = min(C.FOOD_MAX, max(0.0, colony.food))
    if nurses > 0:
        hungry = sorted((b for b in colony.brood if b["stage"] == "larva" and b["fed"] < 1.0),
                        key=lambda b: -b["age"])
        for b in hungry[:C.NURSE_LARVAE * nurses]:
            if food <= 0:
                break
            b["fed"] = min(1.0, b["fed"] + days / C.LARVA_FEED_D)
            food = max(0.0, food - C.FEED_COST_D * days)
        if food > 0 and q.reserve < 1.0:
            g = min(C.QUEEN_FEED_D * days, food, 1.0 - q.reserve)
            q.reserve += g
            food -= g
    colony.food = min(C.FOOD_MAX, max(0.0, food))


def step(colony, dt):
    """Advance the brood on BROOD_STEP_S steps. Returns (pupae that came out, changed).
    Sealed: the queen feeds larvae from her reserve. Open: nurses feed from colony.food."""
    colony.brood_acc += dt
    q = colony.queen
    feeding = q.phase == "sealed"
    is_open = q.phase == "colony" or getattr(getattr(colony, "nest", None), "opened", False)
    nurses = sum(1 for a in getattr(colony, "workers", ()) if a.role == "nurse") \
        if is_open else 0
    out, changed = [], False
    while colony.brood_acc >= C.BROOD_STEP_S:
        colony.brood_acc -= C.BROOD_STEP_S
        if is_open:
            feed_open(colony, C.BROOD_STEP_S, nurses)
        if not colony.brood:
            continue
        o, ch = _sub(colony.brood, q, C.BROOD_STEP_S, feeding)
        out.extend(o)
        changed = changed or ch
    return out, changed


def first_nanitic_s():
    """Sim seconds from sealing to the first nanitic at the current pace."""
    return (C.LAY_START_D + C.EGG_D + C.LARVA_D + C.PUPA_D) * C.LIFE_DAY_S


# Pile layout (screen pixels), ported from the approved demo, layout A.
SIZES = {"egg": (2, 2), ("larva", 0): (3, 2), ("larva", 1): (5, 3), ("larva", 2): (7, 4),
         "pupa": (9, 4)}
STEP = {"egg": (2, 1), "larva": (-2, -2), "pupa": (-2, -2)}   # x step and row step
EGG_W = 6          # width of the egg clump
EGG_IN = 3         # egg clump starts this many pixels in from the far edge
ROW_SHIFT = 2      # odd rows shift in by this much
WIDEN = 4          # a pile too tall for its chamber widens by this much at a time


def size_key(item):
    st = item["stage"]
    return ("larva", larva_size(item)) if st == "larva" else st


def _pack(items, right, width, bottom):
    out = []
    x, row, row_top, y = right, 0, bottom, bottom
    for b in items:
        w, h = SIZES[size_key(b)]
        sx, sy = STEP[b["stage"]]
        egg = b["stage"] == "egg"
        dx = sx if egg else w + sx
        if x != right and right - (x - w) > width:
            row += 1
            y = y - sy if egg else row_top + h + sy - 1
            x = right - (row % 2) * ROW_SHIFT
        top = y - h
        out.append((b, x - w + 1, top))
        row_top = min(row_top, top)
        x -= dx
    return out


def _top_at(pos, x0, x1, floor):
    t = floor
    for _, x, y in pos:
        if x <= x1 and x + 4 >= x0:
            t = min(t, y + 1)
    return t


def pile_floor(nest, i=0):
    """(floor cells, side) of pile i: 0 the founding chamber, i the room rooms[i - 1].
    A missing room falls back to 0."""
    rooms = getattr(nest, "rooms", [])
    if 0 < i <= len(rooms):
        r = rooms[i - 1]
        return r["floor"], r["side"]
    return nest.floor, nest.side


def pile_anchor(nest, i=0):
    """The floor cell of pile i farthest from where its chamber is entered."""
    floor, side = pile_floor(nest, i)
    return max(floor, key=lambda c: c[0] * side)


def pile_of(item, nest):
    i = item.get("pile", 0)
    return i if 0 < i <= len(getattr(nest, "rooms", [])) else 0


def chamber_top(nest, i=0):
    """The top row of pile i's chamber: ctop for the founding chamber, else the room's
    highest chamber row (its tunnel left out)."""
    rooms = getattr(nest, "rooms", [])
    if 0 < i <= len(rooms):
        r = rooms[i - 1]
        return min(c[1] for c in r["cells"][r.get("tunnel", 0):])
    return nest.ctop


def _fit(pupae, larvae, eggs, bottom, limit, max_w):
    """Pack the pile from PILE_W wide and the egg clump from EGG_W, widening in WIDEN px
    steps until every top is at or below limit (pixels) or the floor's width is used."""
    w = C.PILE_W
    while True:
        pile = _pack(pupae + larvae, 0, w, bottom)
        ew = EGG_W
        while True:
            egg_pos = _pack(eggs, -EGG_IN, ew,
                            _top_at(pile, -EGG_IN - ew, -EGG_IN, bottom))
            if all(t >= limit for _, _, t in egg_pos) or ew + EGG_IN + WIDEN > max_w:
                break
            ew += WIDEN
        ok = all(t >= limit for _, _, t in pile + egg_pos)
        if ok or w + WIDEN > max_w:
            return pile, egg_pos
        w += WIDEN


def _layout_one(brood, nest, i):
    floor, side = pile_floor(nest, i)
    ax, ay = pile_anchor(nest, i)
    bottom = 2 * ay + 2
    xs = [c[0] for c in floor]
    max_w = 2 * (max(xs) - min(xs) + 1)
    limit = 2 * (chamber_top(nest, i) + 1)
    pupae = [b for b in brood if b["stage"] == "pupa"]
    larvae = sorted((b for b in brood if b["stage"] == "larva"), key=lambda b: -b["age"])
    eggs = [b for b in brood if b["stage"] == "egg"]
    pile, egg_pos = _fit(pupae, larvae, eggs, bottom, limit, max_w)
    out = []
    for b, left, top in pile + egg_pos:
        w = SIZES[size_key(b)][0]
        if side > 0:
            out.append((b, 2 * ax + 1 + left, top))
        else:
            out.append((b, 2 * ax - (left + w - 1), top))
    return out


def pile_layout(brood, nest):
    """[(item, left, top)] in screen pixels, in drawing order, pile by pile: each pile of
    pupae and larvae (oldest first) packed from the far end of its floor, the egg clump on
    top near the end."""
    if not brood:
        return []
    piles = {}
    for b in brood:
        piles.setdefault(pile_of(b, nest), []).append(b)
    out = []
    for i in sorted(piles):
        out.extend(_layout_one(piles[i], nest, i))
    return out
