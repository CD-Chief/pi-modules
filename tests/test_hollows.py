"""Old hollows (phase 18 block 1)."""
import json

import pytest

from modules.antfarm import config as C
from modules.antfarm import hollows as HO
from modules.antfarm import world as W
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
