"""Save state of the ant farm as plain data (no pygame)."""
import random

from . import config as C
from .ants import Ant
from .colony import Colony, Queen
from .events import Events
from . import aphids as AP
from . import creatures as CR
from . import earthworm as EW
from . import alarm as AL
from . import spider as SP
from . import bigprey as BP
from . import flight as FL
from . import flood as FO
from . import intruder as IN
from . import water as WA
from . import winged as WG
from . import food as FD
from . import mouths as MO
from . import queens as QN
from . import store as ST
from . import traits as TR
from . import workers as WK
from .nav import Nav
from .nest import Nest
from .rooms import new_cache as new_grow_cache
from .trails import Trails
from .world import World

FORMAT = 1
TUPLE_FIELDS = {"normal", "prev_n", "site", "shed_at", "target", "stand"}
# New slots added by later blocks go here with a default, so old saves still load.
ANT_DEFAULTS = {"age": 0.0, "small": False, "reserve": 1.0, "laid": 0, "eaten": 0,
                "next_lay": 0.0, "sealed_t": 0.0,
                "task": "", "timer": 0.0, "target": None, "carrying": None,
                "role": None, "role_t": 0.0, "hunger": 0.0, "life_d": None,
                "held": None, "room": 0, "alone_t": 0.0, "cause": "",
                "liberty": 0.0, "trail_t": 0.0, "trail_wait": 0.0,
                "prev_n": None, "reach": 0.0, "side": 0,
                "crop": 0.0, "share_t": 0.0, "share_food": False, "asks": 0,
                "far": 0.0, "prey_left": 0.0, "walk_at": 0.0, "keen": False,
                "climb": 0.0, "perch": -1, "climb_to": 0.0, "climb_t": 0.0,
                "emerge": 0.0, "stand": None, "whom": 0,
                "thirst": 0.0, "sip": 0.0, "over": None, "load": None,
                "pot": None}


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
        elif name in ("held", "load") and v is not None:
            v = dict(v)
        setattr(a, name, v)
    if a.prev_n is None:                           # a save from before pose_flips
        a.prev_n = a.normal
    ST.carried(a)                                  # a load from before pieces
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
    d["exits"] = [_exit_to_dict(e) for e in n.exits]
    d["spurs"] = [dict(sp, cells=[list(c) for c in sp["cells"]]) for sp in n.spurs]
    d["ground"] = list(d["ground"])
    d["rooms"] = [_room_to_dict(r) for r in n.rooms]
    d["work"] = [list(c) for c in n.work]
    return d


def _exit_to_dict(e):
    d = dict(e)
    d["cells"] = [list(c) for c in e["cells"]]
    d["plug"] = [list(c) for c in e["plug"]]
    d["keep"] = list(e["keep"])
    if "lip" in e:
        d["lip"] = list(e["lip"])
    return d


def _exit_from_dict(d):
    e = dict(d)
    e["cells"] = [tuple(c) for c in d["cells"]]
    e["plug"] = [tuple(c) for c in d["plug"]]
    e["keep"] = tuple(d["keep"])
    if "lip" in d:
        e["lip"] = tuple(d["lip"])
    return e


def _room_to_dict(r):
    d = dict(r)
    d["cells"] = [list(c) for c in r["cells"]]
    d["floor"] = [list(c) for c in r["floor"]]
    if "seed" in r:
        d["seed"] = list(r["seed"])
    if "half" in r:
        d["half"] = list(r["half"])
    return d


