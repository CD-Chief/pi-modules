import json
import random

from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.ants import Ant
from modules.antfarm.colony import Colony
from modules.antfarm.nest import Nest, plan_nest


def make(seed=1):
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    col.nest = plan_nest(w, (200, w.surface[200] - 1), random.Random(seed))
    return w, col


def add_exit(col, x0, done=False, w=None):
    """A bare exit record at columns x0, x0 + 1 (no cells needed for the keep rules)."""
    e = {"cells": [(x0, 100), (x0 + 1, 100)], "plug": [(x0, 60), (x0 + 1, 60)],
         "keep": (x0 - C.EXIT_KEEP, x0 + 1 + C.EXIT_KEEP), "x0": x0, "x1": x0 + 1,
         "room": 1, "done": done}
    col.nest.exits.append(e)
    return e


def test_in_keep_and_near_entrance():
    w, col = make()
    n = col.nest
    assert n.exits == []
    far = n.keep[1] + 100
    assert n.in_keep(n.keep[0]) and n.in_keep(n.keep[1]) and not n.in_keep(far)
    e = add_exit(col, far)
    assert n.in_keep(far - 1) and n.in_keep(far + 2) and not n.in_keep(far + 3)
    assert n.open_exits() == []
    assert n.near_entrance(far + 5) == (n.x0, n.x1)     # planned, not open: not an entrance
    e["done"] = True
    assert n.near_entrance(far + 5) == (far, far + 1)
    assert n.near_entrance(n.x0 + 3) == (n.x0, n.x1)


def test_settle_never_enters_exit_keep():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    add_exit(col, far)
    for x in (far - 3, far + 5):
        for _ in range(60):
            col.spawn_grain(x, w.surface[x] - 3, 0)
            for _ in range(2000):
                if not col.grains:
                    break
                col.settle(C.SETTLE_STEP_S)
    for x in range(far - 1, far + 3):
        for y in range(C.GRID_H):
            assert w.material(x, y) != W.SPOIL


def test_spawn_grain_side_away_from_nearest_entrance():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 80
    add_exit(col, far, done=True)
    x = far + 2
    y = w.surface[x] - 1
    col.spawn_grain(x, y, 0)
    gx = col.grains[-1][0]
    assert gx > x - 1 and gx >= far + 2        # right of the exit, not toward the founding shaft


def test_food_avoids_exit_keep(monkeypatch):
    monkeypatch.setattr(C, "FOOD_ITEMS_MAX", 10 ** 6)
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    add_exit(col, far)
    for _ in range(400):
        col.foods = []
        it = FD.spawn(col)
        if it is not None:
            assert not n.in_keep(it["x"])
    col.foods = []
    it = FD.drop(col, far, 0)
    assert it is not None and not n.in_keep(it["x"])
    assert it["x"] in (far - 2, far + 3)


def test_drop_in_founding_keep_unchanged():
    w, col = make()
    n = col.nest
    k0, k1 = n.keep
    it = FD.drop(col, k0, 0)
    assert it is not None and it["x"] == k0 - 1


def test_out_field_has_no_source_in_exit_keep():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    add_exit(col, far)
    f = WK.out_field(col, 0)
    for x in range(far - 1, far + 3):
        y = w.surface[x] - 1
        assert f.dist[y * C.GRID_W + x] != 0       # 0 marks a source cell


def roundtrip(snap):
    return json.loads(json.dumps(snap))


def test_nest_roundtrip_with_exits():
    w, col = make()
    far = col.nest.keep[1] + 60
    add_exit(col, far)
    add_exit(col, far + 100, done=True)
    d = roundtrip(state.nest_to_dict(col.nest))
    n2 = state.nest_from_dict(d)
    assert n2.exits == col.nest.exits
    e = n2.exits[0]
    assert isinstance(e["keep"], tuple) and all(isinstance(c, tuple) for c in e["cells"])
    assert all(isinstance(c, tuple) for c in e["plug"])
    assert state.nest_to_dict(n2) == state.nest_to_dict(col.nest)


def test_old_nest_dict_without_exits():
    w, col = make()
    d = roundtrip(state.nest_to_dict(col.nest))
    del d["exits"]
    assert state.nest_from_dict(d).exits == []
    assert Nest().exits == []


