"""Controlled flooding (phase 17 block 2): a hand made nest with a founding chamber, a room
above and a small deep room on a passage."""
import json
import os

import pytest

from modules import load_module
from modules.antfarm import captions, roles
from modules.antfarm import config as C
from modules.antfarm import winged as WG
from modules.antfarm import workers as WK
from modules.antfarm import flood as FO
from modules.antfarm import queens as QN
from modules.antfarm import state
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


# Step 3: the course

def flooding(**kw):
    col = scene(**kw)
    assert FO.start(col)
    FO.step(col, 1.0)
    return col


def run(col, seconds, each=None, dt=10.0):
    for _ in range(int(seconds / dt)):
        if col.flood is None:
            break
        FO.step(col, dt)
        if each:
            each(col)


def test_whole_course_with_the_rain_ending_late():
    col = flooding()
    assert len(col.flood_cells) == 10 and col.flood["state"] == "rise"
    run(col, C.FLOOD_ROW_S)
    assert col.flood["level"] == 2 and len(col.flood_cells) == 20
    rev = col.flood_rev
    run(col, C.FLOOD_ROW_S)
    assert col.flood["state"] == "stand" and col.flood["top"] == 3 and col.flood_rev > rev
    run(col, C.FLOOD_STAND_S[0] + 100)
    assert col.flood["state"] == "stand"           # it still rains
    col.wx["rain"] = 0.0
    run(col, 20)
    assert col.flood["state"] == "drain"
    seen = []
    run(col, C.FLOOD_SOAK_S + 20, lambda c: seen.append(c.flood and c.flood["level"]))
    assert col.flood is None and not col.flood_cells
    levels = [v for v in seen if v]
    assert levels == sorted(levels, reverse=True) and set(levels) == {3, 2, 1}
    assert abs(levels.count(3) - levels.count(1)) <= 2


def test_it_stands_no_longer_than_the_most():
    col = flooding()
    run(col, 2 * C.FLOOD_ROW_S)
    run(col, C.FLOOD_STAND_S[1] - 20)
    assert col.flood["state"] == "stand"
    run(col, 40)
    assert col.flood["state"] == "drain"


def test_rain_that_ends_early_stops_the_rise():
    col = flooding()
    col.wx["rain"] = 0.0
    run(col, 20)
    assert col.flood["state"] == "stand" and col.flood["level"] == 1
    run(col, C.FLOOD_STAND_S[0] + C.FLOOD_SOAK_S + 40)
    assert col.flood is None


@pytest.mark.parametrize("who", ["brood", "home", "queen"])
def test_it_waits_and_gives_up(who):
    col = flooding()
    if who == "brood":
        col.brood.append({"stage": "egg", "age": 0.0, "pile": DEEP})
    elif who == "home":
        col.nest.home = DEEP
    else:
        col.queen.x, col.queen.y = 235, G + 45
    run(col, C.FLOOD_ROW_S * 3)
    assert col.flood["level"] == C.FLOOD_WET and col.flood["state"] == "rise"
    run(col, C.FLOOD_WAIT_S + 20)
    assert col.flood["state"] == "drain"


def test_it_goes_on_once_the_room_is_clear():
    col = flooding()
    col.brood.append({"stage": "egg", "age": 0.0, "pile": DEEP})
    run(col, C.FLOOD_ROW_S * 3)
    col.brood.clear()
    run(col, 20)
    assert col.flood["level"] == 3


def test_digging_into_the_water_lowers_it():
    col = flooding()
    run(col, C.FLOOD_ROW_S * 2)
    box(col, 240, G + 45, 4, 1)
    room(col, 244, G + 43, 6, 3)                    # joined at the third row
    run(col, 10)
    assert col.flood["state"] == "drain" and col.flood["level"] == 2
    assert len(col.flood_cells) <= 24


def test_a_room_that_is_gone_ends_it():
    col = flooding()
    col.nest.rooms[DEEP - 1]["done"] = False
    run(col, 10)
    assert col.flood is None


@pytest.mark.parametrize("state_", ["rise", "stand", "drain"])
def test_round_trip(state_):
    col = flooding()
    col.flood_carried = 3
    if state_ != "rise":
        run(col, 2 * C.FLOOD_ROW_S)
    if state_ == "drain":
        col.wx["rain"] = 0.0
        run(col, C.FLOOD_STAND_S[0] + 20)
    assert col.flood["state"] == state_
    d = state.colony_to_dict(col)
    d = json.loads(json.dumps(d))
    got = state.colony_from_dict(d, col.world)
    assert got.flood == col.flood and (got.flood_year, got.floods, got.flood_carried) == (1, 1, 3)
    got.wx["rain"] = col.wx["rain"]
    FO.step(got, 0.1)
    assert got.flood_cells == col.flood_cells


def test_an_old_save_has_no_flood():
    col = scene()
    d = state.colony_to_dict(col)
    for k in ("flood", "flood_year", "floods", "flood_carried"):
        del d[k]
    got = state.colony_from_dict(d, col.world)
    assert got.flood is None and got.floods == got.flood_year == got.flood_carried == 0


# Step 4: everyone out

def occupied(brood=4):
    """The deep room is the queen's, with brood and resting ants."""
    col = scene()
    col.nest.home = DEEP
    q = col.queen
    q.x, q.y, q.dir, q.task, q.timer = 236, G + 47, 0, "rest", 1e6
    for _ in range(brood):
        col.brood.append({"stage": "larva", "age": 0.0, "pile": DEEP, "fed": 0.0,
                          "hunger": 0.0, "neglect": 0.0})
    for i, a in enumerate(col.workers):
        a.role = "idle"
        if i < 10:
            a.x, a.y, a.task, a.room, a.timer = 231 + i % 8, G + 47, "rest", DEEP, 1e6
        else:
            a.task, a.room, a.timer = "rest", UPPER, 1e6
    col.food = 100.0
    col.queen.reserve = 1.0
    return col


