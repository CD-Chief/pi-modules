"""Save state of the ant farm as plain data (no pygame)."""
import random

from . import config as C
from .ants import Ant
from .colony import Colony, Queen
from .events import Events
from .nav import Nav
from .nest import Nest
from .trails import Trails
from .world import World

FORMAT = 1
TUPLE_FIELDS = {"normal", "site", "shed_at", "target"}
# New slots added by later blocks go here with a default, so old saves still load.
ANT_DEFAULTS = {"age": 0.0, "small": False, "reserve": 1.0, "laid": 0, "eaten": 0,
                "next_lay": 0.0, "sealed_t": 0.0,
                "task": "", "timer": 0.0, "target": None, "carrying": None,
                "role": None, "role_t": 0.0, "hunger": 0.0, "life_d": None,
                "held": None, "room": 0, "alone_t": 0.0, "cause": "",
                "liberty": 0.0, "trail_t": 0.0, "trail_wait": 0.0}


def _slots(cls):
    names = []
    for c in cls.__mro__:
        names.extend(c.__dict__.get("__slots__", ()))
    return names


def ant_to_dict(a):
    d = {"cls": "queen" if isinstance(a, Queen) else "ant"}
    for name in _slots(type(a)):
        v = getattr(a, name)
        d[name] = list(v) if isinstance(v, (list, tuple)) else \
            dict(v) if isinstance(v, dict) else v
    return d


def ant_from_dict(d):
    cls = Queen if d["cls"] == "queen" else Ant
    a = object.__new__(cls)
    for name in _slots(cls):
        if name in d:
            v = d[name]
        elif name in ANT_DEFAULTS:
            v = ANT_DEFAULTS[name]
        else:
            raise KeyError(name)
        if name in TUPLE_FIELDS and v is not None:
            v = tuple(v)
        elif name == "hist":
            v = list(v)
        elif name == "held" and v is not None:
            v = dict(v)
        setattr(a, name, v)
    if cls is Ant and a.role is None:
        a.role = "idle" if a.small else "test"     # a block 1 nanitic, or a test worker
    if cls is Ant and a.life_d is None:            # a save from before lifespans
        a.life_d = 0.0 if a.role == "test" else \
            sum(C.WORKER_LIFE_D) / 2 * (0.5 if a.small else 1.0)
    if cls is Queen and not a.life_d:              # a save from before queen lifespans
        a.life_d = sum(C.QUEEN_LIFE_D) / 2
        a.age = a.sealed_t
    return a


_NEST_PAIRS = ("shaft", "chamber", "plug", "floor", "todo")


def nest_to_dict(n):
    d = dict(vars(n))
    for k in _NEST_PAIRS:
        d[k] = [list(c) for c in d[k]]
    d["keep"] = list(d["keep"])
    d["ground"] = list(d["ground"])
    d["rooms"] = [_room_to_dict(r) for r in n.rooms]
    d["work"] = [list(c) for c in n.work]
    return d


def _room_to_dict(r):
    d = dict(r)
    d["cells"] = [list(c) for c in r["cells"]]
    d["floor"] = [list(c) for c in r["floor"]]
    return d


def _room_from_dict(d):
    r = dict(d)
    r["cells"] = [tuple(c) for c in d["cells"]]
    r["floor"] = [tuple(c) for c in d["floor"]]
    return r


def nest_from_dict(d):
    n = Nest()
    for k in list(vars(n)):
        if k not in d:
            continue        # a field newer than the save keeps its default
        v = d[k]
        if k in _NEST_PAIRS:
            v = [tuple(c) for c in v]
        elif k == "keep":
            v = tuple(v)
        elif k == "ground":
            v = list(v)
        elif k == "rooms":
            v = [_room_from_dict(r) for r in v]
        elif k == "work":
            v = [tuple(c) for c in v]
        setattr(n, k, v)
    return n


def colony_to_dict(c):
    s = c.rng.getstate()
    return {"queen": ant_to_dict(c.queen),
            "workers": [ant_to_dict(a) for a in c.workers],
            "items": [dict(i) for i in c.items],
            "nest": nest_to_dict(c.nest) if c.nest else None,
            "grains": [list(g) for g in c.grains], "spoil": c.spoil, "lost": c.lost,
            "settle_acc": c.settle_acc, "version": c.version,
            "washed": c.washed, "slid": c.slid, "wash_acc": c.wash_acc,
            "brood": [dict(b) for b in c.brood], "born": c.born, "brood_acc": c.brood_acc,
            "food": c.food, "finds": c.finds,
            "foods": [dict(f) for f in c.foods], "food_next": c.food_next,
            "food_spawned": c.food_spawned, "food_expired": c.food_expired,
            "trail_follows": c.trail_follows, "trail_ignores": c.trail_ignores,
            "deaths_age": c.deaths_age, "deaths_hunger": c.deaths_hunger,
            "refuse_acc": c.refuse_acc,
            "dead_eggs": c.dead_eggs, "dead_larvae": c.dead_larvae,
            "dead_pupae": c.dead_pupae, "food_back": c.food_back,
            "food_in": c.food_in, "food_used": c.food_used, "food_over": c.food_over,
            "food_in_d": c.food_in_d, "food_use_d": c.food_use_d,
            "food_dropped": c.food_dropped,
            "shelter": c.shelter, "shelter_t": c.shelter_t, "brave": c.brave,
            "rain_plug": c.rain_plug, "plug_hold": c.plug_hold, "plugs": c.plugs,
            "shelters": c.shelters,
            "room_fails": c.room_fails, "pupae_moved": c.pupae_moved, "room_acc": c.room_acc,
            "number": c.number, "peak": c.peak, "start_t": c.start_t, "t": c.t,
            "rng": [s[0], list(s[1]), s[2]]}


