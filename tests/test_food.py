import json
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.ants import walkable
from modules.antfarm.colony import Colony

from test_opening import fast, opened_colony


def nested_colony(seed):
    """A colony run until its nest exists (founding), food items cleared."""
    w = W.World(seed)
    col = Colony(w, random.Random(seed ^ 0x5A17))
    while col.nest is None:
        col.update(0.5)
    col.foods = []
    return w, col


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_spawn_place_rules(monkeypatch, seed):
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 10 ** 6)
    w, col = nested_colony(seed)
    n = 0
    for _ in range(200):
        if len(col.foods) >= 12:
            col.foods = []
        it = FD.spawn(col)
        if it is None:
            continue
        n += 1
        x, y = it["x"], it["y"]
        assert 3 <= x <= C.GRID_W - 4
        assert not col.nest.keep[0] <= x <= col.nest.keep[1]
        assert all(abs(o["x"] - x) >= C.FOOD_GAP for o in col.foods if o is not it)
        assert w.is_open(x, y) and not w.is_open(x, y + 1)
        assert all(w.is_open(x, yy) for yy in range(0, y))
        assert walkable(w, x, y)
        assert it["left"] == C.FOOD_KINDS[it["kind"]][0] and it["t"] == 0.0
    assert n > 50


def test_cap_and_expiry(monkeypatch):
    monkeypatch.setattr(C, "FOOD_EVERY_S", 5.0)
    w, col = nested_colony(1)
    col.food_next = 0.0
    life = C.FOOD_LIFE_D * C.LIFE_DAY_BASE
    t = 0.0
    while t < life * 2:
        FD.step(col, 1.0)
        t += 1.0
        assert len(col.foods) <= C.FOOD_ITEMS_MAX
        assert all(it["t"] <= life for it in col.foods)
    assert col.food_expired > 0
    assert col.food_spawned == col.food_expired + len(col.foods)


def test_spawns_before_opening(monkeypatch):
    monkeypatch.setattr(C, "FOOD_EVERY_S", 5.0)
    w, col = nested_colony(2)
    col.food_next = 0.0
    for _ in range(200):
        FD.step(col, 1.0)
    assert not col.nest.opened and col.foods


def test_same_seed_same_items():
    out = []
    for _ in range(2):
        w = W.World(3)
        col = Colony(w, random.Random(3 ^ 0x5A17))
        for _ in range(8000):
            col.update(0.5)
        out.append((col.food_spawned, [dict(f) for f in col.foods]))
    assert out[0] == out[1] and out[0][0] > 0


def test_take_until_gone():
    w, col = nested_colony(1)
    col.foods = [{"kind": "insect", "x": 10, "y": 5, "left": 2, "t": 0.0}]
    assert FD.touching(col, 11, 6) is col.foods[0]
    assert FD.touching(col, 12, 5) is None
    it = col.foods[0]
    assert FD.take(col, it) == "prey" and it["left"] == 1 and col.foods
    assert FD.take(col, it) == "prey" and not col.foods


