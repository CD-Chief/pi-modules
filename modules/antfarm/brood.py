"""Brood lifecycle: eggs, larvae, pupae (no pygame). Items are plain dicts."""
from . import config as C

STAGES = ("egg", "larva", "pupa")


def new_egg():
    return {"stage": "egg", "age": 0.0, "fed": 0.0, "pile": 0}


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


def step(colony, dt):
    """Advance the brood on BROOD_STEP_S steps. Returns (pupae that came out, changed)."""
    colony.brood_acc += dt
    q = colony.queen
    feeding = q.phase == "sealed"
    out, changed = [], False
    while colony.brood_acc >= C.BROOD_STEP_S:
        colony.brood_acc -= C.BROOD_STEP_S
        if not colony.brood:
            continue
        o, ch = _sub(colony.brood, q, C.BROOD_STEP_S, feeding)
        out.extend(o)
        changed = changed or ch
    return out, changed


def first_nanitic_s():
    """Sim seconds from sealing to the first nanitic at the current pace."""
    return (C.LAY_START_D + C.EGG_D + C.LARVA_D + C.PUPA_D) * C.LIFE_DAY_S