def colony_from_dict(d, world):
    c = Colony.__new__(Colony)
    c.world = world
    c.events = Events()
    c.queen = ant_from_dict(d["queen"])
    c.workers = [ant_from_dict(a) for a in d["workers"]]
    c.items = [dict(i) for i in d["items"]]
    c.nest = nest_from_dict(d["nest"]) if d["nest"] else None
    c.grains = [list(g) for g in d["grains"]]
    c.spoil = d["spoil"]
    c.lost = d["lost"]
    c.settle_acc = d["settle_acc"]
    c.washed = d.get("washed", 0)
    c.slid = d.get("slid", 0)
    c.wash_acc = d.get("wash_acc", 0.0)
    c.version = d["version"]
    c.brood = [dict(b) for b in d.get("brood", [])]
    for b in c.brood:
        b["hunger"] = b.get("hunger", 0.0)
        b["neglect"] = b.get("neglect", 0.0)
    c.born = d.get("born", 0)
    c.brood_acc = d.get("brood_acc", 0.0)
    c.brood_rev = 0
    c.food = d.get("food", 0.0)
    c.foods = [dict(f) for f in d.get("foods", [])]
    c.food_next = d.get("food_next", C.FOOD_EVERY_S)
    c.food_spawned = d.get("food_spawned", 0)
    c.food_expired = d.get("food_expired", 0)
    c.trail_follows = d.get("trail_follows", 0)
    c.trail_ignores = d.get("trail_ignores", 0)
    c.finds = d.get("finds", 0)
    c.deaths_age = d.get("deaths_age", 0)
    c.deaths_hunger = d.get("deaths_hunger", 0)
    c.refuse_acc = d.get("refuse_acc", 0.0)
    c.dead_eggs = d.get("dead_eggs", 0)
    c.dead_larvae = d.get("dead_larvae", 0)
    c.dead_pupae = d.get("dead_pupae", 0)
    c.food_back = d.get("food_back", 0.0)
    c.food_in = d.get("food_in", 0.0)
    c.food_used = d.get("food_used", 0.0)
    c.food_over = d.get("food_over", 0.0)
    c.food_in_d = d.get("food_in_d", 0.0)
    c.food_use_d = d.get("food_use_d", 0.0)
    c.food_dropped = d.get("food_dropped", 0)
    c.shelter = d.get("shelter", False)
    c.shelter_t = d.get("shelter_t", 0.0)
    c.brave = d.get("brave", False)
    c.rain_plug = d.get("rain_plug", False)
    c.plug_hold = d.get("plug_hold", 0.0)
    c.plugs = d.get("plugs", 0)
    c.shelters = d.get("shelters", 0)
    c.weather_init()
    c.refuse_rev = 0
    c.room_fails = d.get("room_fails", 0)
    c.pupae_moved = d.get("pupae_moved", 0)
    c.room_acc = d.get("room_acc", 0.0)
    c.number = d.get("number", 1)
    c.peak = d.get("peak", sum(1 for a in c.workers if a.role != "test"))
    c.start_t = d.get("start_t", 0.0)
    c.t = d.get("t", 0.0)
    s = d["rng"]
    c.rng = random.Random()
    c.rng.setstate((s[0], tuple(s[1]), s[2]))
    c.nav = Nav(world)
    c.trails = Trails(world)
    return c


def snapshot(world, colony, sim_time, end_left=0.0, summary=None):
    return {"format": FORMAT, "module": "antfarm", "sim_time": sim_time,
            "world": world.to_state(), "colony": colony_to_dict(colony),
            "end_left": end_left, "summary": dict(summary) if summary else None}


def end_of(d):
    """(end_left, summary) of a save; (0.0, None) when it has none."""
    s = d.get("summary")
    return float(d.get("end_left", 0.0)), dict(s) if s else None


def restore(d):
    if d.get("format") != FORMAT or d.get("module") != "antfarm":
        raise ValueError("not an ant farm save of this format")
    world = World.from_state(d["world"])
    colony = colony_from_dict(d["colony"], world)
    return world, colony, float(d["sim_time"])