# ---- step 2: planning an exit

from modules.antfarm import mouths as MO
from modules.antfarm import rooms as RM


def room_fixture(seed=1, dx=60, depth=14, w_=12, h=4):
    """A nest and one finished room `depth` rows under the ground, dx columns from the
    founding keep, dug by hand (cells registered as a done room)."""
    w, col = make(seed)
    n = col.nest
    x0 = n.keep[1] + dx
    y0 = max(w.surface[x] for x in range(x0, x0 + w_)) + depth
    cells = [(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w_)]
    for c in cells:
        w.dig(*c)
    n.rooms.append({"kind": "chain", "cells": cells, "floor": [], "done": True, "path": 50})
    return w, col, cells


def open_climb(col, tries=20):
    """An exit record from the first climb that breaks the surface (not yet appended)."""
    for _ in range(tries):
        a = RM.plan_climb(col)
        if a is not None:
            return dict(a, done=False)
    return None


def test_open_climb_record():
    w, col, cells = room_fixture()
    e = open_climb(col)
    assert e is not None and not e["done"] and e["room"] == 1
    n = col.nest
    ys = sorted({y for _, y in e["cells"]}, reverse=True)
    assert e["lip"]
    top = min(y for _, y in cells)
    assert e["cells"][0][1] == ys[0] == top - 1
    assert any(w.is_open(x, top) for x, y in e["cells"] if y == ys[0])
    assert all(y >= n.ground[x] for x, y in e["cells"])
    assert e["plug"] and set(e["plug"]) <= set(e["cells"])
    assert len({y for _, y in e["plug"]}) <= C.PLUG_ROWS
    assert e["x1"] - e["x0"] + 1 >= C.TUNNEL_W
    assert e["keep"] == (e["x0"] - C.EXIT_KEEP, e["x1"] + C.EXIT_KEEP)
    assert e["keep"][0] - n.keep[1] >= C.EXIT_GAP or n.keep[0] - e["keep"][1] >= C.EXIT_GAP
    assert all(not w.is_open(*c) for c in e["cells"])


def test_plan_climb_none_when_too_deep():
    w, col, cells = room_fixture(depth=C.EXIT_DEPTH + 8)
    assert RM.plan_climb(col) is None


def test_plan_climb_never_opens_under_food():
    w, col, cells = room_fixture()
    for x in range(C.GRID_W):               # food everywhere above the room
        col.foods.append({"kind": "seed", "x": x, "y": w.surface[x] - 1, "left": 1, "t": 0.0})
    assert RM.plan_climb(col) is None


def test_plan_climb_none_when_stone_on_the_room():
    w, col, cells = room_fixture()
    top = min(y for _, y in cells)
    for x in range(min(c[0] for c in cells) - 9, max(c[0] for c in cells) + 10):
        w.set_cell(x, top - 2, W.STONE)
    assert RM.plan_climb(col) is None


def test_plan_climb_never_opens_next_to_founding_keep():
    w, col, cells = room_fixture(dx=5)
    for k in range(5):
        col.rng = random.Random(k)
        assert open_climb(col, 1) is None


def test_plan_climb_keeps_away_from_other_exits():
    w, col, cells = room_fixture()
    e = open_climb(col)
    col.nest.exits.append(e)
    for _ in range(10):
        o = open_climb(col, 1)
        if o is None:
            continue
        for k0, k1 in (col.nest.keep, e["keep"]):
            assert o["keep"][0] - k1 >= C.EXIT_GAP or k0 - o["keep"][1] >= C.EXIT_GAP


# ---- climbs (block 9)


def climb_from(w, col, cells, seed, x=None):
    top = min(y for _, y in cells)
    x = x if x is not None else sorted(c[0] for c in cells if c[1] == top)[6]
    own = RM.room_own(w, col.nest, len(col.nest.rooms))
    return RM.climb(col, x, top, own, random.Random(seed))