def _room_from_dict(d):
    r = dict(d)
    r["cells"] = [tuple(c) for c in d["cells"]]
    r["floor"] = [tuple(c) for c in d["floor"]]
    if "seed" in d:
        r["seed"] = tuple(d["seed"])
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
        elif k == "exits":
            v = [_exit_from_dict(e) for e in v]
        elif k == "work":
            v = [tuple(c) for c in v]
        elif k == "spurs":
            v = [dict(sp, cells=[tuple(c) for c in sp["cells"]]) for sp in v]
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
            "pose_flips": c.pose_flips,
            "aphid_dew": list(c.aphid_dew), "climbs": c.climbs, "milks": c.milks,
            "scouts": c.scouts, "far_loads": c.far_loads, "reach_now": c.reach_now, "reach_last": c.reach_last,
            "reach_t": c.reach_t,
            "share_acc": c.share_acc, "shares": c.shares, "share_food": c.share_food,
            "share_others": c.share_others, "asks": c.asks,
            "nurse_feeds": c.nurse_feeds, "queen_feeds": c.queen_feeds,
            "nurse_food": c.nurse_food,
            "queen_walks": c.queen_walks, "prey_fed": c.prey_fed, "prey_food": c.prey_food,
            "brood": [dict(b) for b in c.brood], "born": c.born, "brood_acc": c.brood_acc,
            "food": c.food, "pieces": [dict(p) for p in c.pieces], "honey": c.honey,
            "full_s": c.full_s, "pot_fills": c.pot_fills, "pot_drinks": c.pot_drinks,
            "finds": c.finds,
            "foods": [dict(f) for f in c.foods], "food_next": c.food_next,
            "food_spawned": c.food_spawned, "food_expired": c.food_expired,
            "trail_follows": c.trail_follows, "trail_ignores": c.trail_ignores,
            "deaths_age": c.deaths_age, "deaths_hunger": c.deaths_hunger,
            "deaths_spider": c.deaths_spider, "deaths_beetle": c.deaths_beetle,
            "refuse_acc": c.refuse_acc,
            "dead_eggs": c.dead_eggs, "dead_larvae": c.dead_larvae,
            "dead_pupae": c.dead_pupae, "food_back": c.food_back,
            "food_in": c.food_in, "food_used": c.food_used, "food_over": c.food_over,
            "food_in_d": c.food_in_d, "food_use_d": c.food_use_d,
            "food_dropped": c.food_dropped,
            "shelter": c.shelter, "shelter_t": c.shelter_t, "brave": c.brave,
            "flight_year": c.flight_year,
            "extra_queens": [ant_to_dict(q) for q in c.extra_queens],
            "queens_back": c.queens_back, "queens_lost": c.queens_lost,
            "laid_gone": c.laid_gone, "heirs": c.heirs,
            "winged": WG.saved(c), "winged_year": c.winged_year, "winged_set": c.winged_set, "winged_t": c.winged_t,
            "winged_out": c.winged_out, "winged_lost": c.winged_lost,
            "flood": dict(c.flood) if c.flood else None, "flood_year": c.flood_year,
            "floods": c.floods, "flood_carried": c.flood_carried,
            "rain_plug": c.rain_plug, "plug_hold": c.plug_hold, "plugs": c.plugs,
            "shelters": c.shelters,
            "room_fails": c.room_fails, "exit_fails": c.exit_fails, "exit_wait": c.exit_wait, "backfills": c.backfills, "fill_wait": c.fill_wait, "pupae_moved": c.pupae_moved, "room_acc": c.room_acc,
            "warm": c.warm, "home_moves": c.home_moves, "brood_carried": c.brood_carried,
            "number": c.number, "peak": c.peak, "start_t": c.start_t, "t": c.t,
            "traits": dict(c.traits),
            "rng": [s[0], list(s[1]), s[2]]}


def keen_by(i, share=C.KEEN_SHARE):
    """Keen digger by hatch order (no random draw): KEEN_SHARE of workers, spread evenly."""
    return (i * C.KEEN_STEP + 0.5) % 1 < share


