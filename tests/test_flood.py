"""Controlled flooding (phase 17 block 2): a hand made nest with a founding chamber, a room
above and a small deep room on a passage."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import flood as FO
from modules.antfarm import queens as QN
from modules.antfarm import world as W

from test_spider import make

G = 200
DEEP, UPPER = 1, 2


def box(col, x0, y0, width, height):
    cells = [(x, y) for y in range(y0, y0 + height) for x in range(x0, x0 + width)]
    for c in cells:
        col.world.dig(*c)
    return cells


def room(col, x0, y0, width, height):
    cells = box(col, x0, y0, width, height)
    col.nest.rooms.append({"cells": cells, "floor": [(x, y0 + height - 1) for x in
                           range(x0, x0 + width)], "side": 1, "done": True, "path": 1})
    return len(col.nest.rooms)


def scene(workers=60):
    """The queen lives in the founding chamber; rooms 1 (deep, 10 x 8) and 2 (above)."""
    col = make(workers)
    n, w = col.nest, col.world
    for x in range(140, 340):
        for y in range(w.surface[x] - 12, G + 90):
            w.set_cell(x, y, W.AIR if y < G else W.GRASS if y == G else W.DIRT)
        w.surface[x] = G
        n.ground[x] = G
    n.rooms, n.exits, n.spurs, n.work, n.todo, n.plug = [], [], [], [], [], []
    n.x0, n.x1, n.keep = 200, 201, (198, 203)
    n.shaft = box(col, 200, G, 2, 42)
    n.chamber = box(col, 202, G + 20, 21, 6)
    n.floor = [(x, G + 25) for x in range(202, 223)]
    box(col, 202, G + 40, 28, 2)
    assert room(col, 230, G + 40, 10, 8) == DEEP
    box(col, 190, G + 30, 10, 2)
    assert room(col, 170, G + 30, 20, 8) == UPPER
    q = col.queen
    q.phase, q.x, q.y = "colony", 210, G + 25
    for i, a in enumerate(col.workers):
        a.x, a.y = 202 + i % 20, G + 25
    col.wx["rain"] = 0.3
    col.flood_soak = float(C.FLOOD_RAIN_S)
    return col


# Step 2: when and where

def test_the_scene_floods():
    col = scene()
    rng = col.rng.getstate()
    assert FO.lowest(col) == DEEP
    wets = FO.levels(col, DEEP)
    assert [len(w) for w in wets] == [10, 20, 30]
    assert FO.allowed(col) and FO.start(col)
    assert col.flood["room"] == DEEP and col.flood["to"] == 0 and col.flood["rows"] == 3
    assert col.floods == 1 and col.flood_year == 1
    assert [e["kind"] for e in col.events.items] == ["flood"]
    assert col.rng.getstate() == rng


@pytest.mark.parametrize("why", ["nest", "shut", "ended", "winter", "flood", "beetle", "burrow",
                                 "home_to", "coming", "entering", "few", "soak", "rain", "year"])
def test_each_condition_alone_stops_it(monkeypatch, why):
    col = scene()
    assert FO.allowed(col)
    if why == "nest":
        col.nest = None
    elif why == "shut":
        col.nest.opened = False
    elif why == "ended":
        monkeypatch.setattr(col, "ended", lambda: True)
    elif why == "winter":
        col.winter = True
    elif why == "flood":
        col.flood = {}
    elif why == "beetle":
        col.intruder = object()
    elif why == "burrow":
        col.nest.spurs.append({"beetle": True, "keep": (0, 0), "cells": []})
    elif why == "home_to":
        col.nest.home_to = UPPER
    elif why == "coming":
        monkeypatch.setattr(QN, "coming", lambda c: [1])
    elif why == "entering":
        col.extra_queens = [type("Q", (), {"phase": "enter"})()]
    elif why == "few":
        del col.workers[C.FLOOD_WORKERS - 1:]
    elif why == "soak":
        col.flood_soak -= 1
    elif why == "rain":
        col.wx["rain"] = 0.0
    else:
        col.flood_year = 1
    assert not FO.allowed(col)


def test_soak_counter():
    col = scene()
    col.flood_soak = 0.0
    col.wx["rain"] = 0.5
    FO.soak(col, 100)
    assert col.flood_soak == 50
    col.wx["rain"] = C.SHELTER_RAIN - 0.01
    FO.soak(col, 40)
    assert col.flood_soak == 30
    FO.soak(col, 1e6)
    assert col.flood_soak == 0
    col.wx["rain"] = 1.0
    FO.soak(col, 1e6)
    assert col.flood_soak == C.FLOOD_RAIN_S


def test_share_and_fewest_rows(monkeypatch):
    col = scene()
    monkeypatch.setattr(C, "FLOOD_SHARE", 0.06)     # 22 cells: two rows of ten
    assert [len(w) for w in FO.levels(col, DEEP)] == [10, 20]
    monkeypatch.setattr(C, "FLOOD_SHARE", 0.04)     # one row: no flood
    assert FO.levels(col, DEEP) == [] and not FO.start(col) and col.flood is None


def test_it_touches_no_other_room():
    col = scene()
    box(col, 240, G + 46, 6, 1)
    room(col, 246, G + 40, 10, 8)
    col.nest.rooms[-1]["floor"] = [(x, G + 46) for x in range(246, 256)]
    assert len(FO.levels(col, DEEP)) == 0           # the second row would reach it


def test_it_cuts_no_way_to_a_room():
    col = scene()
    box(col, 240, G + 45, 6, 1)                     # a low passage, then up to a room
    box(col, 245, G + 33, 1, 12)
    room(col, 246, G + 30, 10, 4)
    assert len(FO.levels(col, DEEP)) == 2


def test_pantry_and_queens_rooms_are_left_out(monkeypatch):
    col = scene()
    third = room(col, 150, G + 30, 10, 8)
    box(col, 160, G + 30, 10, 2)
    col.nest.rooms[DEEP - 1]["shape"] = "pantry"
    assert FO.lowest(col) in (UPPER, third)
    del col.nest.rooms[DEEP - 1]["shape"]
    monkeypatch.setattr(QN, "rooms_taken", lambda c: {DEEP})
    assert FO.lowest(col) != DEEP
    monkeypatch.setattr(QN, "rooms_taken", lambda c: {DEEP, third})
    assert FO.lowest(col) == UPPER
    col.nest.rooms[third - 1]["done"] = False
    col.nest.rooms[UPPER - 1]["shape"] = "pantry"
    monkeypatch.setattr(QN, "rooms_taken", lambda c: set())
    assert FO.lowest(col) is None                   # only the founding chamber would stay dry


def test_tried_once_a_minute():
    col = scene()
    FO.step(col, C.FLOOD_TRY_S - 1)
    assert col.flood is None
    FO.step(col, 1)
    assert col.flood is not None
