"""Old hollows (phase 18 block 1)."""
import json

import random

import pytest

from modules.antfarm import burrow as BR
from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from modules.antfarm import hollows as HO
from modules.antfarm import world as W
from modules.antfarm.nav import bfs
from modules.antfarm.nest import plan_nest
from modules.antfarm.rooms import clay_row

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
