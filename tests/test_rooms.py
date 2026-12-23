import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from modules.antfarm import world as W
from modules.antfarm.colony import good_site
from modules.antfarm.nest import plan_nest


def founded(seed):
    """A plain world with the founding nest dug, the colony not run."""
    w = W.World(seed)
    x = next(x for x in range(150, 330) if good_site(w, x, w.surface[x] - 1))
    n = plan_nest(w, (x, w.surface[x] - 1), random.Random(seed))
    for c in n.shaft + n.chamber:
        w.dig(*c)
    n.todo = []
    n.opened = True
    return w, n


def grow(seed, count=C.ROOM_MAX, check=None):
    w, n = founded(seed)
    rng = random.Random(seed * 7 + 1)
    for _ in range(count * 3):
        if len(n.rooms) >= count:
            break
        site = RM.plan_room(w, n, rng)
        if site is None:
            continue
        if check:
            check(w, n, site)
        for c in RM.work_cells(w, site):
            w.dig(*c)
        site["done"] = True
        n.rooms.append(site)
    return w, n


def rules(w, n, site):
    assert RM.valid(w, n, site)
    new = [c for c in site["cells"] if not w.is_open(*c)]
    assert new
    clay = RM.clay_row()
    for x, y in site["cells"]:
        assert C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE
        assert y < clay
    for x, y in new:
        assert w.material(x, y) != W.STONE
    for x, y in site["cells"][site["tunnel"]:]:
        assert y >= w.surface[x] + C.ROOM_TOP
    assert site["path"] <= C.ROOM_PATH_MAX
    assert site["floor"] and all(y == site["floor_y"] for _, y in site["floor"])


@pytest.mark.parametrize("seed", range(1, 11))
def test_sites_keep_the_rules(seed):
    w, n = grow(seed, check=rules)
    assert len(n.rooms) >= 1


def test_gap_from_other_rooms():
    # cells a room digs (not the ones already open when it is planned) keep ROOM_GAP from
    # the earlier rooms' open cells, except around the new tunnel's first row and cells the
    # new room shares with them (rooms may merge)
    def check(w, n, site):
        t = site.get("tunnel", 0)
        c0 = site["cells"][0]
        if site["kind"] == "beside":
            first = [c for c in site["cells"][:t] if c[0] == c0[0]] or [c0]
        else:
            first = [c for c in site["cells"][:t] if c[1] == c0[1]] or [c0]
        r = C.ROOM_GAP + C.TUNNEL_W
        fx0, fx1 = min(x for x, _ in first) - r, max(x for x, _ in first) + r
        fy0, fy1 = min(y for _, y in first) - r, max(y for _, y in first) + r
        new = [c for c in site["cells"] if not w.is_open(*c)]
        own = set(site["cells"])
        for old in n.rooms:
            for ax, ay in old["cells"][old["tunnel"]:]:
                if (fx0 <= ax <= fx1 and fy0 <= ay <= fy1) or (ax, ay) in own:
                    continue
                for x, y in new:
                    assert max(abs(ax - x), abs(ay - y)) > C.ROOM_GAP

    grow(3, count=2, check=check)


def test_same_seed_same_sites():
    _, a = grow(5)
    _, b = grow(5)
    assert [r["cells"] for r in a.rooms] == [r["cells"] for r in b.rooms]


def test_kinds_vary():
    kinds = set()
    for seed in range(1, 11):
        _, n = grow(seed)
        kinds.update(r["kind"] for r in n.rooms)
    assert len(kinds) >= 2


def test_stone_everywhere_gives_none():
    w, n = founded(4)
    for y in range(n.ctop + C.CHAMBER_H, C.GRID_H):
        for x in range(C.GRID_W):
            if not w.is_open(x, y):
                w.set_cell(x, y, W.STONE)
    for x, y in n.chamber:
        for dx in (-30, -20, -10, 10, 20, 30):
            if 0 <= x + dx < C.GRID_W and not w.is_open(x + dx, y):
                w.set_cell(x + dx, y, W.STONE)
    assert RM.plan_room(w, n, random.Random(1)) is None


class _A:
    def __init__(self, role="idle"):
        self.role = role