def test_queen_brood_and_resting_ants_are_out_in_time(monkeypatch):
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    col = occupied()
    for a in col.workers:
        a.life_d = 1e6
    col.queen.life_d = 1e9
    brood, ants = len(col.brood), len(col.workers)
    assert FO.start(col)
    FO.step(col, 1.0)
    assert col.flood["to"] == UPPER and col.nest.home_to == UPPER
    assert any(a.task == "rescue" for a in col.workers)
    for _ in range(1200):
        col.wx["rain"] = 0.3
        col.update(0.5)
        if col.flood["level"] > C.FLOOD_WET:
            break
    assert col.flood["level"] == C.FLOOD_WET + 1
    wet = col.flood_cells
    assert col.home() == UPPER and col.nest.home_to is None
    assert not [b for b in col.brood if b.get("pile", 0) == DEEP]
    assert not [a for a in col.workers if a.held is not None and a.target[0] == DEEP]
    assert not [a for a in col.workers if a.task in ("home", "settle", "rest") and a.room == DEEP]
    assert (col.queen.x, col.queen.y) not in wet
    assert col.flood_carried > 0 and col.rescued == 0
    assert len(col.workers) == ants and len(col.brood) >= brood


def test_no_new_task_leads_into_the_room():
    col = occupied(brood=0)
    col.nest.home = 0
    col.queen.x, col.queen.y = 210, G + 25
    assert FO.start(col)
    assert DEEP not in col.finished() and col.pupa_target() != DEEP
    assert col.summary()["rooms"] == col.room_stats()["rooms"] == 2
    for a in col.workers:
        WK.pick_room(a, col)
        assert a.room != DEEP
    assert WG.pick_room(col) != DEEP
    FO.step(col, 1.0)
    col.items.append({"kind": "husk", "x": next(iter(col.flood_cells))[0],
                      "y": next(iter(col.flood_cells))[1]})
    assert not roles.refuse_inside(col)


def test_the_room_is_used_again():
    col = occupied(brood=0)
    col.wx["rain"] = 0.0
    assert FO.start(col)
    run(col, C.FLOOD_STAND_S[0] + C.FLOOD_SOAK_S + 100)
    assert col.flood is None and DEEP in col.finished()


def test_carriers_on_the_way_turn_round():
    col = occupied(brood=0)
    a = col.workers[20]
    a.task, a.carrying, a.held, a.target = "move", "brood", {"stage": "egg", "age": 0.0}, (DEEP, -1)
    col.nest.home = 0
    col.queen.x, col.queen.y = 210, G + 25
    assert FO.start(col)
    FO.step(col, 1.0)
    assert a.target == (0, -1)


def test_a_winged_ant_leaves_too():
    col = occupied(brood=0)
    w = type("W", (), {"task": "rest", "room": DEEP, "x": 235, "y": G + 47})()
    col.winged.append(w)
    assert FO.start(col)
    FO.step(col, 1.0)
    assert w.task == "home" and w.room != DEEP
    col.winged.clear()


def test_captions():
    col = occupied()
    a = col.workers[0]
    a.role, a.task, a.carrying, a.held = "nurse", "move", "brood", {"stage": "egg", "age": 0.0}
    assert captions.caption(a, col) == ("Nurse", "moving an egg")
    assert FO.start(col)
    assert captions.caption(a, col) == ("Nurse", "carrying the brood up")
    a.task, a.held, a.carrying = "rescue", None, None
    assert captions.caption(a, col) == ("Nurse", "carrying the brood up")
    col.intruder = type("B", (), {"state": "in"})()
    assert captions.caption(a, col) == ("Nurse", "carrying the brood deeper")


# Step 6: flag and tool

def test_the_demo_needs_no_rain():
    col = scene(workers=C.FLOOD_DEMO_WORKERS)
    col.wx["rain"], col.flood_soak, col.flood_year = 0.0, 0.0, 1
    col.winter = True                           # nor the season
    FO.demo(col)
    FO.step(col, 0.1)
    assert col.flood is not None
    run(col, C.FLOOD_ROW_S * 2 + 20)
    assert col.flood["level"] == col.flood["rows"]
    col.flood = None
    assert not FO.allowed(col)                  # later ones come once a year


def test_the_flag_sets_the_demo():
    m = load_module("antfarm", {"seed": 42, "data_dir": "data", "flood": True,
                                "weather_live": False, "weather_fixed": "clear",
                                "location": {"lat": 51.5, "lon": 0.0}})
    m.start()
    assert m.colony.flood_demo


def test_the_tool_on_the_test_save(tmp_path, monkeypatch):
    path = os.path.join(os.path.dirname(__file__), "data", "save-400x240.json.gz")
    monkeypatch.setattr(C, "SEASONS_ON", True)      # restore turns them off
    monkeypatch.setattr(C, "FLOOD_SHARE", 0.3)      # its rooms are too small for a tenth
    monkeypatch.syspath_prepend(os.path.join(os.path.dirname(__file__), "..", "tools"))
    import floods
    r = floods.run(path, home=True, limit=1.0)
    assert r is not None and r["room"] > 0 and r["rows_possible"] >= C.FLOOD_MIN_ROWS
    assert r["deaths_after"] == r["deaths_before"] and not r["over"]
