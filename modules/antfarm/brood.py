"""Brood lifecycle: eggs, larvae, pupae (no pygame). Items are plain dicts."""
import math

from . import config as C

STAGES = ("egg", "larva", "pupa")


PLACE_KEYS = ("spot", "order", "stray", "stray_at")   # where an item lies; the look stays


def undress(b):
    """Forget where b lies (stage change, set down): it is dressed again at the next draw."""
    for k in PLACE_KEYS:
        b.pop(k, None)


def dress(brood, rng):
    """Give every brood item the look keys it lacks (shape, flip, tone, spot, order, and for
    larvae stray and stray_at) from rng, the look rng and never the colony's. Existing keys
    win, so dressing twice changes nothing."""
    top = max((b["order"] for b in brood if "order" in b), default=-1)
    for b in brood:
        if "shape" not in b:
            b["shape"] = rng.choice(C.COCOON_SHAPE_PICK)
        if "flip" not in b:
            b["flip"] = rng.random() < 0.5
        if "tone" not in b:
            b["tone"] = rng.choice((0, 0, 1, 2))
        if "spot" not in b:
            b["spot"] = max(-2.5, min(2.5, rng.gauss(0.0, 1.0)))
        if b["stage"] == "larva" and "stray" not in b:
            b["stray"] = rng.random() < C.BROOD_STRAY_P
            b["stray_at"] = rng.random()
        if "order" not in b:
            top += 1
            b["order"] = top


def new_egg(small=True, pile=0):
    return {"stage": "egg", "age": 0.0, "fed": 0.0, "pile": pile, "small": small,
            "hunger": 0.0, "neglect": 0.0}


def chance(rng, rate_d, days):
    """True with probability 1 - exp(-rate_d * days): an event at rate_d per day."""
    if rng is None or rate_d <= 0:
        return False
    return rng.random() < 1.0 - math.exp(-rate_d * days)


def wants_food(b):
    """A larva that wants food: still growing (fed under 1) or hungry."""
    return b["stage"] == "larva" and (b["fed"] < 1.0 or b.get("hunger", 0.0) > 0.0)


def wants_now(b, winter):
    """In winter only a larva in danger of starving calls for food, else wants_food."""
    if winter:
        return b["stage"] == "larva" and b.get("hunger", 0.0) >= C.LARVA_DANGER
    return wants_food(b)


def feed_order(brood):
    """Larvae that want food: those in danger (hunger at or above LARVA_DANGER) first,
    hungriest first; then the rest, oldest first (ties: the most fed)."""
    def key(b):
        h = b.get("hunger", 0.0)
        return (0, -h, -b["age"]) if h >= C.LARVA_DANGER else (1, -b["age"], -b["fed"])
    return sorted((b for b in brood if wants_food(b)), key=key)


def feed_one(b, days):
    """Feed larva b for days. Returns the food it took in full worker feedings: a growing
    larva takes a full one, a grown larva only what lowers its hunger, times appetite(b)."""
    h = b.get("hunger", 0.0)
    drop = min(h, days / C.LARVA_SATED_D)
    b["hunger"] = h - drop
    if b["fed"] < 1.0:
        b["fed"] = min(1.0, b["fed"] + days / C.LARVA_FEED_D)
        return appetite(b)
    return drop / (days / C.LARVA_SATED_D) * appetite(b)


def larva_d(b):
    """Colony days a larva needs before it pupates (longer for winged brood)."""
    return C.WINGED_LARVA_D.get(b.get("caste"), C.LARVA_D)


def appetite(b):
    """How many worker larvae's worth a larva eats."""
    return C.WINGED_EATS.get(b.get("caste"), 1)


def day(queen):
    """Colony days since sealing."""
    return queen.sealed_t / C.LIFE_DAY_S


def larva_size(item):
    d = item["age"] / C.LIFE_DAY_S
    if d < C.LARVA_SIZE_D[0]:
        return 0
    if d < C.LARVA_SIZE_D[1]:
        return 1
    return 3 if item.get("caste") == "queen" else 2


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


def ramp(workers):
    """Share of the brood allowance a colony of this many workers gets: RAMP_MIN at none,
    1 from RAMP_N workers."""
    return C.RAMP_MIN + (1.0 - C.RAMP_MIN) * min(1.0, workers / C.RAMP_N)