def test_climbs_are_bent_connected_and_off_stone(monkeypatch):
    climbs = []
    real = MO.open_mouth
    monkeypatch.setattr(MO, "open_mouth",
                        lambda w, n_, c, rng: climbs.append(c) or real(w, n_, c, rng))
    n = 0
    for world in range(1, 5):
        w, col, cells = room_fixture(world, depth=24)
        for k in range(10):
            col.rng = random.Random(k)
            a = RM.plan_climb(col)
            if a is None:
                continue
            n += 1
            a = {"cells": climbs[-1]}              # the climb, without its funnel
            assert not RM.straight(a["cells"])
            assert all(w.material(*c) != W.STONE for c in a["cells"])
            rows = {}
            for x, y in a["cells"]:
                rows.setdefault(y, []).append(x)
            ys = sorted(rows, reverse=True)
            assert ys == list(range(ys[0], ys[0] - len(ys), -1))
            for lo, hi in zip(ys, ys[1:]):
                assert min(rows[hi]) <= max(rows[lo]) + 1 and max(rows[hi]) >= min(rows[lo]) - 1
            for y, xs in rows.items():
                assert len(xs) == C.TUNNEL_W or any(y - 1 < col.nest.ground[x + d]
                                                    for x in xs for d in range(-3, 4))
    assert n >= 30


