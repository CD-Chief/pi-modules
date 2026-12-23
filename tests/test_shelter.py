from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import rooms as RM
from modules.antfarm import shelter as SH
from modules.antfarm import state as ST
from modules.antfarm import world as W
from modules.antfarm import workers as WK
from modules.antfarm.director import Director
from modules.antfarm.events import Events
from modules.antfarm.nest import plug_open_column

from test_opening import fast, opened_colony

_CACHE = {}


def colony(monkeypatch, seed=1):
    """An opened colony (built once per seed, then copied through a save round trip)."""
    fast(monkeypatch)
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    if seed not in _CACHE:
        w, col = opened_colony(seed)
        _CACHE[seed] = (w.to_state(), ST.colony_to_dict(col))
    ws, cd = _CACHE[seed]
    w = W.World.from_state(ws)
    col = ST.colony_from_dict(cd, w)
    col.food = C.FOOD_MAX
    for a in col.workers:
        a.life_d = 1e6
        a.hunger = 0.0
    return w, col


def rain(col, r, strength=None, state="rain", wind=0.0):
    col.set_weather(state, r if strength is None else strength, r, wind)


def run(col, seconds, each=None):
    for _ in range(int(seconds / 0.5)):
        if each:
            each(col)
        col.update(0.5)


def tops_solid(col):
    return [col.world.is_solid(x, y) for x, y in SH.plug_tops(col.nest)]


# Step 1: shelter

def test_no_shelter_before_open(monkeypatch):
    fast(monkeypatch)
    import random
    from modules.antfarm.colony import Colony
    w = W.World(3)
    col = Colony(w, random.Random(3))
    rain(col, 0.9)
    for _ in range(200):
        col.update(0.5)
        if col.nest is not None and col.nest.opened:
            break
        assert not col.shelter and col.shelters == 0


def test_start_hold_end(monkeypatch):
    w, col = colony(monkeypatch)
    rain(col, 0.3)
    run(col, 1)
    assert col.shelter and col.shelters == 1
    rain(col, 0.15)
    run(col, 5)
    assert col.shelter
    rain(col, 0.05)
    run(col, 1)
    assert not col.shelter
    rain(col, 0.3)
    run(col, 1)
    assert col.shelter and col.shelters == 2


def test_recall(monkeypatch):
    w, col = colony(monkeypatch)
    born = [a for a in col.workers if a.role != "test"]
    assert len(born) >= 3
    cx = WK.entrance_x(col.nest)
    x = cx + WK.forage_range(col) // 2
    y = w.surface[x] - 1
    s, c, d = born[0], born[1], born[2]
    for a in (s, c, d):
        a.x, a.y = x, y
        a.role_t = 1e9
    s.role, s.task, s.carrying = "forage", "search", None
    c.role, c.task, c.carrying = "forage", "home", "seed"
    d.role, d.task, d.carrying = "clean", "dump", "husk"
    for a in born[3:]:
        a.carrying = None
    n_items = len(col.items)
    rain(col, 0.3)
    SH.step(col, 0.5)
    assert s.task == "home"
    assert c.task == "home" and c.carrying == "seed"
    assert d.carrying is None and d.task == "home"
    assert len(col.items) == n_items + 1
    assert col.items[-1]["y"] < w.surface[col.items[-1]["x"]]


def test_no_one_goes_out(monkeypatch):
    w, col = colony(monkeypatch)
    rain(col, 0.3)
    run(col, 1)
    born = [a for a in col.workers if a.role != "test"]
    for i, a in enumerate(born):
        a.role, a.role_t, a.task = ("forage", "clean")[i % 2], 1e9, ""
    col.items.append({"kind": "husk", "x": col.nest.floor[0][0], "y": col.nest.floor[0][1]})
    col.refuse_rev += 1

    def check(col):
        for a in born:
            assert a.task not in ("out", "search", "trail", "dump")
    run(col, 200, check)