def brood_ok(brood, nurses, workers):
    """The brood and safety rules for laying: brood under BROOD_PER_NURSE per nurse (at
    least one), brood within (BROOD_PER_WORKER * workers + BROOD_BASE) * ramp(workers),
    workers plus brood under COLONY_MAX. Winged brood is left out of the workers line, so the
    queen can lay for the workers that are missing."""
    plain = sum(1 for b in brood if "caste" not in b)
    return (len(brood) < C.BROOD_PER_NURSE * max(1, nurses)
            and plain <= (C.BROOD_PER_WORKER * workers + C.BROOD_BASE) * ramp(workers)
            and workers + len(brood) < C.COLONY_MAX)


def trend(old, amount_per_step, days):
    """Exponential moving average of a rate in food per colony day, one BROOD_STEP_S step
    of amount_per_step, smoothed over days colony days."""
    step_d = C.BROOD_STEP_S / C.LIFE_DAY_S
    k = 1.0 - math.exp(-step_d / days)
    return old + k * (amount_per_step / step_d - old)


def worker_day_cost():
    """Food a worker eats per colony day: one meal over the days from full to starved."""
    return C.MEAL_FOOD / C.STARVE_D


def food_need_d(brood_n, food_use_d):
    """Food per day the colony must bring in to lay: present use, what the brood on the
    way will eat as workers, and a margin."""
    return food_use_d + brood_n * worker_day_cost() + C.LAY_MARGIN_D


def food_ok(brood_n, food, food_in_d, food_use_d, cap=C.FOOD_MAX):
    """The food gate for laying in an open colony."""
    if food < C.LAY_FOOD_MIN:
        return False
    intake = food_in_d
    if food >= C.FOOD_SURPLUS * cap:
        intake *= C.FULL_HEADROOM   # foragers rest at a full store: idle ones could bring a little more
    return intake >= food_need_d(brood_n, food_use_d)


def want_lay_open(queen, brood, nurses, workers, food=None, food_in_d=0.0, food_use_d=0.0,
                  cap=C.FOOD_MAX):
    """After opening: lay while the reserve allows, on schedule, while the nurses can care
    for the brood, under the safety limit and (when food is given) while the food coming
    in covers use plus the brood on the way."""
    if food is not None and not food_ok(len(brood), food, food_in_d, food_use_d, cap):
        return False
    return (queen.reserve > C.LAY_MIN_RESERVE and day(queen) >= queen.next_lay
            and brood_ok(brood, nurses, workers))


def want_eat(queen, brood):
    d = day(queen)
    if not (C.EAT_DAYS[0] <= d < C.EAT_DAYS[1]) or queen.eaten >= C.EAT_EGGS:
        return False
    return sum(1 for b in brood if b["stage"] == "egg") >= C.EAT_MIN_EGGS


def hungry(brood):
    return any(b["stage"] == "larva" and b["fed"] < 1.0 for b in brood)


def _sub(brood, queen, dt, feeding, rng=None, cared=True, dead=None, hold=False):
    """One step of dt sim seconds. Returns (items out, changed). Larvae grow hungry and
    may starve; eggs and pupae grow neglected while nobody cares (cared False) and may
    rot. Dead items go to dead (a list) and leave brood. While hold, a larva due to
    pupate stays a larva."""
    days = dt / C.LIFE_DAY_S
    out = []
    changed = False
    keep = []
    if feeding:
        for b in feed_order(brood):
            if queen.reserve <= C.FEED_MIN_RESERVE:
                break
            share = feed_one(b, days)
            queen.reserve = max(0.0, queen.reserve - C.FEED_COST_D * days * share)
    for b in brood:
        b["age"] += dt
        st = b["stage"]
        if st == "larva":
            h = min(1.0, b.get("hunger", 0.0) + days / C.LARVA_STARVE_D)
            b["hunger"] = h
            x = max(0.0, (h - C.LARVA_DANGER) / (1.0 - C.LARVA_DANGER))
            if x > 0 and chance(rng, C.LARVA_DIE_D * x * x, days):
                if dead is not None:
                    dead.append(b)
                changed = True
                continue
            size = larva_size(b)
            if b["age"] >= larva_d(b) * C.LIFE_DAY_S and b["fed"] >= 1.0 and not hold:
                b["stage"], b["age"], b["fed"] = "pupa", 0.0, 0.0
                undress(b)
                b["hunger"] = 0.0
                changed = True
            elif larva_size(dict(b, age=b["age"] - dt)) != size:
                changed = True
            keep.append(b)
            continue
        n = 0.0 if cared else min(1.0, b.get("neglect", 0.0) + days / C.BROOD_NEGLECT_D)
        b["neglect"] = n
        if n > 0 and chance(rng, C.BROOD_ROT_D * n * n, days):
            if dead is not None:
                dead.append(b)
            changed = True
            continue
        if st == "egg" and b["age"] >= C.EGG_D * C.LIFE_DAY_S:
            b["stage"], b["age"], b["fed"] = "larva", 0.0, 0.0
            undress(b)
            b["hunger"], b["neglect"] = 0.0, 0.0
            changed = True
        elif st == "pupa" and b["age"] >= C.PUPA_D * C.LIFE_DAY_S and cared:
            out.append(b)
            changed = True
            continue
        keep.append(b)
    brood[:] = keep
    return out, changed