def test_constant_slant_is_straight():
    cells = [(100 + r // 3 + i, 80 - r) for r in range(20) for i in range(C.TUNNEL_W)]
    assert RM.straight(cells)
    assert not RM.straight(cells[:11 * C.TUNNEL_W])
    bent = [(x + (y < 70) * (-1) + (y < 64), y) for x, y in cells]
    assert not RM.straight(bent)


def dead_end(w, col, cells, why, x=None):
    """A climb ending for `why`."""
    for seed in range(20):
        got, got_why = climb_from(w, col, cells, seed, x)
        if got_why == why:
            return got
    raise AssertionError(why)


def test_stone_lid_ends_the_climb():
    w, col, cells = room_fixture()
    lid = min(y for _, y in cells) - 7
    for x in range(min(c[0] for c in cells) - 20, max(c[0] for c in cells) + 21):
        w.set_cell(x, lid, W.STONE)
    got = dead_end(w, col, cells, "stone")
    assert got and min(y for _, y in got) > lid


def test_entrance_close_by_ends_the_climb():
    w, col, cells = room_fixture(dx=8)
    dead_end(w, col, cells, "entrance", x=min(c[0] for c in cells) + 2)


def test_heap_above_ends_the_climb():
    w, col, cells = room_fixture()
    for x in range(min(c[0] for c in cells) - 20, max(c[0] for c in cells) + 21):
        g = col.nest.ground[x]
        for y in range(g - 3, g):
            w.set_cell(x, y, W.SPOIL)
        w.surface[x] = g - 3
    dead_end(w, col, cells, "heap")


def test_deep_room_is_too_long():
    w, col, cells = room_fixture(depth=C.CLIMB_LEN + 10)
    w.cells[w.cells == W.STONE] = W.DIRT
    w.cells[w.cells == W.CLAY] = W.DIRT
    dead_end(w, col, cells, "long")


def test_plan_climb_same_seed_same_climb():
    out = []
    for _ in range(2):
        w, col, cells = room_fixture()
        out.append(RM.plan_climb(col))
    assert out[0] is not None and out[0] == out[1]


# ---- step 3: digging it, with its cone

import pytest

from test_opening import fast, opened_colony
from test_brood_rooms import add_room
from test_pantry import born


def exit_colony(monkeypatch, seed=1, workers=C.EXIT_AT[0], pantry=False):  # base trait exit_at
    fast(monkeypatch)
    w, col = opened_colony(seed)
    col.nest.rooms[:] = []
    col.nest.work = []
    col.brood = []
    col.room_acc = C.ROOM_CHECK_S
    monkeypatch.setattr(RM, "room_need", lambda c: 0.0)
    if not pantry:
        monkeypatch.setattr(col, "pantry_due", lambda: False)
    born(col, workers)
    add_room(w, col, seed)
    return w, col


def test_exit_due_rules(monkeypatch):
    w, col = exit_colony(monkeypatch, workers=C.EXIT_AT[0] - 1)
    assert not col.exit_due()
    born(col, C.EXIT_AT[0])
    assert col.exit_due()
    col.nest.exits.append({"done": False, "cells": [], "keep": (0, 0)})
    assert not col.exit_due()                       # one is being dug
    col.nest.exits[0]["done"] = True
    assert not col.exit_due()                       # the second needs EXIT_AT[1]
    born(col, C.EXIT_AT[1])
    assert col.exit_due()
    col.nest.exits.append({"done": True, "cells": [], "keep": (0, 0)})
    assert not col.exit_due()                       # EXIT_MAX


def test_pantry_before_exit(monkeypatch):
    w, col = exit_colony(monkeypatch, pantry=True)
    assert col.pantry_due() and col.exit_due()
    col.room_check(C.ROOM_CHECK_S)
    assert col.nest.exits == []
    assert col.nest.rooms[-1].get("shape") == "pantry"


def test_below_threshold_no_exit(monkeypatch):
    w, col = exit_colony(monkeypatch, workers=C.EXIT_AT[0] - 1)
    col.room_check(C.ROOM_CHECK_S)
    assert col.nest.exits == [] and col.exit_fails == 0


def pick_openable_room(w, col, seed):
    """Add rooms until the next climb (same rng state) breaks the surface."""
    for k in range(12):
        st = col.rng.getstate()
        a = RM.plan_climb(col)
        col.rng.setstate(st)
        if a is not None:
            return
        add_room(w, col, seed + 100 + k)
    raise AssertionError("no room with an open climb")


@pytest.mark.parametrize("seed", [1, 2])
def test_diggers_open_the_exit(monkeypatch, seed):
    from modules.antfarm import roles as R
    w, col = exit_colony(monkeypatch, seed)
    n = col.nest
    pick_openable_room(w, col, seed)
    assert col.room_check(C.ROOM_CHECK_S) and n.exits
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    t = 0.0
    planned = None
    while t < 6000.0:
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
        if n.exits and planned is None:
            planned = n.exits[0]
        if planned is not None and planned["done"]:
            break
    assert planned is not None, col.exit_fails
    assert planned["done"]
    assert all(w.is_open(*c) for c in planned["cells"])
    assert len(n.exits) == 1
    assert col.exit_digging() is None
    k0, k1 = planned["keep"]
    for g in col.grains:
        assert not n.in_keep(g[0])
    # grains fell on the exit's own mound, not the founding one
    def spoil_cols(lo, hi):
        return [x for x in range(lo, hi) for y in range(C.GRID_H)
                if w.material(x, y) == W.SPOIL]
    near = spoil_cols(k0 - 6, k1 + 7)
    assert near
    assert any(x < k0 for x in near) or any(x > k1 for x in near)
    # nav home field reaches a worker on the grass beside the mouth
    fx = planned["keep"][1] + 1
    y = w.surface[fx] - 1
    from modules.antfarm import nav as NV
    d = NV.bfs(w, [(fx, y, 0)], C.NAV_MAX_DIST)
    tx, ty = planned["cells"][0]
    assert d[ty * C.GRID_W + tx] >= 0


def stone_lid(w, col):
    """Stone over the rooms; returns the cells changed with their old material."""
    top = min(y for r in col.nest.rooms for _, y in r["cells"])
    old = []
    for x in range(C.GRID_W):
        if w.is_solid(x, top - 9) and top - 9 >= col.nest.ground[x]:
            old.append((x, top - 9, w.material(x, top - 9)))
            w.set_cell(x, top - 9, W.STONE)
    return old


def test_failed_plan_digs_nothing_and_is_tried_again(monkeypatch):
    w, col = exit_colony(monkeypatch)
    n = col.nest
    monkeypatch.setattr(col, "spur_due", lambda: False)
    monkeypatch.setattr(RM, "plan_room", lambda *a: None)
    old = stone_lid(w, col)
    col.room_check(C.ROOM_CHECK_S)
    assert n.exits == [] and n.spurs == [] and n.work == []
    assert col.exit_fails == 1 and col.exit_wait == C.EXIT_RETRY_S
    assert col.climbs_tried() == 0 and not col.exit_due()
    assert state.restore(roundtrip(state.snapshot(w, col, 1.0)))[1].exit_wait == C.EXIT_RETRY_S
    for x, y, m in old:
        w.set_cell(x, y, m)
    pick_openable_room(w, col, 1)
    for _ in range(int(C.EXIT_RETRY_S / C.ROOM_CHECK_S) - 1):
        col.room_check(C.ROOM_CHECK_S)
    assert n.exits == [] and col.exit_fails == 1
    col.room_check(C.ROOM_CHECK_S)
    assert len(n.exits) == 1


def test_old_dead_ends_do_not_count_as_tries(monkeypatch):
    w, col = exit_colony(monkeypatch)
    for _ in range(3):
        col.nest.spurs.append({"cells": [], "room": 1, "done": True, "climb": True,
                               "why": "room"})
    assert col.climbs_tried() == 0 and col.exit_due()


def test_loose_edge_cells_count_as_the_room(monkeypatch):
    w, col, cells = room_fixture()
    x0, y0 = min(cells)[0], min(y for _, y in cells)
    for x in range(x0 + 2, x0 + 12, 4):         # loose cells just over the room
        w.dig(x, y0 - 1)
    own = RM.room_own(w, col.nest, 1)
    assert (x0 + 2, y0 - 1) in own
    assert RM.plan_climb(col) is not None
    monkeypatch.setattr(RM, "room_own",
                        lambda world, nest, i: set(nest.rooms[i - 1]["cells"]))
    assert RM.plan_climb(col) is None


def test_neighbouring_room_is_never_own():
    w, col, cells = room_fixture()
    x1, y0 = max(cells)[0], min(y for _, y in cells)
    other = [(x, y) for y in range(y0, y0 + 4) for x in range(x1 + 2, x1 + 8)]
    for c in other:
        w.dig(*c)
    w.dig(x1 + 1, y0)
    col.nest.rooms.append({"kind": "chain", "cells": other, "floor": [], "done": True,
                           "path": 50})
    own = RM.room_own(w, col.nest, 1)
    assert (x1 + 1, y0) in own and not own & set(other)


def test_exit_drop_x_rules(monkeypatch):
    w, col = exit_colony(monkeypatch)
    pick_openable_room(w, col, 1)
    e = open_climb(col)
    assert e is not None
    col.nest.exits.append(e)
    monkeypatch.setattr(C, "LOOSE_P", 0.0)
    del e["lip"]
    xs = set()
    for _ in range(80):
        x = col.exit_drop_x(e)
        assert not col.nest.in_keep(x)
        xs.add(x)
    assert any(x < e["keep"][0] for x in xs) and any(x > e["keep"][1] for x in xs)
    assert all(e["keep"][0] - 3 <= x <= e["keep"][1] + 3 for x in xs)
    # a tall cone walks the drop outward
    x = e["keep"][1] + 1
    col.nest.ground[x] = w.surface[x] + C.EXIT_MOUND_H
    monkeypatch.setattr(col.rng, "choice", lambda seq: 1)
    monkeypatch.setattr(col.rng, "randint", lambda a, b: 1)
    assert col.exit_drop_x(e) == e["keep"][1] + 2


def test_grain_stays_out_of_the_keep_being_dug():
    w, col = make()
    n = col.nest
    far = n.keep[1] + 60
    e = add_exit(col, far)
    k0, k1 = e["keep"]
    for x in (k0 - 1, k0, k1, k1 + 1):
        col.spawn_grain(x, w.surface[x] - 1, 0)
    assert col.grains
    for g in col.grains:
        assert not k0 <= g[0] <= k1


# ---- step 4: every entrance plugged in a storm

from modules.antfarm import shelter as SH
from test_shelter import colony as shelter_colony, rain, run, all_inside, tops_solid


def open_exit_colony(monkeypatch, seed=1):
    w, col = shelter_colony(monkeypatch, seed)
    n = col.nest
    for k in range(6):
        add_room(w, col, seed + k)
        n.rooms[-1]["done"] = True
        e = open_climb(col, 3)
        if e is not None:
            break
    assert e is not None
    for c in e["cells"]:
        w.dig(*c)
    e["done"] = True
    n.exits.append(e)
    col.nav.invalidate() if hasattr(col.nav, "invalidate") else None
    return w, col, e


def test_storm_plugs_and_unplugs_every_entrance(monkeypatch):
    w, col, e = open_exit_colony(monkeypatch)
    tops = SH.plug_tops(col.nest)
    assert {x for x, _ in tops} >= {x for x, _ in e["plug"]} | {col.nest.x0}
    assert len(tops) == C.SHAFT_W + len({x for x, _ in e["plug"]})
    all_inside(col)
    rain(col, 0.9)
    for _ in range(2400):
        col.update(0.5)
        s = tops_solid(col)
        if all(s):
            break
    assert all(tops_solid(col)) and col.rain_plug
    ex_tops = [(x, y) for x, y in tops if e["x0"] <= x <= e["x1"]]
    assert all(w.is_solid(x, y) for x, y in ex_tops)
    grains = len(col.grains) + col.spoil + col.lost
    rain(col, 0.0, state="clear")
    run(col, C.PLUG_HOLD_S + 5)
    for _ in range(2400):
        col.update(0.5)
        if not col.rain_plug:
            break
    assert not col.rain_plug
    assert not any(tops_solid(col))
    assert len(col.grains) + col.spoil + col.lost >= grains + len(tops)
    # grains beside each entrance
    k0, k1 = e["keep"]
    spoil_x = [x for x in range(C.GRID_W) for y in range(C.GRID_H)
               if w.material(x, y) == W.SPOIL and w.surface[x] <= y]
    assert any(k0 - 4 <= x <= k1 + 4 for x in spoil_x)


def test_push_out_beside_exit(monkeypatch):
    w, col, e = open_exit_colony(monkeypatch)
    n = col.nest
    lx, rx = e["keep"][0] - 1, e["keep"][1] + 1
    want = lx if w.surface[lx] < w.surface[rx] else rx
    assert col.push_out(0, e["x0"])
    assert col.grains[-1][0] == want
    assert col.push_out(0)
    gx = col.grains[-1][0]
    assert gx in (n.keep[0] - 1, n.keep[1] + 1)
    assert col.push_out(0, n.x0) and col.grains[-1][0] == gx


# ---- step 5: stats and save

def test_stats_and_roundtrip_mid_dig(monkeypatch):
    from modules.antfarm import roles as R
    w, col = exit_colony(monkeypatch, 1)
    n = col.nest
    pick_openable_room(w, col, 1)
    assert col.stats()["exits"] == 0 and col.stats()["exit_fails"] == 0
    assert col.room_check(C.ROOM_CHECK_S) and n.exits   # planned at once, from the picked state
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    t = 0.0
    while t < 6000.0 and not (n.exits and any(w.is_open(*c) for c in n.exits[0]["cells"][:2])):
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
    assert n.exits and not n.exits[0]["done"]
    col.exit_fails = 3
    snap = roundtrip(state.snapshot(w, col, 1.0))
    w2, c2, _ = state.restore(snap)
    assert c2.exit_fails == 3
    assert c2.nest.exits == n.exits
    assert c2.exit_digging() is c2.nest.exits[0]
    for a in c2.workers:
        a.life_d = 1e9
    for _ in range(12000):
        c2.food = C.FOOD_MAX
        c2.update(0.5)
        if c2.nest.exits[0]["done"]:
            break
    assert c2.nest.exits[0]["done"] and c2.stats()["exits"] == 1
    assert all(w2.is_open(*c) for c in c2.nest.exits[0]["cells"])
    # an old colony dict without the key loads with 0
    old = roundtrip(state.snapshot(w, col, 1.0))
    del old["colony"]["exit_fails"]
    assert state.restore(old)[1].exit_fails == 0


def test_exit_at_empty_plans_none(monkeypatch):
    w, col = exit_colony(monkeypatch, workers=80)
    col.traits["exit_at"] = []
    assert not col.exit_due()


def test_exit_at_third(monkeypatch):
    w, col = exit_colony(monkeypatch, workers=20)
    col.traits["exit_at"] = [20, 30, 45]
    assert col.exit_due()
    for i, k in enumerate((20, 30)):
        col.nest.exits.append({"done": True, "cells": [], "keep": (0, 0)})
    assert not col.exit_due()
    born(col, 44)
    assert not col.exit_due()
    born(col, 45)
    assert col.exit_due()


def test_plan_climb_room_order_follows_rng():
    picks = set()
    for seed in range(1, 9):
        w, col, cells = room_fixture()
        x2 = col.nest.keep[0] - 72
        y0 = max(w.surface[x] for x in range(x2, x2 + 12)) + 14
        c2 = [(x, y) for y in range(y0, y0 + 4) for x in range(x2, x2 + 12)]
        for c in c2:
            w.dig(*c)
        col.nest.rooms.append({"kind": "chain", "cells": c2, "floor": [], "done": True, "path": 50})
        col.rng = random.Random(seed)
        e = RM.plan_climb(col)
        if e:
            picks.add(e["room"])
    assert picks == {1, 2}


@pytest.mark.parametrize("side", (1, -1))
def test_forager_leaving_a_mouth_heads_away_from_it(side):
    """Coming out of an extra entrance on the lip that faces the other side, a searcher turns
    away from the hole instead of walking back in and out again (a knot at the mouth)."""
    w, col = make()
    n = col.nest
    x0 = n.x0 + 60 * side
    add_exit(col, x0, done=True, w=w)
    e = n.exits[0]
    x = e["keep"][0] - 1 if side > 0 else e["keep"][1] + 1     # the lip toward the founding mouth
    a = Ant("worker", x, w.surface[x] - 1, 0, C.WORKER_SPEED, col.rng, w)
    a.side, a.task, a.timer = side, "out", 100.0
    WK._run_forage(a, 0.1, col)
    assert a.task == "search"
    assert a.heading == (4 if side > 0 else 0)


def test_ant_in_the_funnel_holds_the_plug_back(monkeypatch):
    w, col, e = open_exit_colony(monkeypatch)
    for a in col.workers:
        a.x, a.y, a.task, a.carrying = col.queen.x, col.queen.y, "rest", None
    assert SH.everyone_in(col)
    high = min(y for _, y in e["plug"])
    a = col.workers[0]
    a.x, a.y = max((c for c in e["cells"] if c[1] < high), key=lambda c: c[1])
    a.task, a.carrying = "rest", None
    assert not SH.everyone_in(col)
    a.x, a.y = col.queen.x, col.queen.y
    assert SH.everyone_in(col)


def test_new_mouth_round_trip_and_old_exit_without_lip():
    w, col, cells = room_fixture()
    e = open_climb(col)
    col.nest.exits.append(e)
    n2 = state.nest_from_dict(roundtrip(state.nest_to_dict(col.nest)))
    assert n2.exits == col.nest.exits and isinstance(n2.exits[0]["lip"], tuple)
    add_exit(col, col.nest.keep[1] + 150)
    n3 = state.nest_from_dict(roundtrip(state.nest_to_dict(col.nest)))
    assert "lip" not in n3.exits[1]


def test_spoil_goes_to_the_founding_mound_until_the_breakthrough():
    w, col, cells = room_fixture()
    e = open_climb(col)
    col.nest.exits.append(e)
    assert not MO.broken(w, col.nest, e)
    top = next(c for c in e["cells"] if c[1] == col.nest.ground[c[0]])
    w.dig(*top)
    assert MO.broken(w, col.nest, e)


def test_no_spoil_beside_a_planned_exit_before_it_breaks_through(monkeypatch):
    from modules.antfarm import roles as R
    w, col = exit_colony(monkeypatch)
    n = col.nest
    pick_openable_room(w, col, 1)
    assert col.room_check(C.ROOM_CHECK_S) and n.exits
    e = n.exits[0]
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "dig")
    for a in col.workers:
        a.role, a.task, a.life_d = "dig", "", 1e9
    k0, k1 = e["keep"]
    calls = []
    real = col.exit_drop_x
    monkeypatch.setattr(col, "exit_drop_x",
                        lambda ex: calls.append(MO.broken(w, n, ex)) or real(ex))
    t = 0.0
    while t < 6000.0 and not e["done"]:
        col.food = C.FOOD_MAX
        col.update(0.5)
        t += 0.5
        if not MO.broken(w, n, e):
            assert not calls
            assert not any(w.material(x, y) == W.SPOIL
                           for x in range(k0 - 6, k1 + 7) for y in range(n.ground[x]))
    assert e["done"] and calls and all(calls)
