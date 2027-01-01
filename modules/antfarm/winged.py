"""Winged brood (phase 15 block 2): in spring a grown colony raises some larvae into winged
queens and males. They come out of their cocoons and wait in the rooms, fed by nestmates or
from the store, until a flight takes them or autumn leaves them unfed. No pygame. Choosing
draws no random number. Cells are x, y."""
import random

from . import brood as B
from . import config as C
from . import flight as FL
from . import seasons as SE
from . import workers as WK
from .ants import Ant
from .nest import fall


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


def demo(col):
    """--winged (checks, on a copy only): with an open nest every second larva and pupa gets a
    caste and WINGED_DEMO ants wait."""
    if col.nest is None or not col.nest.opened:
        return
    young = [b for b in col.brood if b["stage"] != "egg" and "caste" not in b]
    for k, b in enumerate(young[::2]):
        b["caste"] = ("queen", "male", "male")[k % 3]
    col.brood_rev += 1
    queens, males = C.WINGED_DEMO
    for caste in ["queen"] * queens + ["male"] * males:
        emerge(col, {"caste": caste, "pile": 0})


def fed(col):
    """Whether winged ants are fed: in spring and summer while a born worker lives."""
    return SE.at(col.t)[0] in ("spring", "summer") and _born(col) > 0


def pick_room(col, ant=None):
    """The finished room (not the queen's or a food room) with the fewest winged ants for its
    floor, ties the lowest index; none: 0, the founding chamber."""
    skip = [col.home()] + col.pantries()
    best, load = 0, None
    for i in sorted(col.finished()):
        if i in skip:
            continue
        n = sum(1 for a in col.winged if a is not ant and a.room == i)
        v = n / max(1, len(col.nest.rooms[i - 1]["floor"]))
        if load is None or v < load:
            best, load = i, v
    return best


def go(col, a):
    """Off to a room picked anew."""
    a.task = "home"
    a.room = pick_room(col, a)


def emerge(col, b):
    """A winged pupa came out: an ant waiting in the nest, no worker."""
    i = B.pile_of(b, col.nest)
    cells = col.pile_stand(i) or [(col.queen.x, col.queen.y, 0)]
    x, y, _ = col.rng.choice(cells)
    a = FL.Flyer(b["caste"], x, y, col.rng, col.world)
    a.raised = True
    a.state = "wait"
    a.role = "winged"
    a.age = 0.0
    go(col, a)
    col.winged.append(a)
    col.winged_out += 1
    if col.events.t - col.hatch_cam_t >= C.HATCH_CAM_S:
        col.hatch_cam_t = col.events.t
        col.events.emit("hatch", x, y, a)
    col.add_refuse("case", x, y, False)


def _starve(col, a):
    w = col.world
    col.winged.remove(a)
    x, y = fall(w, a.x, a.y)
    col.add_refuse("body", x, y, y < w.surface[x], dir=0 if a.hface > 0 else 4, small=False)
    col.winged_lost += 1


def _wait(col, a, dt, meals):
    """One waiting ant's update. True when anything drawn changed."""
    before = WK._snap(a)
    WK.hunger_step(a, dt * col.pace)
    if a.share_t > 0:       # in a share: stand still, head to head, until it ends
        a.share_t -= dt
        if a.share_t <= 0:
            a.share_t = 0.0
            a.share_food = False
        return WK._snap(a) != before
    if col.nest is None:
        return False
    if meals and a.hunger >= C.EAT_AT and col.food > C.FOOD_SPARE:
        WK.eat(a, col)
    if WK._go_rest(a, dt, col):
        if col.rng.random() < C.WINGED_ROAM_P:
            go(col, a)
        else:
            a.timer = col.rng.uniform(*C.IDLE_S)
    return WK._snap(a) != before


def step(col, dt):
    """One update. True when something drawn changed."""
    col.winged_acc += dt
    if col.winged_acc >= C.WINGED_CHECK_S:
        col.winged_acc %= C.WINGED_CHECK_S
        choose(col)
    if not col.winged:
        return False
    meals = fed(col)
    changed = False
    for a in list(col.winged):
        if _wait(col, a, dt, meals):
            changed = True
        if a.hunger >= 1.0:
            _starve(col, a)
            changed = True
    return changed


_SLOTS = list(Ant.__slots__)


def to_dict(a):
    """A winged ant as plain data: the Ant slots and its sex, no flight field."""
    d = {"sex": a.sex}
    for name in _SLOTS:
        v = getattr(a, name)
        d[name] = list(v) if isinstance(v, (list, tuple)) else \
            dict(v) if isinstance(v, dict) else v
    return d


def from_dict(d):
    """A waiting ant from to_dict."""
    a = FL.Flyer(d["sex"], d["x"], d["y"], random.Random(0))
    for name in _SLOTS:
        if name not in d:
            continue
        v = d[name]
        if name in ("normal", "prev_n", "target", "stand") and v is not None:
            v = tuple(v)
        elif name == "hist":
            v = list(v)
        setattr(a, name, v)
    a.raised = True
    a.state = "wait"
    return a


def saved(col):
    """What the save keeps: the waiting ants, and those of a flight still in the nest,
    written as waiting."""
    out = [to_dict(a) for a in col.winged]
    out.extend(dict(to_dict(f), task="home") for f in col.flyers
               if f.raised and f.state == "out")
    return out
