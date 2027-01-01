"""Old hollows (phase 18 block 1)."""
import json

import random

import pytest
from types import SimpleNamespace

from modules.antfarm import brood as B
from modules.antfarm import burrow as BR
from modules.antfarm import captions
from modules.antfarm import intruder as IN
from modules.antfarm import config as C
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import rooms as RM
from modules.antfarm import hollows as HO
from modules.antfarm import world as W
from modules.antfarm.nav import bfs
from modules.antfarm.nest import plan_nest
from modules.antfarm.roles import on_midden
from modules.antfarm.rooms import clay_row

from test_flood import scene

SEEDS = range(40)


def placed(seed):
    w = W.World(seed)
    HO.place(w, C.GRID_W // 2)
    return w


@pytest.fixture(scope="module")
def worlds():
    return [placed(s) for s in SEEDS]


def test_count_depth_clay_stone_edges_and_gap(worlds):
    counts = set()
    for w in worlds:
        counts.add(len(w.hollows))
        assert C.HOLLOW_N[0] <= len(w.hollows) <= C.HOLLOW_N[1]
        stones = W.World(w.seed).cells == W.STONE
        boxes = []
        for h in w.hollows:
            assert h["kind"] in C.HOLLOW_KINDS and not h["open"]
            for x, y in h["cells"]:
                assert C.ROOM_EDGE < x < C.GRID_W - C.ROOM_EDGE
                assert w.surface[x] + C.HOLLOW_DEPTH[0] <= y < clay_row()
                assert not stones[y, x] and w.material(x, y) == W.HOLLOW
                assert not w.is_open(x, y)
            xs, ys = [c[0] for c in h["cells"]], [c[1] for c in h["cells"]]
            box = (min(xs), min(ys), max(xs), max(ys))
            g = C.HOLLOW_GAP
            for b in boxes:
                assert (box[0] - g > b[2] or b[0] - g > box[2]
                        or box[1] - g > b[3] or b[1] - g > box[3])
            boxes.append(box)
        assert int((w.cells == W.HOLLOW).sum()) == sum(len(h["cells"]) for h in w.hollows)
    assert len(counts) > 3


def test_one_piece_and_finds_on_the_floor(worlds):
    seen = set()
    for w in worlds:
        for h in w.hollows:
            seen.add(h["kind"])
            assert len(HO.pieces(h["cells"])) == 1
            assert len(set(h["cells"])) == len(h["cells"])
            assert h["tunnel"] == {"root": len(h["cells"]), "cave": 0}.get(h["kind"], h["tunnel"])
            finds = h["seeds"] + ([h["husk"]] if h["husk"] else [])
            assert len({x for x, _ in finds}) == len(finds)
            room = set(h["cells"][h["tunnel"]:])
            assert all(c in room and (c[0], c[1] + 1) not in room for c in finds)
            if h["kind"] == "root":
                assert not finds
    assert seen == set(C.HOLLOW_KINDS)


def test_same_seed_same_hollows(worlds):
    again = placed(3)
    assert again.hollows == worlds[3].hollows
    assert (again.cells == worlds[3].cells).all()


def test_save_round_trip_and_an_old_world(worlds):
    w = next(w for w in worlds if any(h["seeds"] for h in w.hollows))
    d = json.loads(json.dumps(w.to_state()))
    back = W.World.from_state(d)
    assert back.hollows == w.hollows and (back.cells == w.cells).all()
    assert back.hollow_open == set()
    del d["hollows"]
    assert W.World.from_state(d).hollows == []
    assert W.World(1).hollows == []


G = 200


def flat(seed=1):
    """A world with a flat surface at row G and plain dirt below."""
    w = W.World(seed)
    for x in range(100, 500):
        for y in range(w.surface[x] - 12, G + 100):
            w.set_cell(x, y, W.AIR if y < G else W.DIRT)
        w.surface[x] = G
    return w


def block(w, x0, y0, width, height, kind="cave"):
    """A sealed hollow as a box."""
    cells = [(x, y) for y in range(y0, y0 + height) for x in range(x0, x0 + width)]
    for c in cells:
        w.set_cell(*c, W.HOLLOW)
    w.hollows.append(HO.record(kind, [], cells))
    return cells


def test_a_corner_keeps_it_sealed_and_a_side_opens_it():
    w = flat()
    cells = block(w, 200, G + 40, 20, 8)
    w.dig(199, G + 39)                      # a corner
    assert not w.hollows[0]["open"] and w.breaches == []
    w.dig(199, G + 40)
    h = w.hollows[0]
    assert h["open"] and h["by"] == (199, G + 40) and w.breaches == [0]
    assert all(w.material(*c) == W.TUNNEL and w.is_open(*c) for c in cells)
    assert w.hollow_open == set(cells)
    dist = bfs(w, [(199, G + 40, 0)])
    assert all(dist[y * C.GRID_W + x] >= 0 for x, y in cells)


def test_digging_its_own_cell_opens_it():
    w = flat()
    block(w, 200, G + 40, 20, 8)
    assert w.dig(205, G + 40) is None
    assert w.hollows[0]["open"] and w.hollows[0]["by"] == (205, G + 40)


def nest_in(w):
    nest = plan_nest(w, (300, G - 1), random.Random(3))
    nest.opened = True
    for c in nest.shaft + nest.chamber:
        w.dig(*c)
    return nest


def test_plans_do_not_see_a_sealed_hollow():
    a, b = flat(), flat()
    na, nb = nest_in(a), nest_in(b)
    block(b, 330, G + 40, 30, 10)
    ra = RM.plan_room(a, na, random.Random(5))
    rb = RM.plan_room(b, nb, random.Random(5))
    assert ra is not None and ra == rb


def test_a_growing_room_goes_on_beside_an_opened_one():
    w = flat()
    block(w, 200, G + 40, 20, 8)
    site = {"cells": []}
    near = (198, G + 42)                    # one soil column from the hollow
    assert RM.grow_ok(w, site, *near)       # sealed: it is soil
    w.dig(199, G + 40)
    w.set_cell(199, G + 40, W.DIRT)
    assert RM.grow_ok(w, site, *near)
    w.hollow_open = set()
    assert not RM.grow_ok(w, site, *near)


def test_the_beetle_never_breaks_in():
    class Col:
        pass

    col = Col()
    col.world = flat()
    col.nest = nest_in(col.world)
    block(col.world, 220, G + 20, 10, 6)
    for x, y, ok in ((224, G + 10, True), (224, G + 17, False), (224, G + 15, True),
                     (225, G + 22, False)):
        assert BR._cover(col, x, y, set(), set(), [], [], 0.0) is ok, (x, y)


def broken_into(seeds=3, husk=True):
    """The hand made nest of test_flood with a sealed burrow right of its founding chamber,
    broken into."""
    col = scene()
    w = col.world
    for a in col.workers:
        a.x, a.y, a.life_d, a.hunger = 210, G + 25, 1000.0, 0.0
    cells = block(w, 224, G + 18, 22, 8, "burrow")
    h = w.hollows[0]
    h["seeds"] = [(228 + 6 * k, G + 25) for k in range(seeds)]
    h["husk"] = (240, G + 25) if husk else None
    col.food = 0.5
    w.dig(223, G + 25)
    return col, h, cells


def run(col, sim_s, who, dt=0.1):
    """Only the hollow step and the ants in who."""
    for _ in range(int(sim_s / dt)):
        col.nav.tick(dt)
        HO.step(col, dt)
        for a in who:
            WK.update(a, dt, col)


def explorers(col):
    return [a for a in col.workers if a.task == "explore"]


def test_who_is_called():
    col, _, _ = broken_into()
    for a, role in zip(col.workers, ("test", "forage", "clean", "dig", "nurse")):
        a.role = role
    col.workers[4].y = G - 1                # above ground
    HO.step(col, 0.1)
    got = explorers(col)
    assert len(got) == C.HOLLOW_EXPLORERS
    assert all(a.role in ("dig", "idle", "nurse") and a.y >= G for a in got)
    assert [e["kind"] for e in col.events.items] == ["hollow"]
    assert [it["kind"] for it in col.items] == ["husk"] and col.world.hollows[0]["husk"] is None
    assert all(C.HOLLOW_EXPLORE_S[0] <= a.climb_t <= C.HOLLOW_EXPLORE_S[1] for a in got)


def test_no_rng_draw_without_a_break_in():
    col = scene()
    state_ = col.rng.getstate()
    HO.step(col, 500.0)
    assert col.rng.getstate() == state_


def test_it_looks_at_more_than_one_place():
    col, _, cells = broken_into(seeds=0, husk=False)
    HO.step(col, 0.1)
    a = explorers(col)[0]
    goals = set()
    for _ in range(900):
        run(col, 0.1, [a])
        if a.task != "explore":
            break
        if a.target[1] >= 0:
            goals.add(a.target[1:])
    assert len(goals) > 2 and goals <= set(cells)
    assert a.task != "explore"


def test_every_seed_ends_in_the_store_and_the_husk_on_the_midden():
    col, h, _ = broken_into()
    before = col.food_in
    HO.step(col, 0.1)
    cleaner = next(a for a in col.workers if a.task != "explore")
    cleaner.role = "clean"
    cleaner.role_t = 1e9
    who = explorers(col) + [cleaner]
    for a in who:
        a.role_t = 1e9
    for _ in range(600):
        run(col, 1.0, who)
        who += [a for a in explorers(col) if a not in who]
        if not h["seeds"] and col.food_in - before >= 3 * C.FOOD_LOAD - 1e-9 \
                and any(on_midden(it, col.world.surface) for it in col.items
                        if it["kind"] == "husk"):
            break
    assert not h["seeds"]
    assert col.food_in - before == pytest.approx(3 * C.FOOD_LOAD)
    assert any(it["kind"] == "husk" and on_midden(it, col.world.surface) for it in col.items)


def test_a_seed_from_a_hollow_is_carried_as_that_piece():
    col, h, _ = broken_into()
    a = col.workers[0]
    a.carrying = a.load = None
    a.x, a.y = h["seeds"][0]
    assert HO._take(a, col, h)
    assert a.carrying == "seed" and a.load["kind"] == "seed" and a.load["left"] == C.FOOD_LOAD


def test_an_alarm_in_the_middle_and_a_save():
    col, h, _ = broken_into()
    HO.step(col, 0.1)
    a = explorers(col)[0]
    run(col, 1.0, [a])
    back = state.ant_from_dict(json.loads(json.dumps(state.ant_to_dict(a))))
    assert back.task == "explore" and back.target == a.target and back.climb_t == a.climb_t
    for b in col.workers:
        b.task = "alarm"
    col.hollow_acc = 0.0
    HO.step(col, C.HOLLOW_AGAIN_S + 1)
    assert not explorers(col)
    for b in col.workers:
        b.task = ""
    HO.step(col, C.HOLLOW_AGAIN_S + 1)
    assert len(explorers(col)) == 1


def test_captions():
    col, _, _ = broken_into()
    HO.step(col, 0.1)
    a = explorers(col)[0]
    assert captions.caption(a, col)[1] == "exploring an old hollow"


def test_the_way_in_is_never_packed():
    col, _, _ = broken_into()
    col.nest.spurs.append({"cells": [(223, G + 25)], "room": 0, "done": True, "used": -1e9})
    HO.step(col, 0.1)
    assert col.nest.spurs[0]["hollow"]
    for _ in range(200):
        col.fill_check()
    assert not col.nest.spurs[0].get("fill")


# As a room

def adopted(**kw):
    col, h, cells = broken_into(**kw)
    n = col.nest
    assert HO.adopt(col)
    return col, h, cells, n.rooms[-1]


def test_it_becomes_a_room_with_a_floor():
    col, h, cells, r = adopted()
    assert h["room"] and r["done"] and r["shape"] == r["kind"] == "hollow"
    assert set(r["cells"]) <= set(cells) and len(r["cells"]) >= C.HOLLOW_ROOM_CELLS
    assert {y for _, y in r["floor"]} == {G + 25}
    assert r["near"] != r["far"] and r["path"] > 0
    assert not HO.adopt(col)
    i = len(col.nest.rooms)
    assert i in col.finished() and col.pile_stand(i)
    back = state.nest_from_dict(json.loads(json.dumps(state.nest_to_dict(col.nest))))
    assert back.rooms[-1] == r


def test_ants_rest_in_it_and_pupae_may_lie_there():
    col, _, cells, _ = adopted(seeds=0, husk=False)
    i = len(col.nest.rooms)
    a = col.workers[0]
    a.role, a.role_t = "idle", 1e9
    WK.go_home(a, col)
    a.room = i
    run(col, 60.0, [a])
    assert (a.x, a.y) in set(cells)
    col.nest.rooms[0]["path"] = col.nest.rooms[1]["path"] = 999
    assert col.pupa_target() == i


def test_a_child_room_is_valid():
    col, _, _, r = adopted()
    rng = random.Random(1)
    assert any(RM.valid(col.world, col.nest, RM.candidate(r, k, rng, world=col.world))
               for k in RM.KINDS for _ in range(200))


def test_adopted_late_while_a_room_grows():
    col, h, _ = broken_into()
    n = col.nest
    n.rooms.append({"cells": [(100, 100)], "floor": [], "side": 1, "done": False, "seed": (100, 100),
                    "path": 1})
    before = list(n.rooms)
    assert not HO.adopt(col) and not h["room"] and n.rooms == before
    n.rooms[-1]["done"] = True
    assert HO.adopt(col) and n.rooms[:-1] == before


def test_a_cut_up_or_small_one_is_left_alone():
    col, h, cells = broken_into()
    n = col.nest
    n.spurs.append({"cells": [c for c in cells if c[0] == 235], "room": 0, "done": True})
    count = len(n.rooms)
    assert not HO.adopt(col) and h["room"] and len(n.rooms) == count


def test_one_cut_along_its_floor_is_left_alone():
    col, h, cells = broken_into()
    n = col.nest
    cut = [c for c in cells if c[0] < 238 and c[1] >= G + 24]   # floor left in 8 columns
    n.spurs.append({"cells": cut, "room": 0, "done": True})
    count = len(n.rooms)
    assert not HO.adopt(col) and h["room"] and len(n.rooms) == count


@pytest.mark.parametrize("by", (223, 246))
def test_the_heap_lies_away_from_where_it_was_broken_into(by):
    col = scene()
    w = col.world
    cells = block(w, 224, G + 18, 22, 8, "burrow")
    w.hollows[0]["tunnel"] = 4                  # a stump at its left top
    w.dig(by, G + 25)
    assert HO.adopt(col)
    r = col.nest.rooms[-1]
    assert set(r["cells"]) <= set(cells)
    assert r["side"] == (1 if by < 224 else -1)
    assert (r["far"] - r["near"]) * r["side"] > 0


def test_no_later_room_digs_under_it():
    w = flat()
    block(w, 200, G + 40, 20, 8)
    w.dig(199, G + 40)
    site = {"cells": []}
    for y in range(G + 48, G + 48 + C.ROOM_GAP):
        assert not RM.grow_ok(w, site, 210, y)
    assert RM.grow_ok(w, site, 210, G + 48 + C.ROOM_GAP)
    assert RM.grow_ok(w, site, 198, G + 44)     # beside it is free


def test_the_beetle_stops_at_a_hollow_laid_over_its_line():
    w = flat()
    block(w, 220, G + 20, 10, 6)
    spur = {"cells": [], "keep": (224, 224)}
    col = SimpleNamespace(world=w, nest=SimpleNamespace(
        burrow=lambda: spur, ground=w.surface, chamber=[], shaft=[], plug=[], rooms=[], spurs=[],
        exits=[], home_to=None), home=lambda: 0, pantry=lambda: None, pantries=lambda: [])
    s = SimpleNamespace(track=SimpleNamespace(cells=[((224, G + 20), G + 20)]), reached=0)
    assert not IN._dig_to(col, s, G + 30)
    assert not w.hollows[0]["open"]


def test_it_does_not_count_towards_room_max():
    col, _, _, _ = adopted()
    assert col.dug_rooms() == len(col.nest.rooms) - 1


def test_an_extra_queen_in_it_has_her_heap_on_its_floor():
    col, _, _, r = adopted()
    i = len(col.nest.rooms)
    x, y = col.pile_anchor(i)
    assert (x, y) in r["floor"]
    assert all(c in r["floor"] for c in B.pile_floor(col.nest, i)[0])
    brood = [dict(B.new_egg(pile=i), stage=s) for s in ("egg", "larva", "pupa") * 4]
    laid = B.pile_layout(brood, col.nest)
    assert len(laid) == len(brood)
    xs = [fx for fx, _ in r["floor"]]
    for _, left, top in laid:
        assert min(xs) * C.SCALE <= left <= (max(xs) + 1) * C.SCALE
        assert top < (y + 1) * C.SCALE


def test_the_demo_breaks_into_a_burrow_beside_a_room():
    col = scene()
    col.world.hollows.clear()
    HO.demo(col)
    state_ = col.rng.getstate()
    for _ in range(20):
        HO.step(col, 0.5)
    assert len(col.world.hollows) == 1
    h = col.world.hollows[0]
    assert h["kind"] == "burrow" and len(h["seeds"]) == 3 and not h["open"]
    assert col.rng.getstate() == state_
    for _ in range(int(HO.DEMO_DIG_S / 0.5) + 1):
        HO.step(col, 0.5)
    assert h["open"] and col.hollow_demo is None