def test_cap_and_restart(monkeypatch):
    w, col = colony(monkeypatch)
    monkeypatch.setattr(C, "SHELTER_MAX_S", 50.0)
    rain(col, 0.5)
    run(col, 60)
    assert not col.shelter and col.brave and col.shelters == 1
    run(col, 30)
    assert not col.shelter
    rain(col, 0.05)
    run(col, 1)
    assert not col.brave
    rain(col, 0.5)
    run(col, 1)
    assert col.shelter and col.shelters == 2


def test_hunger_ends_it(monkeypatch):
    w, col = colony(monkeypatch)
    rain(col, 0.3)
    run(col, 1)
    assert col.shelter
    col.food = 0.0
    next(a for a in col.workers if a.role != "test").hunger = 0.8
    SH.step(col, 0.5)
    assert not col.shelter and col.brave


# Step 2: plug

def all_inside(col):
    for a in col.workers:
        if a.role != "test" and a.task not in ("plug", "unplug"):
            WK.go_home(a, col)
            a.role, a.role_t = "idle", 1e9


def test_storm_plugs_and_unplugs(monkeypatch):
    w, col = colony(monkeypatch)
    n_tops = len(SH.plug_tops(col.nest))
    all_inside(col)
    rain(col, 0.9)
    for _ in range(1200):
        col.update(0.5)
        for a in col.workers:            # a plug cell never buries an ant
            assert not w.is_solid(a.x, a.y)
        if all(tops_solid(col)):
            break
    assert all(tops_solid(col)) and col.rain_plug
    assert not plug_open_column(w, col.nest)
    assert col.plugs == n_tops
    assert R.decide(col)["dig"] in (0.0, C.DIG_ROOM_STIM)
    run(col, 20)
    assert all(tops_solid(col))             # nobody digs it while the shelter holds
    grains = len(col.grains) + col.spoil + col.lost
    rain(col, 0.0, state="clear")
    run(col, C.PLUG_HOLD_S - 10)
    assert all(tops_solid(col))
    for _ in range(1200):
        col.update(0.5)
        if not col.rain_plug:
            break
    assert not col.rain_plug and plug_open_column(w, col.nest)
    assert not any(tops_solid(col))
    assert len(col.grains) + col.spoil + col.lost >= grains + n_tops
    for a in col.workers:
        if a.role != "test":
            a.role, a.role_t, a.task = "forage", 1e9, ""
    outside = []
    run(col, 300, lambda c: outside.extend(a for a in c.workers if a.y < w.surface[a.x]))
    assert outside


def test_forager_outside_blocks_plug(monkeypatch):
    w, col = colony(monkeypatch)
    all_inside(col)
    stay = next(a for a in col.workers if a.role != "test")
    x = WK.entrance_x(col.nest) + WK.forage_range(col) // 2

    def keep(col):
        stay.x, stay.y = x, w.surface[x] - 1
        stay.task, stay.role, stay.carrying, stay.held = "rest", "idle", None, None
        stay.timer = 1e9
    rain(col, 0.9)
    run(col, 400, keep)
    assert not any(tops_solid(col)) and col.plugs == 0


def test_dig_role_leaves_rain_plug(monkeypatch):
    w, col = colony(monkeypatch)
    x, y = SH.plug_tops(col.nest)[0]
    w.set_cell(x, y, W.SPOIL, W.spoil_shade(W.TOPSOIL))
    col.rain_plug = True
    col.shelter = True
    st = R.decide(col)
    assert st["dig"] in (0.0, C.DIG_ROOM_STIM)
    assert st["dig"] != R.plug_solid_share(col) or st["dig"] == 0.0


def test_light_rain_no_plug(monkeypatch):
    w, col = colony(monkeypatch)
    all_inside(col)
    rain(col, 0.6, strength=0.4)
    run(col, 300)
    assert col.shelter and not col.rain_plug and col.plugs == 0


def test_worker_in_top_cell_waits(monkeypatch):
    w, col = colony(monkeypatch)
    all_inside(col)
    stay = next(a for a in col.workers if a.role != "test")
    tops = SH.plug_tops(col.nest)

    def keep(col):
        if stay.task in ("plug", "unplug"):
            WK.go_home(stay, col)
        stay.x, stay.y = tops[0]
        stay.task, stay.role, stay.timer = "rest", "idle", 1e9
    rain(col, 0.9)
    run(col, 300, keep)
    assert not w.is_solid(*tops[0]) or not (stay.x, stay.y) == tops[0]
    assert col.plugs == 0