def colony_from_dict(d, world):
    c = Colony.__new__(Colony)
    c.world = world
    c.traits_saved = bool(d.get("traits"))
    c.traits = TR.fill(d.get("traits") or {}, world.seed)
    c.events = Events()
    c.queen = ant_from_dict(d["queen"])
    c.look_rng = random.Random(world.seed * 7919 + 17 + c.queen.laid)
    c.workers = [ant_from_dict(a) for a in d["workers"]]
    for i, a in enumerate(c.workers):
        if a.side == 0 and a.role != "test":       # a save from before phase 8 fix 5
            a.side = 1 if i % 2 == 0 else -1
        if "keen" not in d["workers"][i] and a.role != "test":    # a save from before keen diggers
            a.keen = keen_by(i, c.traits["keen_share"])
        if a.carrying == "crop" and a.crop <= 0:   # a save from before phase 9
            a.crop = C.FOOD_LOAD
    c.items = [dict(i) for i in d["items"]]
    c.nest = nest_from_dict(d["nest"]) if d["nest"] else None
    c.grains = [list(g) for g in d["grains"]]
    c.spoil = d["spoil"]
    c.lost = d["lost"]
    c.settle_acc = d["settle_acc"]
    c.washed = d.get("washed", 0)
    c.slid = d.get("slid", 0)
    c.wash_acc = d.get("wash_acc", 0.0)
    c.pose_flips = d.get("pose_flips", 0)
    AP.setup(c)
    CR.init(c)
    WA.init(c)
    FO.init(c)
    c.flood = dict(d["flood"]) if d.get("flood") else None
    for k in ("flood_year", "floods", "flood_carried"):
        setattr(c, k, d.get(k, 0))
    SP.init(c)
    BP.init(c)
    IN.init(c)
    EW.init(c)
    FL.init(c)
    c.flight_year = d.get("flight_year", 0)
    WG.init(c)
    QN.init(c)
    c.extra_queens = [ant_from_dict(q) for q in d.get("extra_queens", [])]
    c.queens_back = d.get("queens_back", 0)
    c.queens_lost = d.get("queens_lost", 0)
    c.laid_gone = d.get("laid_gone", 0)
    c.heirs = d.get("heirs", 0)
    for k in ("winged_year", "winged_set", "winged_t", "winged_out", "winged_lost"):
        setattr(c, k, d.get(k, getattr(c, k)))
    c.winged = [WG.from_dict(a) for a in d.get("winged", [])]
    if c.nest is not None and c.nest.burrow() is not None:
        c.nest.burrow()["fill"] = True      # its beetle is gone
    AL.init(c)
    dew = d.get("aphid_dew")
    c.aphid_dew = [float(v) for v in dew] if dew is not None and len(dew) == len(c.clusters) \
        else [float(C.APHID_DEW_MAX)] * len(c.clusters)
    c.climbs = d.get("climbs", 0)
    c.milks = d.get("milks", 0)
    c.scouts = d.get("scouts", 0)
    c.far_loads = d.get("far_loads", 0)
    c.dug_keen = c.dug_by = 0
    c.reach_now = d.get("reach_now", 0)
    c.reach_last = d.get("reach_last", 0)
    c.reach_t = d.get("reach_t", 0.0)
    c.share_acc = d.get("share_acc", 0.0)
    c.shares = d.get("shares", 0)
    c.share_food = d.get("share_food", 0.0)
    c.share_others = d.get("share_others", 0.0)
    c.nurse_feeds = d.get("nurse_feeds", 0)
    c.queen_feeds = d.get("queen_feeds", 0)
    c.nurse_food = d.get("nurse_food", 0.0)
    c.queen_walks = d.get("queen_walks", 0)
    c.prey_fed = d.get("prey_fed", 0)
    c.prey_food = d.get("prey_food", 0.0)
    c.feed_cover, c.cover_need_d, c.cover_given_d = 1.0, 0.0, 0.0   # recomputed, not saved
    c.asks = d.get("asks", 0)
    c.relax_cols, c.relax_acc, c.relaxed = set(), 0.0, 0
    c.relax_busy, c.relax_busy_t = set(), 0.0
    c.version = d["version"]
    c.brood = [dict(b) for b in d.get("brood", [])]
    for b in c.brood:
        b["hunger"] = b.get("hunger", 0.0)
        b["neglect"] = b.get("neglect", 0.0)
    c.born = d.get("born", 0)
    c.brood_acc = d.get("brood_acc", 0.0)
    c.brood_rev = 0
    c.larder()
    c.full_s = d.get("full_s", 0.0)
    c.pot_fills = d.get("pot_fills", 0)
    c.pot_drinks = d.get("pot_drinks", 0)
    c.foods = [dict(f) for f in d.get("foods", [])]
    FD.reindex(c)
    c.food_next = d.get("food_next", C.FOOD_EVERY_S)
    c.food_spawned = d.get("food_spawned", 0)
    c.food_expired = d.get("food_expired", 0)
    c.trail_follows = d.get("trail_follows", 0)
    c.trail_ignores = d.get("trail_ignores", 0)
    c.finds = d.get("finds", 0)
    c.deaths_age = d.get("deaths_age", 0)
    c.deaths_hunger = d.get("deaths_hunger", 0)
    c.deaths_spider = d.get("deaths_spider", 0)
    c.deaths_beetle = d.get("deaths_beetle", 0)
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
    c.exit_fails = d.get("exit_fails", 0)
    c.exit_wait = d.get("exit_wait", 0.0)
    c.backfills = d.get("backfills", 0)
    c.fill_wait = d.get("fill_wait", 0.0)
    c.pupae_moved = d.get("pupae_moved", 0)
    c.warm = d.get("warm", False)
    c.home_moves = d.get("home_moves", 0)
    c.brood_carried = d.get("brood_carried", 0)
    c.home_acc = 0.0
    c.home_wait = 0.0
    c.room_acc = d.get("room_acc", 0.0)
    c.grow_cache = new_grow_cache()       # rebuilt from the cells, marks start empty
    c.number = d.get("number", 1)
    c.peak = d.get("peak", sum(1 for a in c.workers if a.role != "test"))
    c.start_t = d.get("start_t", 0.0)
    c.t = d.get("t", 0.0)
    s = d["rng"]
    c.rng = random.Random()
    c.rng.setstate((s[0], tuple(s[1]), s[2]))
    c.nav = Nav(world)
    c.trails = Trails(world)
    rng_x = WK.forage_range(c)
    for a in c.workers:
        if a.reach <= 0 and a.task in ("search", "trail"):   # a save from before fix 5
            a.reach = float(rng_x)
    if "pieces" in d:
        c.pieces = [dict(p) for p in d["pieces"]]
        c.pots = [a for a in c.workers if a.pot is not None]
        c.loose = max(0.0, d.get("honey", 0.0) - sum(a.pot for a in c.pots))
        c._food = None
    else:                 # a save from before pieces
        ST.from_number(c, d.get("food", 0.0))
    MO.on_load(c)         # before relax_all: it lowers the heaps over the entrance mouths
    c.relax_all()
    return c