def feed_open(colony, dt):
    """Open nest: each worker in task feed with food in its crop feeds up to NURSE_LARVAE
    larvae (danger first, then oldest) at FEED_BOOST times the plain rate, from its crop.
    colony.food is not touched. Returns the number of feeders."""
    days = dt / C.LIFE_DAY_S
    winter = getattr(colony, "winter", False)
    colony._cover_need = C.FEED_COST_D * days * sum(
        appetite(b) for b in colony.brood if wants_now(b, winter))
    colony._cover_given = 0.0
    feeders = [a for a in getattr(colony, "workers", ())
               if (a.task == "feed" and a.crop > 0)
               or (a.task == "prey" and a.share_food and a.prey_left > 0)]
    if not feeders:
        return 0
    order = feed_order(colony.brood)
    k = 0
    for a in feeders:
        prey = a.task == "prey"
        for b in order[k:k + C.NURSE_LARVAE]:
            if (a.prey_left if prey else a.crop) <= 0:
                break
            d = days * C.FEED_BOOST
            share = feed_one(b, d)
            if prey:
                cost = min(a.prey_left, C.FEED_COST_D * d * share)
                if cost > 0 and a.prey_left >= C.FOOD_LOAD:
                    colony.prey_fed += 1
                a.prey_left -= cost
                colony.food_in += cost      # the bit never went through the store
                colony.prey_food += cost
            else:
                cost = min(a.crop, C.FEED_COST_D * d * share)
                a.crop -= cost
                colony.nurse_food += cost
            colony.food_used += cost
            colony._cover_given += cost
        k += C.NURSE_LARVAE
    return len(feeders)


def _born(colony):
    return any(a.role != "test" for a in getattr(colony, "workers", ()))


def _eat_starved(colony, n):
    """n starved larvae are eaten: LARVA_FOOD_BACK each to colony.food (open, a born
    worker alive) or the queen's reserve (queen alive), else gone. Returns food given."""
    q = colony.queen
    is_open = q.phase == "colony" or getattr(getattr(colony, "nest", None), "opened", False)
    g = C.LARVA_FOOD_BACK * n
    if is_open and _born(colony):
        from . import store as ST       # store.py needs rooms.py, which needs this file
        g = ST.add_honey(colony, g)
        colony.food_in = getattr(colony, "food_in", 0.0) + g
    elif q.phase not in ("flying", "dead"):
        g = min(g, max(0.0, 1.0 - q.reserve))
        q.reserve += g
    else:
        g = 0.0
    return g


def _bury(colony, b):
    """A dead pupa leaves a case refuse item at its pile stand."""
    add = getattr(colony, "add_refuse", None)
    if add is None:
        return
    i = pile_of(b, colony.nest) if colony.nest is not None else 0
    cells = colony.pile_stand(i) or [(colony.queen.x, colony.queen.y, 0)]
    x, y, _ = colony.rng.choice(cells)
    add("case", x, y, False)


def _count(colony, name, n):
    setattr(colony, name, getattr(colony, name, 0) + n)