def test_old_save_loads(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    snap = json.loads(json.dumps(state.snapshot(w, col, 1.0)))
    c = snap["colony"]
    for k in ("foods", "food_next", "food_spawned", "food_expired"):
        del c[k]
    c["supply"] = 7.5
    w2, c2, _ = state.restore(snap)
    assert c2.foods == [] and c2.food_next == C.FOOD_EVERY_S
    assert c2.food_spawned == 0 and c2.food_expired == 0
    assert not hasattr(c2, "supply")
    for _ in range(100):
        c2.update(0.5)


def test_store_count():
    assert FD.store_count(0.0) == 0
    assert FD.store_count(-0.1) == 0
    assert FD.store_count(1e-6) == 1
    assert FD.store_count(C.FOOD_MAX / 2) == C.STORE_PELLETS // 2
    assert FD.store_count(C.FOOD_MAX) == C.STORE_PELLETS
    assert FD.store_count(C.FOOD_MAX * 2) == C.STORE_PELLETS


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_store_layout_inside(seed):
    from modules.antfarm import brood as B
    w, col = nested_colony(seed)
    nest = col.nest
    floor, side = B.pile_floor(nest, 0)
    xs = [c[0] for c in floor]
    lo, hi = 2 * min(xs), 2 * max(xs) + 1
    bottom = 2 * floor[0][1] + 2
    heap = FD.store_layout(nest, C.STORE_PELLETS)
    assert heap and heap == FD.store_layout(nest, C.STORE_PELLETS)
    for kind, left, top in heap:
        wd = FD.STORE_W[kind]
        assert lo <= left and left + wd - 1 <= hi
        assert top >= 2 * nest.ctop and top + FD.STORE_H <= bottom
    # The near end: the first pellet sits by the floor end opposite the brood anchor.
    ax = B.pile_anchor(nest, 0)[0]
    near = min(floor, key=lambda c: c[0] * side)[0]
    assert abs(heap[0][1] - 2 * near) < abs(heap[0][1] - 2 * ax)
    assert [k for k, _, _ in FD.store_layout(nest, 5)] == list(C.STORE_PATTERN[:5])
    assert len(FD.store_layout(nest, 0)) == 0


def test_store_layout_both_sides():
    from types import SimpleNamespace
    floor = [(x, 50) for x in range(100, 112)]
    for side in (1, -1):
        nest = SimpleNamespace(floor=floor, side=side, ctop=46, rooms=[])
        heap = FD.store_layout(nest, C.STORE_PELLETS)
        assert len(heap) == C.STORE_PELLETS
        for kind, left, top in heap:
            assert 200 <= left and left + FD.STORE_W[kind] - 1 <= 223 and top >= 92
        if side > 0:
            assert heap[0][1] == 200 + C.STORE_IN
        else:
            assert heap[0][1] + FD.STORE_W[heap[0][0]] - 1 == 223 - C.STORE_IN


# Tap to drop food (phase 5 block 3)

def free_column(col, start, step=1):
    """A column outside the keep, start or beyond, FOOD_GAP clear of every item."""
    k0, k1 = col.nest.keep
    x = start
    while k0 <= x <= k1 or any(abs(it["x"] - x) < C.FOOD_GAP for it in col.foods):
        x += step
    return x


def test_drop_rules():
    w, col = nested_colony(1)
    k0, k1 = col.nest.keep
    x = free_column(col, k1 + 10)
    # A tap in the sky lands on the ground.
    it = FD.drop(col, x, 0)
    assert it is not None and it["dropped"] and it["x"] == x
    assert walkable(w, it["x"], it["y"]) and it["y"] < w.surface[x]
    assert it["kind"] in C.FOOD_KINDS and it["left"] == FD.loads(it["kind"])
    assert col.food_dropped == 1
    # Gap: next to that item, nothing.
    assert FD.drop(col, x + 1, 0) is None
    # Under the ground: at most FOOD_TAP_BELOW cells under the surface.
    x2 = free_column(col, x + C.FOOD_GAP)
    assert FD.drop(col, x2, w.surface[x2] + C.FOOD_TAP_BELOW) is None
    assert FD.drop(col, x2, w.surface[x2] + C.FOOD_TAP_BELOW - 1) is not None
    # The keep: the nearest column outside it.
    col.foods = []
    it = FD.drop(col, k0 + 1, 0)
    assert it is not None and it["x"] == k0 - 1
    it = FD.drop(col, k1 - 1, 0)
    assert it is not None and it["x"] == k1 + 1
    # The cap on dropped items.
    col.foods = []
    xs = [k1 + 10 + i * (C.FOOD_GAP + 2) for i in range(C.FOOD_DROP_MAX + 1)]
    got = [FD.drop(col, xx, 0) for xx in xs]
    assert all(got[:C.FOOD_DROP_MAX]) and got[-1] is None


def test_drop_needs_nest():
    w = W.World(1)
    col = Colony(w, random.Random(1))
    assert col.nest is None
    assert FD.drop(col, 50, 0) is None and col.foods == []


def test_spawns_go_on_with_drops(monkeypatch):
    w, col = nested_colony(2)
    k1 = col.nest.keep[1]
    for i in range(C.FOOD_DROP_MAX):
        assert FD.drop(col, k1 + 10 + i * (C.FOOD_GAP + 2), 0) is not None
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 2)
    col.food_next = 0.0
    n = len(col.foods)
    for _ in range(200):
        col.food_next = min(col.food_next, 0.0)
        FD.step(col, 0.5)
    spawned = [it for it in col.foods if not it.get("dropped")]
    assert len(spawned) == 2 and len(col.foods) == n + 2


def test_dropped_found_by_touch(monkeypatch):
    from test_forage import foragers, run
    w, col = foragers(monkeypatch, every=1e12)
    col.foods = []
    cx = FD.entrance(col.nest)
    for dx in (-30, -15, 15, 30):
        FD.drop(col, cx + dx, 0)
    assert any(it.get("dropped") for it in col.foods)
    log = []
    run(w, col, 600, log)
    assert col.finds > 0 and log


def test_spawn_spreads_over_the_surface(monkeypatch):
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 10 ** 6)
    w, col = nested_colony(1)
    cx = FD.entrance(col.nest)
    xs = []
    for _ in range(2000):
        if len(col.foods) >= 40:
            col.foods = []
        it = FD.spawn(col)
        if it is not None:
            xs.append(it["x"])
    # The founding entrance need not be central (seed 1: x 221), so both sides, and far.
    assert any(x < cx for x in xs) and any(x > cx for x in xs)
    assert any(abs(x - cx) > 300 for x in xs)
    assert min(xs) < 50 and max(xs) > C.GRID_W - 50