class _Col:
    def __init__(self, ants, brood):
        self.workers = [_A() for _ in range(ants)] + [_A("test")]
        self.brood = [{}] * brood


def test_need():
    col = _Col(8, 18)
    assert RM.room_need(col) == C.ROOM_QUEEN + C.ROOM_ANT * 8 + C.ROOM_BROOD * 18


@pytest.mark.parametrize("share,plans", [(0.79, False), (0.81, True)])
def test_trigger(monkeypatch, share, plans):
    from modules.antfarm.colony import Colony
    w, n = founded(6)
    col = Colony(w, random.Random(1))
    col.nest = n
    room = RM.room_cells(n, w)
    monkeypatch.setattr(RM, "room_need", lambda c: share * room)
    col.room_check(C.ROOM_CHECK_S)
    assert bool(n.rooms or col.room_fails) == plans
    if plans:
        assert n.rooms and n.work


# Step 2: diggers dig the planned chamber.

def dug_colony(monkeypatch, seed):
    from tests.test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(seed)
    n = col.nest
    site = RM.plan_room(w, n, random.Random(seed))
    assert site is not None
    n.rooms.append(site)
    n.work = RM.work_cells(w, site)
    return w, col, site


@pytest.mark.parametrize("seed", [1, 2])
def test_diggers_dig_the_room(monkeypatch, seed):
    from modules.antfarm import roles as R
    w, col, site = dug_colony(monkeypatch, seed)
    n = col.nest
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    col.food = C.FOOD_MAX
    grains0 = col.spoil + len(col.grains)
    original = list(col.workers)
    t = 0.0
    while t < 6000.0 and not site["done"]:
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
        # hatchlings start idle by design, so only the original workers are checked
        for a in original:
            assert a.role == "dig"
    assert site["done"], (len(n.work), RM.has_work(w, n))
    assert all(w.is_open(*c) for c in site["cells"])
    assert col.spoil + len(col.grains) - col.lost > grains0
    for g in col.grains:
        assert not n.keep[0] <= g[0] <= n.keep[1]
    assert n.work == []
    assert R.decide(col)["dig"] == 0.0


def test_no_face_rests_keeps_role(monkeypatch):
    from tests.test_opening import fast, opened_colony
    from modules.antfarm import workers as WK
    fast(monkeypatch)
    w, col = opened_colony(3)
    for r in col.nest.rooms:
        r["done"] = True
    col.nest.work = []
    a = col.workers[0]
    a.role, a.task = "dig", ""
    WK.update(a, 0.5, col)
    assert a.role == "dig" and a.task in ("home", "settle", "rest")


def test_room_stim(monkeypatch):
    from modules.antfarm import roles as R
    w, col, site = dug_colony(monkeypatch, 4)
    assert R.decide(col)["dig"] == C.DIG_ROOM_STIM


# Step 4: workers spread over chambers.

def two_rooms(monkeypatch, seed):
    from tests.test_brood_rooms import add_room
    from tests.test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(seed)
    i = add_room(w, col, seed)
    return w, col, i


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_resting_workers_spread(monkeypatch, seed):
    from modules.antfarm import roles as R
    from modules.antfarm.ants import Ant
    w, col, i = two_rooms(monkeypatch, seed)
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "idle")
    n = col.nest
    fx, fy = n.floor[0]
    for _ in range(30):
        a = Ant("worker", fx, fy, 0, C.WORKER_SPEED, col.rng, w)
        a.role, a.life_d, a.role_t = "idle", 1e9, 1e9
        col.workers.append(a)
    for a in col.workers:
        a.role, a.task, a.life_d, a.role_t = "idle", "", 1e9, 1e9
    seen = {0: 0, i: 0}
    floors = {0: set(n.floor), i: set(n.rooms[i - 1]["floor"])}
    for _ in range(int(200 / 0.5)):
        col.food = C.FOOD_MAX
        col.update(0.5)
        for a in col.workers:
            if a.task == "rest":
                for k, f in floors.items():
                    if any(abs(a.x - x) <= 1 and abs(a.y - y) <= 1 for x, y in f):
                        seen[k] += 1
    assert seen[0] > 0 and seen[i] > 0