def _step_trend(colony):
    """Step the smoothed food in and use rates from the counters' change since last step."""
    # Gross finds (what fit plus what the full store turned away) count as intake.
    fin = getattr(colony, "food_in", 0.0) + getattr(colony, "food_over", 0.0)
    fuse = getattr(colony, "food_used", 0.0)
    pin = getattr(colony, "_trend_in", fin)
    puse = getattr(colony, "_trend_use", fuse)
    colony.food_in_d = trend(getattr(colony, "food_in_d", 0.0), max(0.0, fin - pin), C.FOOD_TREND_D)
    colony.food_use_d = trend(getattr(colony, "food_use_d", 0.0), max(0.0, fuse - puse),
                              C.FOOD_TREND_D)
    colony._trend_in, colony._trend_use = fin, fuse


def _step_cover(colony):
    """Smooth the food given to larvae and what they needed this step (per colony day);
    feed_cover is their ratio, 1.0 when no larva is hungry."""
    need = getattr(colony, "_cover_need", 0.0)
    given = getattr(colony, "_cover_given", 0.0)
    colony.cover_need_d = trend(getattr(colony, "cover_need_d", 0.0), need, 1.0)
    colony.cover_given_d = trend(getattr(colony, "cover_given_d", 0.0), given, 1.0)
    n = colony.cover_need_d
    colony.feed_cover = 1.0 if n < 1e-9 else min(1.0, colony.cover_given_d / n)


def step(colony, dt):
    """Advance the brood on BROOD_STEP_S steps. Returns (pupae that came out, changed).
    Sealed: the queen feeds larvae from her reserve. Open: nurses feed from their crops.
    Larvae starve and eggs and pupae rot by chance (colony.rng); the counts go to the
    colony counters dead_eggs, dead_larvae, dead_pupae and food_back."""
    colony.brood_acc += dt
    q = colony.queen
    feeding = q.phase == "sealed"
    is_open = q.phase == "colony" or getattr(getattr(colony, "nest", None), "opened", False)
    cared = (q.phase not in ("flying", "dead") or _born(colony)
             or bool(getattr(colony, "extra_queens", ())))
    rng = getattr(colony, "rng", None)
    pace = getattr(colony, "pace", 1.0)     # winter slows age, larval hunger and neglect
    hold = getattr(colony, "hold", False)
    out, changed = [], False
    while colony.brood_acc >= C.BROOD_STEP_S:
        colony.brood_acc -= C.BROOD_STEP_S
        if is_open:
            feed_open(colony, C.BROOD_STEP_S)
            _step_trend(colony)
            _step_cover(colony)
        if not colony.brood:
            continue
        dead = []
        o, ch = _sub(colony.brood, q, C.BROOD_STEP_S * pace, feeding, rng, cared, dead, hold)
        out.extend(o)
        changed = changed or ch
        for b in dead:
            st = b["stage"]
            if st == "larva":
                _count(colony, "dead_larvae", 1)
                colony.food_back = getattr(colony, "food_back", 0.0) + _eat_starved(colony, 1)
            elif st == "egg":
                _count(colony, "dead_eggs", 1)
            else:
                _count(colony, "dead_pupae", 1)
                _bury(colony, b)
    return out, changed


def first_nanitic_s():
    """Sim seconds from sealing to the first nanitic at the current pace."""
    return (C.LAY_START_D + C.EGG_D + C.LARVA_D + C.PUPA_D) * C.LIFE_DAY_S


# Pile layout (screen pixels), ported from the approved demo, layout A.
SIZES = {"egg": (2, 2), ("larva", 0): (3, 2), ("larva", 1): (5, 3), ("larva", 2): (7, 4),
         ("larva", 3): (11, 6), "pupa": (9, 4)}
QUEEN_COCOON_SIZE = (14, 6)
# (w, h) of each cocoon shape (the grids in sprites.COCOON_FINE_TEXT)
COCOON_SIZES = ((9, 4), (8, 5), (10, 4), (8, 4), (9, 5), (9, 5))


def sprite_size(item):
    """(w, h) of the item's sprite: a cocoon by its shape, else as SIZES."""
    if item["stage"] == "pupa":
        if item.get("caste") == "queen":
            return QUEEN_COCOON_SIZE
        return COCOON_SIZES[item.get("shape", 0)]
    return SIZES[size_key(item)]


def size_key(item):
    st = item["stage"]
    return ("larva", larva_size(item)) if st == "larva" else st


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


