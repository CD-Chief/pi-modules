"""The beetle's burrow (phase 16 block 4)."""
import pytest

from modules.antfarm import burrow as BR
from modules.antfarm import config as C
from modules.antfarm import roles
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import world as W

from test_spider import make

ANGLE = 45.0
G = 200


def scene(workers=10, width=30, offset=50):
    """A flat nest with one finished room, deeper and to the right of the burrow's mouth."""
    col = make(workers)
    n, w = col.nest, col.world
    x0 = n.x0 + offset
    for x in range(x0 - 60, x0 + 110):
        for y in range(w.surface[x] - 12, G + 80):
            w.set_cell(x, y, W.AIR if y < G else W.GRASS if y == G else W.DIRT)
        w.surface[x] = G
        n.ground[x] = G
    left = x0 + 25
    cells = [(x, y) for x in range(left, left + width) for y in range(G + 26, G + 34)]
    for c in cells:
        w.dig(*c)
    n.rooms.append({"cells": cells, "floor": [(x, G + 33) for x in range(left, left + width)], "side": 1,
                    "done": True})
    return col, x0


def burrow(col, x0, dug=True):
    t = BR.trace(col, x0, ANGLE, 1)
    assert t is not None
    b = BR.record(col.nest, t)
    if dug:
        for c in b["cells"]:
            col.world.dig(*c)
    return t, b


def closed(col, b):
    return not any(col.world.is_open(*c) for c in b["cells"])


def run(col, seconds, dt=1.0):
    for _ in range(int(seconds / dt)):
        BR.step(col, dt)


def test_a_valid_line_ends_in_the_room():
    col, x0 = scene()
    t, b = burrow(col, x0, dug=False)
    assert t["room"] == 1
    assert t["points"][0] == (x0, G)
    assert abs(t["points"][2][1] - (G + 30)) < 1.0
    assert t["points"][-1][0] == x0 + 25 + 30 - 1 - 4
    assert all(y >= G for _, y in t["cells"])
    assert b["cells"][-1] == t["cells"][0] and b["fill"] is False
    lo, hi = b["keep"]
    assert lo < x0 < hi and col.nest.in_keep(lo) and col.nest.in_keep(hi)
    assert not col.nest.in_keep(hi + 1)
    assert col.nest.burrow() is b


@pytest.mark.parametrize("why", ["keep", "spoil", "stone", "shaft", "exit", "plug", "growing",
                                 "home", "home_to", "pantry", "edge", "clay", "long", "short",
                                 "narrow"])
def test_each_reason_for_none(monkeypatch, why):
    col, x0 = scene(width=17 if why == "narrow" else 30)
    n, w = col.nest, col.world
    mid = (x0 + 14, G + 14)
    if why == "keep":
        n.keep = (x0 + 8, x0 + 9)
    elif why == "spoil":
        w.set_cell(x0 - 8, G - 1, W.SPOIL)
    elif why == "stone":
        w.set_cell(*mid, W.STONE)
    elif why == "shaft":
        n.shaft.append(mid)
    elif why == "exit":
        n.exits.append({"cells": [mid], "plug": [], "keep": (0, 0), "done": True})
    elif why == "plug":
        n.plug.append(mid)
    elif why == "growing":
        n.rooms.insert(0, {"cells": [mid], "floor": [], "done": False})
    elif why == "home":
        n.home = 1
    elif why == "home_to":
        n.home_to = 1
    elif why == "pantry":
        n.rooms[0]["shape"] = "pantry"
    elif why == "edge":
        assert BR.trace(col, C.GRID_W - 10, ANGLE, 1) is None
        return
    elif why == "clay":
        monkeypatch.setattr(BR.RM, "clay_row", lambda: G + 20)
    elif why == "long":
        monkeypatch.setattr(C, "BURROW_LEN", (12, 25))
    elif why == "short":
        monkeypatch.setattr(C, "BURROW_LEN", (60, 80))
    assert BR.trace(col, x0, ANGLE, 1) is None


def test_it_counts_against_neither_spurs_nor_stats():
    col, x0 = scene()
    burrow(col, x0)
    col.traits["exit_at"] = (1,)
    assert not col.exit_due()
    assert col.room_stats()["spurs"] == 0


def test_the_ants_close_it_and_the_grass_is_back():
    col, x0 = scene()
    _, b = burrow(col, x0)
    mouth = [(x, y) for x, y in b["cells"] if y == G]
    assert col.fill_target() is None            # not filling yet
    b["fill"] = True
    assert roles.decide(col)["dig"] >= C.BURROW_STIM
    a = col.workers[0]
    a.role, a.x, a.y = "dig", x0, G - 1
    WK._start_dig(a, col)
    assert a.task == "pack" and a.target == b["cells"][0]
    for _ in range(3000):
        c = col.fill_target()
        if c is None:
            if col.nest.burrow() is None:
                break
            col.fill_wait = 0.0
            continue
        a.target, a.task, a.timer = c, "pack", 0.0
        WK._run_pack(a, 1.0, col)
        assert col.fill_wait == C.BURROW_GAP_S
        col.fill_wait = 0.0
    assert col.nest.burrow() is None and closed(col, b)
    assert mouth and all(col.world.material(*c) == W.GRASS for c in mouth)
    assert any(col.world.material(*c) == W.SPOIL for c in b["cells"])


@pytest.mark.parametrize("case", ["winter", "empty", "item", "ant"])
def test_it_closes_by_itself(case):
    col, x0 = scene()
    _, b = burrow(col, x0)
    b["fill"] = True
    cell = b["cells"][len(b["cells"]) // 2]
    if case == "winter":
        col.winter = True
    elif case == "empty":
        col.workers = []
    elif case == "item":
        col.items.append({"kind": "husk", "x": cell[0], "y": cell[1]})
    else:
        col.workers[0].x, col.workers[0].y = cell
    run(col, C.BURROW_OPEN_S - 2)
    assert not closed(col, b)
    run(col, 250)
    if case == "ant":
        assert col.nest.burrow() is b           # the ant holds the rest open
        run(col, 400)
        assert col.workers[0].y < G
    assert col.nest.burrow() is None and closed(col, b)
    if case == "item":
        assert col.items[-1]["y"] < G


def test_other_passages_fill_as_before():
    col, x0 = scene()
    cells = [(x0 - 30, G + 20 + i) for i in range(4)]
    for c in cells:
        col.world.dig(*c)
    col.nest.spurs.append({"cells": cells, "done": True, "fill": True})
    assert col.fill_target() == cells[-1]
    burrow(col, x0)
    assert col.fill_target() == cells[-1]       # a burrow not yet filling waits


def test_a_save_keeps_it():
    col, x0 = scene()
    _, b = burrow(col, x0)
    d = state.nest_to_dict(col.nest)
    n = state.nest_from_dict(d)
    assert n.burrow()["cells"] == b["cells"] and n.in_keep(b["keep"][0])