def test_eating_in_a_new_room(monkeypatch):
    from modules.antfarm import workers as WK
    w, col, i = two_rooms(monkeypatch, 4)
    a = col.workers[0]
    a.role, a.task, a.life_d = "idle", "eat", 1e9
    a.room = i
    a.hunger = 0.5
    col.food = C.FOOD_MAX
    fx, fy = col.nest.rooms[i - 1]["floor"][3]
    a.x, a.y = fx, fy
    WK.update(a, 0.5, col)
    assert a.hunger < 0.5


def test_food_lands_in_founding_chamber(monkeypatch):
    from modules.antfarm import workers as WK
    w, col, i = two_rooms(monkeypatch, 5)
    a = col.workers[0]
    a.role, a.task, a.carrying, a.life_d = "forage", "home", "crop", 1e9
    a.crop = C.FOOD_LOAD
    a.room = i
    x, y = col.nest.floor[5]
    a.x, a.y = x, y
    food = col.food = 0.0
    WK.update(a, 0.5, col)
    assert col.food > food and a.carrying is None


def test_missing_room_falls_back(monkeypatch):
    from modules.antfarm import workers as WK
    w, col, i = two_rooms(monkeypatch, 6)
    assert WK.room_field(col, 99) is WK.chamber_field(col)


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_loaded_forager_delivers_before_resting(monkeypatch, seed):
    from modules.antfarm import workers as WK
    w, col, i = two_rooms(monkeypatch, seed)
    a = col.workers[0]
    a.role, a.task, a.carrying, a.life_d, a.hunger = "forage", "home", "crop", 1e9, 0.0
    a.crop = C.FOOD_LOAD                 # as a honeydew take fills it
    a.room = i
    a.x = WK.entrance_x(col.nest)
    a.y = w.surface[a.x] - 1
    col.food = 0.0
    t = 0.0
    while t < 600.0 and a.task in ("home", "settle"):
        WK.update(a, 0.5, col)
        t += 0.5
    assert a.task == "rest"
    assert col.food > 0.0 and a.carrying is None


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_full_nest_rooms_reachable(monkeypatch, seed):
    from modules.antfarm import workers as WK
    from modules.antfarm.nav import bfs
    from tests.test_brood_rooms import add_room
    from tests.test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(seed)
    n = col.nest
    n.rooms[:] = [r for r in n.rooms if r.get("done")]
    n.work = []
    while len(n.rooms) < C.ROOM_MAX:
        add_room(w, col, seed * 100 + len(n.rooms))
    ex = WK.entrance_x(n)
    starts = {"entrance": [(ex, w.surface[ex], 0)],
              "founding": [(x, y, 0) for x, y in n.floor if w.walk[y * C.GRID_W + x]]}
    for name, src in starts.items():
        dist = bfs(w, src)
        for k, r in enumerate(n.rooms, 1):
            cells = [(x, y) for x, y in r["floor"] if w.walk[y * C.GRID_W + x]]
            assert cells, (name, k)
            assert all(dist[y * C.GRID_W + x] >= 0 for x, y in cells), (name, k)


def test_candidate_into_an_open_room_is_rejected():
    w, n = founded(3)
    parent = RM.founding(n)
    site = RM.candidate(parent, "chain", random.Random(1))
    t = site["tunnel"]
    ex, ey = site["cells"][t - 1]
    # an open room just past the tunnel end; the candidate's chamber part covers all of it
    room = [(x, y) for x in range(ex - 6, ex + 7) for y in range(ey + 4, ey + 8)]
    for c in room:
        w.dig(*c)
    cover = [(x, y) for x in range(ex - 7, ex + 8) for y in range(ey + 3, ey + 9)]
    bad = dict(site, cells=site["cells"][:t] + cover)
    assert any(w.is_open(*c) for c in cover)
    assert not RM.valid(w, n, bad)


def test_ordinary_candidate_still_valid():
    w, n = founded(4)
    rng = random.Random(9)
    assert RM.plan_room(w, n, rng) is not None


# Grown rooms: diggers pick the wall cells.