def snapshot(world, colony, sim_time, end_left=0.0, summary=None, news=()):
    return {"format": FORMAT, "module": "antfarm", "sim_time": sim_time,
            "world": world.to_state(), "colony": colony_to_dict(colony),
            "end_left": end_left, "summary": dict(summary) if summary else None,
            "news": [dict(n) for n in news]}


def news_of(d):
    """The event sign's news in a save."""
    return [{"t": n["t"], "text": str(n["text"])} for n in d.get("news") or []]


def end_of(d):
    """(end_left, summary) of a save; (0.0, None) when it has none."""
    s = d.get("summary")
    return float(d.get("end_left", 0.0)), dict(s) if s else None


# Older, smaller saves (400x240) are carried into the middle of the current world: every
# saved position moves by (OX, OY). The tables list, per owner of the field, what moves.
# SHIFT_X: a column (x only). SHIFT_Y: a row. SHIFT_PAIRS: a cell (x, y) or a list of cells.
# NOT_COORD: everything else (headings, speeds, timers, counters, indexes, flags). A new
# field must be put in one of them: tests/test_migrate.py fails until it is.
OLD_W, OLD_H = 400, 240

SHIFT_X = {
    "ant": ("x",),
    "queen": ("x", "fx", "sx", "lx", "dx"),
    "nest": ("x0", "x1", "back"),
    "room": ("near", "far"),
    "item": ("x",), "food": ("x",),
}
SHIFT_Y = {
    "ant": ("y",),
    "queen": ("y", "fy", "sy", "ly"),
    "nest": ("base", "ctop", "plug_below"),
    "room": ("floor_y", "near_y", "far_y"),
    "item": ("y",), "food": ("y",),
}
SHIFT_PAIRS = {
    "ant": ("stand", "over"),       # target is task dependent, see _shift_target
    "queen": ("site", "shed_at", "target"),
    "nest": ("shaft", "chamber", "plug", "floor", "todo", "work"),
    "room": ("cells", "floor", "seed"),
}
SPECIAL = {                         # moved by code in migrate()
    "ant": ("target",),
    "nest": ("keep", "ground"),
    "grain": ("x", "y"),            # [x, y, shade]
}
NOT_COORD = {
    "ant": ("kind", "heading", "dir", "frame", "normal", "speed", "acc", "pause", "bout",
            "hist", "hface", "vface", "age", "small", "task", "timer", "carrying", "role",
            "role_t", "hunger", "life_d", "held", "room", "liberty", "trail_t", "trail_wait",
            "reach", "side", "keen", "prev_n", "crop", "share_t", "share_food", "asks", "far", "prey_left",
            "climb", "perch", "climb_to", "climb_t", "emerge", "whom", "thirst", "sip",
            "load", "pot"),
    "queen": ("phase", "side", "winged", "wing_frame", "extra", "delay", "t", "task_speed",
              "reserve", "laid", "eaten", "next_lay", "sealed_t", "alone_t", "cause",
              "walk_at"),
    "nest": ("side", "shift", "dug", "opened", "rooms", "home", "home_to",
             "exits", "spurs"),   # 400x240 saves predate exits and spurs; their cells are never shifted
    "room": ("kind", "side", "path", "done", "tunnel", "shape", "half", "target",
             "wanted"),
    "item": ("kind", "t", "dumped", "dir", "small", "queen", "fallen", "extra"),
    "food": ("kind", "left", "t", "dropped", "dir"),
    "brood": ("stage", "age", "fed", "pile", "small", "hunger", "neglect", "up",
              "shape", "flip", "tone", "spot", "order", "stray", "stray_at"),
}
# Tasks whose worker target is a cell; "carry" has (column, -1); "move" has (index, -1);
# a target left over from an earlier task is not read before the task sets it again.
CELL_TASKS = ("go", "face", "dig", "cut", "plug", "corner", "settle")