def test_density_config():
    assert C.FOOD_ITEMS_MAX == 8 * C.FOOD_SPAN // C.FOOD_REF_SPAN == 59
    assert abs(C.FOOD_EVERY_S - 200.0 * 161 / C.FOOD_SPAN) < 1e-9


def _linear(col, x, y):
    return [it for it in col.foods
            if abs(it["x"] - x) <= C.FOOD_TOUCH and abs(it["y"] - y) <= C.FOOD_TOUCH]


def test_index_matches_linear_scan(monkeypatch):
    monkeypatch.setattr(C, "FOOD_EVERY_S", 3.0)
    monkeypatch.setattr(C, "FOOD_LIFE_D", 0.02)
    w, col = nested_colony(4)
    rng = random.Random(9)
    for i in range(3000):
        r = rng.random()
        if r < 0.3:
            FD.spawn(col)
        elif r < 0.5 and col.foods:
            FD.take(col, rng.choice(col.foods))
        elif r < 0.6:
            FD.drop(col, rng.randrange(C.GRID_W), 0)
        else:
            FD.step(col, 5.0)
        if i % 10 == 0:
            FD.lift(col)
        assert sorted(map(id, sum(col.food_at.values(), []))) == sorted(map(id, col.foods))
        for it in col.foods[:5]:
            for dx in (-1, 0, 1, 2):
                got = FD.touching(col, it["x"] + dx, it["y"])
                lin = _linear(col, it["x"] + dx, it["y"])
                assert (got is None) == (not lin) and (got is None or got in lin)


# Big prey bodies (phase 16 block 3): items with a length.

def flat_colony(x=300):
    w, col = nested_colony(1)
    for c in range(x - 40, x + 40):
        w.surface[c] = w.surface[x]
    return w, col


@pytest.mark.parametrize("direction", [1, -1])
def test_big_item_is_touched_along_its_body_on_a_slope(direction):
    w, col = flat_colony()
    for c in range(260, 340):
        w.surface[c] = w.surface[300] + (c - 300) // 4
    it = FD.lay_prey(col, "caterpillar", 300, direction)
    assert FD.span(it) == (292, 308)
    for x in (291, 300, 309):
        assert FD.touching(col, x, int(w.surface[x]) - 1) is it
    assert FD.touching(col, 289, int(w.surface[289]) - 1) is None
    assert FD.touching(col, 300, int(w.surface[300]) - 4) is None


@pytest.mark.parametrize("direction", [1, -1])
def test_big_item_is_taken_from_the_head_until_nothing_is_left(direction):
    w, col = flat_colony()
    it = FD.lay_prey(col, "caterpillar", 300, direction)
    head, tail = 300 + direction * 8, 300 - direction * 8
    for _ in range(8):
        assert FD.take(col, it) == "prey"
    y = int(w.surface[300]) - 1
    assert FD.touching(col, head, y) is None and FD.touching(col, tail, y) is it
    for _ in range(8):
        FD.take(col, it)
    assert col.foods == [] and col.food_at == {}


def test_spawns_and_taps_keep_clear_of_a_body(monkeypatch):
    w, col = flat_colony()
    FD.lay_prey(col, "worm", 300, 1)
    assert FD.drop(col, 311 + C.FOOD_GAP - 1, 0) is None
    assert FD.drop(col, 311 + C.FOOD_GAP, 0) is not None


def test_the_spawn_cap_leaves_big_items_out(monkeypatch):
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 1)
    w, col = flat_colony()
    FD.lay_prey(col, "grub", 300, 1)
    col.food_next = 0.0
    FD.step(col, 1.0)
    assert col.food_spawned == 1


def test_big_item_survives_a_save():
    w, col = flat_colony()
    it = FD.lay_prey(col, "grub", 300, -1)
    FD.take(col, it)
    d = json.loads(json.dumps(state.snapshot(w, col, 0.0)))
    _, back, _ = state.restore(d)
    assert back.foods == [it]
    assert FD.touching(back, 302, int(back.world.surface[302]) - 1) == it


def test_the_new_table_does_not_change_spawns(monkeypatch):
    states = []
    for table in (C.BIG_PREY, {}):
        monkeypatch.setattr(C, "BIG_PREY", table)
        w, col = nested_colony(3)
        for _ in range(20):
            FD.spawn(col)
        states.append((col.rng.getstate(), col.foods))
    assert states[0] == states[1]