def grown_colony(monkeypatch, seed, small=True, need=None):
    from modules.antfarm import roles as R
    from tests.test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(seed)
    n = col.nest
    n.rooms.clear()
    n.work = []
    site = RM.plan_room(w, n, random.Random(seed), small)
    assert site is not None and "seed" in site
    n.rooms.append(site)
    n.work = RM.work_cells(w, site)
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    if need is not None:
        monkeypatch.setattr(RM, "room_need", lambda c: need)
    return w, col, site


def run_until_done(col, site, limit=9000.0):
    t = 0.0
    while t < limit and not site["done"]:
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
    return t


@pytest.mark.parametrize("seed", [1, 2])
def test_diggers_grow_a_small_room_to_its_target(monkeypatch, seed):
    w, col, site = grown_colony(monkeypatch, seed)
    blob = len(site["cells"])
    run_until_done(col, site)
    assert site["done"]
    assert len(RM.chamber_cells(w, site)) >= site["target"]
    assert len(site["cells"]) > blob
    assert site["far_y"] == site["floor_y"] and w.is_open(site["far"], site["far_y"])
    assert RM.growing(col.nest) is None


def test_growing_room_counts_in_the_room_cells(monkeypatch):
    w, col, site = grown_colony(monkeypatch, 1)
    before = RM.room_cells(col.nest, w)
    for c in site["cells"]:
        w.dig(*c)
    after = RM.room_cells(col.nest, w)
    assert after > before


def test_room_stops_early_when_not_crowded(monkeypatch):
    w, col, site = grown_colony(monkeypatch, 1, small=False, need=0.0)
    run_until_done(col, site)
    assert site["done"]
    have = len(RM.chamber_cells(w, site))
    assert C.ROOM_MIN_CELLS <= have < site["target"]


def test_finished_grown_room_works_as_a_pile(monkeypatch):
    from modules.antfarm import brood as B
    w, col, site = grown_colony(monkeypatch, 2)
    run_until_done(col, site)
    n = col.nest
    assert site["done"]
    floor, side = B.pile_floor(n, 1)
    assert floor and side == site["side"]
    ax, ay = B.pile_anchor(n, 1)
    assert w.is_open(ax, ay)
    assert B.chamber_top(n, 1) <= ay


def test_old_style_site_still_digs_and_finishes(monkeypatch):
    from tests.test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(1)
    n = col.nest
    site = RM.plan_room(w, n, random.Random(1), True)
    site.pop("seed")
    n.rooms.append(site)
    n.work = RM.work_cells(w, site)
    for c in n.work:
        w.dig(*c)
    col.room_acc = C.ROOM_CHECK_S
    col.room_check(0.0)
    assert site["done"]


def test_crowd_counts_the_growing_room(monkeypatch):
    w, col, site = grown_colony(monkeypatch, 1, need=100.0)
    base = RM.crowd(col)
    for c in site["cells"]:
        w.dig(*c)
    assert RM.crowd(col) < base
    st = col.room_stats()
    assert st["room_grow"] > 0 and st["crowd"] == round(RM.crowd(col), 2)


def test_crowd_plans_at_09_not_at_07(monkeypatch):
    from modules.antfarm.colony import Colony
    for share, plans in ((0.9, True), (0.7, False)):
        w, n = founded(6)
        col = Colony(w, random.Random(1))
        col.nest = n
        room = RM.room_cells(n, w)
        monkeypatch.setattr(RM, "room_need", lambda c, s=share, r=room: s * r)
        col.room_check(C.ROOM_CHECK_S)
        assert bool(n.rooms or col.room_fails) == plans


def test_grown_chamber_leaves_the_tunnel_out(monkeypatch):
    w, col, site = grown_colony(monkeypatch, 1, small=False, need=100.0)
    assert site["kind"] == "beside"
    run_until_done(col, site)
    sx, sy = site["seed"]
    hw, hh = C.GROW_SEED[0] // 2, C.GROW_SEED[1] // 2
    tun = set(site["cells"][:site["tunnel"]])
    inside = {(x, y) for x in range(sx - hw, sx + hw + 1) for y in range(sy - hh, sy + hh + 1)}
    cells = set(RM.chamber_cells(w, site))
    assert not ((cells & tun) - inside)
    assert not any(c in tun and c not in inside for c in site["floor"])