def _pair(v, ox, oy):
    return None if v is None else [v[0] + ox, v[1] + oy]


def _shift_target(task, t, ox, oy):
    if t is None:
        return None
    if task in CELL_TASKS:
        return [t[0] + ox, t[1] + oy]
    if task == "carry":
        return [t[0] + ox, t[1]]
    return list(t)


def _shift_owner(obj, owner, ox, oy):
    for k in SHIFT_X.get(owner, ()):
        if k in obj:
            obj[k] = obj[k] + ox
    for k in SHIFT_Y.get(owner, ()):
        if k in obj:
            obj[k] = obj[k] + oy
    for k in SHIFT_PAIRS.get(owner, ()):
        v = obj.get(k)
        if v is None:
            continue
        if not v or isinstance(v[0], (list, tuple)):      # a list of cells (maybe empty)
            obj[k] = [[c[0] + ox, c[1] + oy] for c in v]
        else:
            obj[k] = _pair(v, ox, oy)


def migrate(d):
    """A 400x240 save as a save of the current world size: the old land in the middle (at
    OX, OY), the rest from the seed, every position shifted. Works on and returns d."""
    ow = d["world"]
    ox, oy = (C.GRID_W - OLD_W) // 2, C.GRID_H - OLD_H
    world = World.carried(ow, ox, oy)
    d["world"] = world.to_state()
    col = d["colony"]
    for a in [col["queen"]] + col["workers"]:
        owner = "queen" if a["cls"] == "queen" else "ant"
        task = a.get("task", "")
        if owner == "ant":
            a["target"] = _shift_target(task, a.get("target"), ox, oy)
        _shift_owner(a, owner, ox, oy)
    for key, owner in (("items", "item"), ("foods", "food")):
        for it in col[key]:
            _shift_owner(it, owner, ox, oy)
    col["grains"] = [[g[0] + ox, g[1] + oy] + list(g[2:]) for g in col["grains"]]
    n = col["nest"]
    if n is not None:
        _shift_owner(n, "nest", ox, oy)
        n["keep"] = [n["keep"][0] + ox, n["keep"][1] + ox]
        ground = list(world.surface)
        ground[ox:ox + OLD_W] = [g + oy for g in n["ground"]]
        n["ground"] = ground
        for r in n["rooms"]:
            _shift_owner(r, "room", ox, oy)
    return d


def restore(d):
    if d.get("format") != FORMAT or d.get("module") != "antfarm":
        raise ValueError("not an ant farm save of this format")
    w = d.get("world") or {}
    if (w.get("w"), w.get("h")) == (OLD_W, OLD_H) and (C.GRID_W, C.GRID_H) != (OLD_W, OLD_H):
        d = migrate(d)
    world = World.from_state(d["world"])
    colony = colony_from_dict(d["colony"], world)
    return world, colony, float(d["sim_time"])
