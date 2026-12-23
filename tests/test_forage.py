import pytest

from modules.antfarm import config as C
from modules.antfarm import workers as WK

from test_opening import fast, opened_colony


def foragers(monkeypatch, seed=1, every=20.0):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    # Long runs at 20 s days: no deaths of age, or the finds stop.
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    monkeypatch.setattr(C, "FOOD_EVERY_S", every)
    col.traits["climb_p"] = 0.0                     # these tests' premise has no aphids
    monkeypatch.setattr(C, "APHID_DEW_S", 1e12)
    col.aphid_dew = [0.0] * len(col.aphid_dew)
    col.food = 0.0
    col.finds = 0
    col.food_next = 0.0
    for a in col.workers:
        a.role, a.role_t, a.task, a.carrying, a.crop = "forage", 1e9, "", None, 0.0
        a.life_d = 1e6
        a.emerge = 0.0           # a fresh hatch would stand still for EMERGE_S
    return w, col


def run(w, col, seconds, log, kinds=None):
    """Run; each new food carry must start next to an item that lost a load this update."""
    held = {id(a): a.carrying for a in col.workers}
    for _ in range(int(seconds / 0.5)):
        before = {id(it): (dict(it), it) for it in col.foods}
        col.update(0.5)
        assert 0 <= col.food <= C.FOOD_MAX
        for a in col.workers:
            assert 0 <= a.x < C.GRID_W
            # Food finds only: new workers may clean and carry refuse inside.
            if a.carrying in ("crop", "prey", "seed") and held.get(id(a)) is None:
                assert a.y < w.surface[a.x]
                hit = [old for old, it in before.values()
                       if abs(old["x"] - a.x) <= C.FOOD_TOUCH
                       and abs(old["y"] - a.y) <= C.FOOD_TOUCH
                       and (it not in col.foods or it["left"] < old["left"])]
                assert hit
                assert any(C.FOOD_KINDS[o["kind"]][2] == a.carrying for o in hit)
                if kinds is not None:
                    kinds.append((hit[0]["kind"], a.carrying))
                log.append(a.carrying)
            held[id(a)] = a.carrying
        assert all(it["left"] > 0 for it in col.foods)


def test_foragers_bring_food(monkeypatch):
    w, col = foragers(monkeypatch)
    log = []
    run(w, col, 600, log)
    # Food rises (new workers may nurse and spend some of it; starved larvae give some back).
    assert col.finds > 0 and 0 < col.food <= col.finds * C.FOOD_LOAD + col.food_back + 1e-9
    assert len(log) >= col.finds


def test_no_items_no_finds(monkeypatch):
    w, col = foragers(monkeypatch, every=1e12)
    col.foods = []
    col.food_next = 1e12
    log = []
    run(w, col, 10 * C.LIFE_DAY_S, log)
    assert log == [] and col.finds == 0


def test_items_capped(monkeypatch):
    w, col = foragers(monkeypatch, every=2.0)
    for _ in range(400):
        col.update(0.5)
        assert len(col.foods) <= C.FOOD_ITEMS_MAX


def test_kinds_and_prey_events(monkeypatch):
    w, col = foragers(monkeypatch, seed=2, every=10.0)
    prey = []
    emit = col.events.emit

    def spy(kind, x, y, ant=None):
        if kind == "prey":
            prey.append(ant)
        emit(kind, x, y, ant)
    col.events.emit = spy
    log = []
    kinds = []
    while len(log) < 200:
        run(w, col, 200, log, kinds)
    assert set(log) <= {"seed", "prey", "crop"}
    assert {"seed", "prey", "crop"} <= set(log)
    assert all(C.FOOD_KINDS[k][2] == c for k, c in kinds)
    assert prey and len(prey) >= log.count("prey")


@pytest.mark.parametrize("seed", [1, 2])
def test_far_surface_has_path_home(monkeypatch, seed):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    f = WK.chamber_field(col)
    cx = WK.entrance_x(col.nest)
    for x in (cx - WK.forage_range(col), cx + WK.forage_range(col)):
        x = min(C.GRID_W - 1, max(0, x))
        y = w.surface[x] - 1
        assert f.dist[y * C.GRID_W + x] >= 0


def test_full_store_lowers_forage(monkeypatch):
    w, col = foragers(monkeypatch)
    assert col.decide()["forage"] == 1.0
    col.food = C.FOOD_MAX
    assert col.decide()["forage"] == C.FORAGE_BASE


def test_repick_waits_for_unload(monkeypatch):
    w, col = foragers(monkeypatch, every=1e12)
    a = col.workers[0]
    WK.go_home(a, col)
    a.carrying, a.role_t = "crop", 0.0
    before = col.food
    col.pick_role(a)
    assert a.role == "forage" and a.task == "home" and a.carrying == "crop"
    for _ in range(2400):
        col.update(0.5)
        if a.carrying is None:
            break
    assert a.carrying is None
    assert col.finds >= 1
    assert col.food >= before + C.FOOD_LOAD - 1e-9 or col.food == C.FOOD_MAX or col.food_back
    a.role_t = 0.0
    col.pick_role(a)
    assert a.role_t > 0