# Step 3: events and save

def test_events_once_per_edge(monkeypatch):
    w, col = colony(monkeypatch)
    seen = []
    emit = col.events.emit
    col.events.emit = lambda k, x, y, ant=None: (seen.append(k), emit(k, x, y, ant))
    rain(col, 0.9, wind=0.9)
    run(col, 10)
    assert seen.count("rain") == 1 and seen.count("storm") == 1 and seen.count("wind") == 1
    rain(col, 0.05, state="clear")
    run(col, 2)
    rain(col, 0.9, wind=0.9)
    run(col, 2)
    assert seen.count("rain") == 2 and seen.count("storm") == 2 and seen.count("wind") == 2


def test_storm_preempts():
    for k in ("rain", "storm", "wind", "plug", "unplug"):
        assert k in C.CAM_EVENTS
    d, e = Director(), Events()
    e.t = 100.0
    e.emit("dig", 50, 100)
    d.step(100.0, e, lambda a: True)
    assert d.kind == "dig"
    e.t = 101.0
    e.emit("storm", 200, 120)
    d.step(101.0, e, lambda a: True)     # inside the hold: the storm cuts the dig short
    assert d.kind == "storm"


def test_room_digging_in_storm(monkeypatch):
    w, col = colony(monkeypatch)
    site = None
    while site is None:
        site = RM.plan_room(w, col.nest, col.rng)
    col.nest.rooms.append(site)
    col.nest.work = RM.work_cells(w, site)
    assert RM.has_work(w, col.nest)
    for a in col.workers:
        if a.role != "test":
            a.role_t = 0.0
            if a.carrying is None:      # a carrier keeps its task: food in a crop is
                WK.go_home(a, col)      # unloaded first, refuse goes to the corner
                a.role = "dig"
    rain(col, 0.9)
    for _ in range(1200):
        col.update(0.5)
        if col.rain_plug:
            break
    assert col.rain_plug
    assert R.decide(col)["dig"] == 0.0
    run(col, 600)
    born = [a for a in col.workers if a.role != "test"]
    # Food in a crop is allowed only while the ant is on its way home.
    assert not any(a.task == "carry" or a.carrying == "spoil" for a in born)
    assert all(a.task == "home" for a in born if a.carrying is not None)
    rain(col, 0.0, state="clear")
    for _ in range(int((C.PLUG_HOLD_S + 600) / 0.5)):
        col.update(0.5)
        if not col.rain_plug:
            break
    assert not col.rain_plug and plug_open_column(w, col.nest)


def test_save_keeps_plug(monkeypatch):
    w, col = colony(monkeypatch)
    x, y = SH.plug_tops(col.nest)[0]
    for x, y in SH.plug_tops(col.nest):
        w.set_cell(x, y, W.SPOIL, W.spoil_shade(W.TOPSOIL))
    col.rain_plug, col.shelter, col.shelters, col.plugs = True, True, 1, 3
    d = ST.colony_to_dict(col)
    w2 = W.World.from_state(w.to_state())
    c2 = ST.colony_from_dict(d, w2)
    assert c2.rain_plug and c2.shelter and c2.plugs == 3 and c2.shelters == 1
    for a in c2.workers:
        if a.role != "test":
            a.role, a.task, a.role_t = "dig", "", 1e9
    rain(c2, 0.9)
    for _ in range(200):
        c2.update(0.5)
        assert all(w2.is_solid(x, y) for x, y in SH.plug_tops(c2.nest))


def test_old_save_loads(monkeypatch):
    w, col = colony(monkeypatch)
    d = ST.colony_to_dict(col)
    for k in ("shelter", "shelter_t", "brave", "rain_plug", "plug_hold", "plugs", "shelters"):
        d.pop(k)
    c2 = ST.colony_from_dict(d, W.World.from_state(w.to_state()))
    assert not c2.shelter and not c2.rain_plug and c2.plugs == 0
    assert c2.wx["state"] == "clear"
