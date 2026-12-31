"""Winged brood (phase 15 block 2): in spring a grown colony raises some larvae into winged
queens and males. No pygame. Choosing draws no random number. Cells are x, y."""
from . import config as C
from . import seasons as SE


def init(col):
    """Runtime state of a colony (all saved but winged_acc)."""
    col.winged = []             # the ants waiting in the nest
    col.winged_year = 0         # year of the last choice
    col.winged_set = 0          # larvae chosen that year
    col.winged_t = 0.0          # col.t of the last choice
    col.winged_acc = 0.0
    col.winged_out = 0          # totals: came out of a cocoon, died
    col.winged_lost = 0


def _born(col):
    return sum(1 for a in col.workers if a.role != "test")


def may_raise(col):
    """Whether a larva may become winged brood now (spring, enough workers and food, none
    in danger)."""
    return (C.WINGED_ON and col.nest is not None and col.nest.opened
            and col.queen.phase == "colony" and SE.at(col.t)[0] == "spring"
            and _born(col) >= C.WINGED_MIN_WORKERS and col.food >= C.WINGED_FOOD
            and not any(b["stage"] == "larva" and b.get("hunger", 0.0) >= C.LARVA_DANGER
                        for b in col.brood))


def quota(col):
    return min(C.WINGED_MAX, round(C.WINGED_SHARE * _born(col)))


def choose(col):
    """Make the youngest small larva without a caste a winged one: the first of each three a
    queen. True when one was chosen."""
    year = SE.at(col.t)[2]
    if year != col.winged_year:
        col.winged_year, col.winged_set = year, 0
    if not may_raise(col):
        return False
    if col.winged_set >= quota(col):
        return False
    if col.winged_set and col.t - col.winged_t < C.WINGED_GAP_D * C.LIFE_DAY_S:
        return False
    young = [b for b in col.brood if b["stage"] == "larva" and "caste" not in b
             and b["age"] < C.LARVA_SIZE_D[0] * C.LIFE_DAY_S]
    if not young:
        return False
    b = min(young, key=lambda b: b["age"])
    b["caste"] = "queen" if col.winged_set % 3 == 0 else "male"
    col.winged_set += 1
    col.winged_t = col.t
    col.brood_rev += 1
    return True


def step(col, dt):
    """One update. True when something drawn changed."""
    col.winged_acc += dt
    if col.winged_acc >= C.WINGED_CHECK_S:
        col.winged_acc %= C.WINGED_CHECK_S
        choose(col)
    return False