class _Col:
    def __init__(self, n):
        self.workers = [None] * n


def test_forage_range_steps():
    assert WK.forage_range(_Col(10)) == 90
    assert WK.forage_range(_Col(60)) == 120
    assert WK.forage_range(_Col(64)) == 120
    assert WK.forage_range(_Col(150)) == 200
    assert WK.forage_range(_Col(400)) == 200


def test_search_no_turn_back(monkeypatch):
    """A searcher 400 cells out keeps walking: its heading is never forced toward the
    entrance and it never seeks the out field."""
    w, col = foragers(monkeypatch)
    col.foods = []
    cx = WK.entrance_x(col.nest)
    a = col.workers[0]
    col.workers = [a]
    sought = []
    monkeypatch.setattr(type(a), "seek", lambda self, *args: sought.append(True))
    x = cx + 400
    a.x, a.y = x, w.surface[x] - 1
    a.task, a.timer, a.heading, a.reach, a.trail_wait = "search", 1e6, 0, 0.0, 1e6
    a.hunger, a.crop = 0.0, 0.0
    for _ in range(600):
        WK._run_forage(a, 0.1, col)
        assert a.task == "search"
    assert not sought
    assert a.reach >= 380


def test_hungry_searcher_goes_home(monkeypatch):
    w, col = foragers(monkeypatch)
    col.foods = []
    cx = WK.entrance_x(col.nest)
    a = col.workers[0]
    x = cx + 200
    a.x, a.y = x, w.surface[x] - 1
    a.task, a.timer, a.trail_wait = "search", 1e6, 1e6
    a.hunger, a.crop, a.carrying = C.EAT_AT, 0.0, None
    # Store empty: nothing to eat at home, so it searches on.
    col.food = 0.0
    WK._run_forage(a, 0.1, col)
    assert a.task == "search"
    col.food = 1.0
    WK._run_forage(a, 0.1, col)
    assert a.task == "home"
    # With something in the crop it searches on; a trail follower also goes home.
    a.task, a.crop = "search", 0.01
    WK._run_forage(a, 0.1, col)
    assert a.task == "search"
    a.task, a.crop = "trail", 0.0
    WK._run_forage(a, 0.1, col)
    assert a.task == "home"


def test_home_from_far_edge(monkeypatch):
    w, col = foragers(monkeypatch)
    col.foods = []
    cx = WK.entrance_x(col.nest)
    a = col.workers[0]
    col.workers = [a]
    x = 1 if cx > C.GRID_W - 1 - cx else C.GRID_W - 2
    a.x, a.y = x, w.surface[x] - 1
    a.hunger, a.crop, a.carrying = 0.0, 0.0, None
    WK.go_home(a, col)
    assert a.task == "home"
    f = WK.chamber_field(col)
    assert f.dist[a.y * C.GRID_W + a.x] < C.NAV_MAX_DIST
    for _ in range(int(3000 / 0.5)):
        a.seek(0.5, w, col.rng, f.dist, a.speed)
        if WK.arrived(w, f.dist, a.x, a.y):
            break
    assert WK.arrived(w, f.dist, a.x, a.y)


class _Rng:
    def __init__(self, r):
        self.r = r

    def __getattr__(self, name):
        return getattr(self.r, name)