def _mid_rest(surf, x, w):
    """Where a w wide item at x comes to rest: on the highest point under its middle half,
    so its centre always sits on something and only its ends may hang over."""
    a = x + w // 4
    b = max(a + 1, x + w - w // 4)
    return min(surf[c] for c in range(a, b))


def _drop(surf, fl, lo, hi, x, w, h):
    """Slide an item dropped at x downhill like sand (a tie rolls towards the entry, the
    lower c), then give (x, top). A soft top: 1 px sink where it rests on brood."""
    x = max(lo, min(hi - w + 1, x))
    for _ in range(16):
        here = _mid_rest(surf, x, w)
        left = _mid_rest(surf, x - 1, w) if x - 1 >= lo else -1
        right = _mid_rest(surf, x + 1, w) if x + w <= hi else -1
        if max(left, right) >= here + 2:
            x += -1 if left >= right else 1
        else:
            break
    a = x + w // 4
    cols = range(a, max(a + 1, x + w - w // 4))
    c0 = min(cols, key=lambda c: surf[c])
    rest = surf[c0]
    soft = 1 if rest < fl[c0] else 0
    return x, rest - h + soft, fl[x + w // 2]


def _flat_centre(cells, ax, side, near, lo_c):
    """Canonical c of the middle of the longest run of one floor row among the cells
    1 to near cells in from the anchor and not under the store (c at or above lo_c);
    ties: the run nearest sum(PILE_STAND) / 2 cells in. None without a cell."""
    by_d = {}
    for x, y in cells:
        d = (ax - x) * side
        if 1 <= d <= near and -2 * d - 1 >= lo_c:
            by_d[d] = max(by_d.get(d, -1), y)
    best, run = None, []
    want = sum(C.PILE_STAND) / 2

    def close(r):
        nonlocal best
        k = (len(r), -abs((r[0] + r[-1]) / 2 - want))
        if best is None or k > best[0]:
            best = (k, r[0], r[-1])
    for d in sorted(by_d):
        if run and d == run[-1] + 1 and by_d[d] == by_d[run[0]]:
            run.append(d)
            continue
        if run:
            close(run)
        run = [d]
    if run:
        close(run)
    if best is None:
        return None
    return (-2 * best[2] - 1 - 2 * best[1]) // 2


def _layout_one(brood, nest, i, pantry):
    floor, side = pile_floor(nest, i)
    ax, ay = pile_anchor(nest, i)
    cells = {}
    for x, y in floor:
        cells[x] = max(cells.get(x, -1), y)
    surf, fl = {}, {}
    for x, y in cells.items():
        for p in (2 * x, 2 * x + 1):
            c = p - (2 * ax + 1) if side > 0 else 2 * ax - p
            surf[c] = fl[c] = 2 * y + 2
    # A floor can skip a column (air under a grown room): bridge it at the height of the
    # higher neighbour, every column from end to end is read below.
    have = sorted(surf)
    for a, b in zip(have, have[1:]):
        for c in range(a + 1, b):
            surf[c] = fl[c] = min(surf[a], surf[b])
    cmin = min(surf)
    lo_c = cmin
    if i == 0 and not pantry:       # the store heap lies at the near end of the founding chamber
        span = C.STORE_IN + C.STORE_ROWS[0] * C.STORE_STEP + 2
        # keep clear of the store only while the widest item still fits beside it
        if len(surf) - span >= max([10] + [sprite_size(b)[0] for b in brood]):
            lo_c = cmin + span
            for c in [c for c in surf if c < lo_c]:
                del surf[c], fl[c]
    lo, hi = min(surf), max(surf)
    limit = 2 * (chamber_top(nest, i) + 1)
    cc = _flat_centre(floor, ax, side, C.HEAP_NEAR, lo_c)
    if cc is None:
        cc = (lo + hi) // 2
    cc = max(lo, min(hi, cc))
    only_pupae = i > 0 and all(b["stage"] == "pupa" for b in brood)
    pupa_sp = C.HEAP_SPREAD["pupa"] * (1.5 if only_pupae else 1.0)
    egg_c = min(hi - 2, cc + int(2 * pupa_sp) + 4 + C.EGG_OFF)
    order = sorted(range(len(brood)), key=lambda k: (brood[k].get("order", k), k))
    out = []
    for k in order:
        b = brood[k]
        w, h = sprite_size(b)
        spot = b.get("spot", 0.0)
        st = b["stage"]
        if st == "pupa":
            centre, spread = cc, pupa_sp
        elif st == "egg":
            centre, spread = egg_c, C.HEAP_SPREAD["egg"]
        elif b.get("stray"):
            centre, spread = lo + b.get("stray_at", 0.5) * (hi - lo), 2.0
        else:
            centre, spread = cc - C.LARVA_OFF, C.HEAP_SPREAD["larva"]
        x0 = max(lo, min(hi - w + 1, int(round(centre + spot * spread)) - w // 2))
        best = None
        tries = [x0]
        for m in range(1, (hi - lo) // max(1, w) + 2):
            tries += [x0 + m * w, x0 - m * w]
        for xt in tries:
            if not lo <= xt <= hi - w + 1:
                continue
            x, t, floor_y = _drop(surf, fl, lo, hi, xt, w, h)
            if best is None or t > best[1]:
                best = (x, t)
            if floor_y - t <= C.BROOD_REACH and t >= limit:
                best = (x, t)
                break
        x, t = best
        t = max(t, limit)
        for c in range(x, x + w):
            surf[c] = min(surf[c], t + (1 if c in (x, x + w - 1) else 0))
        if side > 0:
            out.append((b, 2 * ax + 1 + x, t))
        else:
            out.append((b, 2 * ax - (x + w - 1), t))
    return out


def pile_layout(brood, nest):
    """[(item, left, top)] in screen pixels, in drawing order (the order dropped, later on
    top), pile by pile: a low loose heap on the flat floor near the pile anchor, pupae in the
    middle, larvae beside towards the entry, eggs towards the wall, some larvae alone. Each
    item drops where its look keys say and comes to rest like sand, within BROOD_REACH."""
    if not brood:
        return []
    rooms = getattr(nest, "rooms", [])
    pantry = any(r.get("done") and r.get("shape") == "pantry" for r in rooms)
    piles = {}
    for b in brood:
        piles.setdefault(pile_of(b, nest), []).append(b)
    out = []
    for i in sorted(piles):
        out.extend(_layout_one(piles[i], nest, i, pantry))
    return out


def anim_on(entry, now):
    """True while an animation entry (until, kind, start) shows its second frame."""
    return now < entry[0] and int((now - entry[2]) / C.ANIM_SWAP_S) % 2 == 0


def anim_pick(state, items, near, now, rng, gone=()):
    """Which brood items move: state is a dict kept by the caller, items the pile layout
    [(item, left, top)] in view, near the worker cells [(x, y)], gone the (left, top) of
    items taken out of the piles since the last call. Every BROOD_ANIM_CHECK_S a larva may
    start a wriggle (more when hungry) and a pupa a twitch (on its own, once when a worker
    comes within TWITCH_NEAR cells, always when an item near it was taken). At most
    BROOD_ANIM_MAX at a time. Returns {id(item): (until, kind, start)}; rng is not the
    colony's."""
    act = state.setdefault("act", {})
    alive = {id(b) for b, _, _ in items}
    for k in [k for k, v in act.items() if v[0] <= now or k not in alive]:
        del act[k]
    if now < state.get("next", 0.0):
        return act
    state["next"] = now + C.BROOD_ANIM_CHECK_S
    was = state.get("near", set())
    here = set()
    for b, left, top in items:
        k = id(b)
        st = b["stage"]
        start = None
        if st == "larva":
            p = C.WRIGGLE_RATE * C.BROOD_ANIM_CHECK_S
            if b.get("hunger", 0.0) >= C.LARVA_DANGER / 2:
                p *= C.WRIGGLE_HUNGRY
            if k not in act and rng.random() < p:
                start = ("wriggle", C.WRIGGLE_S)
        elif st == "pupa":
            w, h = sprite_size(b)
            px, py = (left + w // 2) // 2, (top + h - 1) // 2
            close = any(abs(wx - px) <= C.TWITCH_NEAR and abs(wy - py) <= C.TWITCH_NEAR
                        for wx, wy in near)
            if close:
                here.add(k)
            if k in act:
                continue
            if any(abs(gx - left) <= 10 and abs(gy - top) <= 10 for gx, gy in gone) \
                    or (close and k not in was and rng.random() < C.TWITCH_NEAR_P) \
                    or rng.random() < C.TWITCH_RATE * C.BROOD_ANIM_CHECK_S:
                start = ("twitch", C.TWITCH_S)
        if start is not None and len(act) < C.BROOD_ANIM_MAX:
            act[k] = (now + start[1], start[0], now)
    state["near"] = here
    return act