class _TripCol:
    def __init__(self, n, seed, cx=C.GRID_W // 2):
        import random
        self.workers = [None] * n
        self.rng = random.Random(seed)
        self.scouts = 0
        from modules.antfarm import traits as TR
        self.traits = TR.base()
        self.nest = _Nest(cx)


class _Nest:
    def __init__(self, cx):
        self.x0 = self.x1 = cx


def test_trip_draws():
    col = _TripCol(60, 7)
    a = WK.Ant("worker", 0, 0, 0, 1.0, col.rng)
    lo, hi = C.SEARCH_S
    for _ in range(2000):
        n = col.scouts
        WK.new_trip(a, col)
        assert a.reach == 0.0
        if col.scouts > n:
            assert lo * C.SCOUT_TIME[0] <= a.timer <= hi * C.SCOUT_TIME[1]
            assert a.far == 0.0 or C.SCOUT_FAR[0] / 2 <= a.far <= C.SCOUT_FAR[1]
        else:
            assert lo <= a.timer <= hi
            assert a.far == 0.0
    assert 180 <= col.scouts <= 320          # 9 to 16 percent


def test_scout_far_capped_by_edge(monkeypatch):
    """Entrance 100 cells from the left edge: a scout to the left has no room and is no
    scout trip; to the right its distance is drawn in SCOUT_FAR."""
    monkeypatch.setattr(C, "SIDE_KEEP", 1.0)
    col = _TripCol(60, 5, cx=100)
    col.traits["scout_p"] = 1.0
    a = WK.Ant("worker", 0, 0, 0, 1.0, col.rng)
    for _ in range(50):
        a.side = -1
        WK.new_trip(a, col)
        assert a.far == 0.0
        a.side = 1
        WK.new_trip(a, col)
        assert C.SCOUT_FAR[0] <= a.far <= C.SCOUT_FAR[1]


def test_scout_passes_food_until_far(monkeypatch):
    """A scout with far 300 walks past food 10 cells ahead and takes food past 300."""
    from modules.antfarm import food as FD
    w, col = foragers(monkeypatch)
    cx = WK.entrance_x(col.nest)
    a = col.workers[0]
    col.workers = [a]

    def step(self, dt, world, rng):
        self.x += 1
        self.y = world.surface[self.x] - 1

    monkeypatch.setattr(type(a), "update", step)
    near, far = cx + 60, cx + 320
    col.foods = [{"kind": "seed", "x": x, "y": w.surface[x] - 1, "left": 5, "t": 0.0}
                 for x in (near, far)]
    FD.reindex(col)
    x = cx + 50
    a.x, a.y = x, w.surface[x] - 1
    a.task, a.timer, a.heading, a.reach, a.trail_wait = "search", 1e6, 0, 0.0, 0.0
    a.hunger, a.crop, a.carrying, a.far = 0.0, 0.0, None, 300.0
    while a.task == "search" and a.x < far + 5:
        WK._run_forage(a, 0.1, col)
    assert a.task == "home" and a.carrying == "seed"
    assert a.x >= cx + 300 and a.far == 0.0
    assert col.foods[0]["left"] == 5


def test_side_split():
    col = _TripCol(60, 3)
    ants = [WK.Ant("worker", 0, 0, 0, 1.0, col.rng) for _ in range(20)]
    for i, a in enumerate(ants):
        a.side = 1 if i % 2 == 0 else -1
    right = 0
    for k in range(200):
        a = ants[k % 20]
        WK.new_trip(a, col)
        right += a.side > 0
    assert 70 <= right <= 130


def test_search_heading_from_side(monkeypatch):
    w, col = foragers(monkeypatch)
    cx = WK.entrance_x(col.nest)
    a = col.workers[0]
    x = col.nest.keep[1] + 3                 # came out right of the entrance
    a.x, a.y = x, w.surface[x] - 1
    a.task, a.timer, a.side = "out", 0.0, 1
    monkeypatch.setattr(C, "SIDE_KEEP", 1.0)
    WK._run_forage(a, 0.01, col)
    assert a.task == "search" and a.heading == 0 and a.reach == 0.0 and a.timer > 0
    a.task, a.timer, a.side = "out", 0.0, -1
    WK._run_forage(a, 0.01, col)      # already out on the right: heads left over the mound
    assert a.heading == 4 and a.x > cx
    # The out field of a side has its sources on that side only.
    xl, xr = col.nest.keep[0] - 3, col.nest.keep[1] + 3
    il, ir = (w.surface[xl] - 1) * C.GRID_W + xl, (w.surface[xr] - 1) * C.GRID_W + xr
    left, right = WK.out_field(col, -1).dist, WK.out_field(col, 1).dist
    assert left[il] == 0 and left[ir] > 0
    assert right[ir] == 0 and right[il] > 0


def test_searcher_walks_out_of_the_shaft(monkeypatch):
    """A searcher 10 rows down the shaft goes back to task out, keeps its trip and
    reaches the surface."""
    w, col = foragers(monkeypatch)
    col.foods = []
    a = col.workers[0]
    col.workers = [a]
    cells = sorted((y, x) for x, y in col.nest.shaft
                   if w.walk[y * C.GRID_W + x] and y - w.surface[x] >= 10)
    a.y, a.x = cells[0]
    assert not WK.above_ground(w, a)
    a.task, a.timer, a.reach, a.trail_wait = "search", 500.0, 77.0, 1e6
    WK._run_forage(a, 0.5, col)
    assert a.task == "out" and a.timer == 500.0
    for _ in range(600):
        WK._run_forage(a, 0.5, col)
        if a.task == "search":
            break
    assert a.task == "search" and WK.above_ground(w, a)
    assert a.reach == 77.0 and a.timer <= 500.0 and a.timer > 400.0


def test_trip_len_scales_search_time():
    col = _TripCol(60, 7)
    col.traits["trip_len"] = 2.0
    col.traits["scout_p"] = 0.0
    a = WK.Ant("worker", 0, 0, 0, 1.0, col.rng)
    lo, hi = C.SEARCH_S
    ts = []
    for _ in range(300):
        WK.new_trip(a, col)
        ts.append(a.timer)
    assert min(ts) >= 2 * lo and max(ts) <= 2 * hi and max(ts) > hi


def test_scout_p_zero_gives_no_scouts():
    col = _TripCol(60, 7)
    col.traits["scout_p"] = 0.0
    a = WK.Ant("worker", 0, 0, 0, 1.0, col.rng)
    for _ in range(500):
        WK.new_trip(a, col)
    assert col.scouts == 0
