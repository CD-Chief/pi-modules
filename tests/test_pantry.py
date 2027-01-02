import random

import pytest


from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import rooms as RM
from modules.antfarm import state as S
from modules.antfarm import store as ST
from modules.antfarm import workers as WK
from modules.antfarm.ants import Ant

from test_opening import fast, opened_colony
from test_brood_rooms import add_room


def born(col, n):
    """Make exactly n born workers (copies of the first one)."""
    base = [a for a in col.workers if a.role != "test"]
    tests = [a for a in col.workers if a.role == "test"]
    while len(base) < n:
        base.append(base[0])
    col.workers[:] = base[:n] + tests


def colony(monkeypatch, seed=1, workers=C.PANTRY_N):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    col.nest.rooms[:] = []
    col.nest.work = []
    col.brood = []
    col.room_acc = C.ROOM_CHECK_S
    monkeypatch.setattr(RM, "room_need", lambda c: 0.0)
    born(col, workers)
    return w, col


def finish_pantry(w, col, seed=3):
    n = col.nest
    for k in range(20):
        site = RM.plan_room(w, n, random.Random(seed * 13 + k), pantry=True)
        if site is not None:
            break
    assert site is not None
    for c in RM.work_cells(w, site):
        w.dig(*c)
    cache, rng = RM.new_cache(), random.Random(seed)
    while len(RM.chamber_cells(w, site)) < site["target"]:
        fs = RM.grow_faces(w, site, cache, rng, 1)
        if not fs:
            break
        w.dig(*fs[0])
        RM.grow_dug(site, fs[0], cache)
    RM.grow_finish(w, site)
    site["done"] = True
    n.rooms.append(site)
    return len(n.rooms)


def test_below_threshold_no_pantry(monkeypatch):
    w, col = colony(monkeypatch, workers=C.PANTRY_N - 1)
    assert not col.pantry_due()
    col.room_check(0.0)
    assert col.nest.rooms == []


def test_pantry_planned_at_threshold(monkeypatch):
    w, col = colony(monkeypatch)
    assert col.pantry_due()
    col.room_check(0.0)
    assert len(col.nest.rooms) == 1
    r = col.nest.rooms[0]
    assert r["shape"] == "pantry" and r["half"] == list(C.PANTRY_HALF)
    import math
    assert r["target"] == int(0.9 * math.pi * C.PANTRY_HALF[0] * C.PANTRY_HALF[1])
    assert not col.pantry_due()           # one per nest, even while being dug
    assert col.pantry() == 0


def test_shortest_path(monkeypatch):
    w, col = colony(monkeypatch)
    n = col.nest
    seed = 17
    cands = RM.candidates(w, n, random.Random(seed), pantry=True)
    ok = [s for s in cands if RM.valid(w, n, s)]
    best = RM.plan_room(w, n, random.Random(seed), pantry=True)
    assert best is not None
    assert best["path"] == min(s["path"] for s in ok)
    assert best["shape"] == "pantry"


def test_planned_at_room_max_and_under_fill(monkeypatch):
    w, col = colony(monkeypatch)
    n = col.nest
    n.rooms[:] = [dict(add_dummy(i)) for i in range(C.ROOM_MAX)]
    for _ in range(20):             # a draw may find no site: the next check tries again
        col.room_acc = C.ROOM_CHECK_S
        col.room_check(0.0)
        if len(n.rooms) > C.ROOM_MAX:
            break
    assert len(n.rooms) == C.ROOM_MAX + 1
    assert n.rooms[-1]["shape"] == "pantry"


def add_dummy(i):
    return {"done": True, "shape": "gallery", "floor": [], "path": 99, "cells": [],
            "floor_y": 0, "near": 0, "far": 0, "side": 1, "tunnel": 0}


def test_finished_pantry_named(monkeypatch):
    w, col = colony(monkeypatch)
    i = finish_pantry(w, col)
    assert col.pantry() == i
    assert not col.pantry_due()


def test_pantry_is_not_used_for_other_things(monkeypatch):
    w, col = colony(monkeypatch)
    add_room(w, col, 5)
    i = finish_pantry(w, col)
    assert col.pupa_target() != i
    assert col.warm_room() != i
    assert col.home() != i
    a = col.workers[0]
    seen = set()
    for _ in range(300):
        WK.pick_room(a, col)
        seen.add(a.room)
    assert i not in seen and 0 in seen


# Step 2: the store follows the pantry

def pantry_colony(monkeypatch):
    w, col = colony(monkeypatch)
    i = finish_pantry(w, col)
    col.workers[:] = []
    col.brood[:] = []
    col.queen.next_lay = 1e9
    return w, col, i


def floor_cell(w, col, i):
    f = WK.room_field(col, i)
    floor = col.nest.floor if i == 0 else col.nest.rooms[i - 1]["floor"]
    return next((x, y) for x, y in sorted(floor)
                if w.walk[y * C.GRID_W + x] and f.dist[y * C.GRID_W + x] == 0)


def forager(col, x, y):
    from test_death import born as mk
    a = mk(col, x, y)
    a.role, a.task, a.carrying, a.crop, a.hunger = "forage", "home", "crop", 0.3, 0.0
    a.role_t = 1e9
    return a


def test_store_field_follows_pantry(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    assert col.pantry() == i
    assert WK.store_field(col) is WK.room_field(col, i)
    col.nest.rooms[i - 1]["done"] = False
    assert WK.store_field(col) is WK.chamber_field(col)


def test_forager_unloads_on_pantry_floor(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    col.food = 1.0
    x, y = floor_cell(w, col, i)
    a = forager(col, x, y)
    WK.update(a, 0.1, col)
    assert a.carrying is None
    assert col.food == pytest.approx(1.3)


def test_forager_on_founding_floor_walks_on(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    col.food = 1.0
    x, y = floor_cell(w, col, 0)
    a = forager(col, x, y)
    WK.update(a, 0.1, col)
    assert a.carrying == "crop" and col.food == 1.0


def test_nurse_fills_at_pantry_floor(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    col.brood.append({"stage": "larva", "age": 100.0, "fed": 0.0, "pile": 0,
                      "hunger": 0.0, "neglect": 0.0})
    col.food = 1.0
    x, y = floor_cell(w, col, i)
    from test_death import born as mk
    a = mk(col, x, y)
    a.role, a.crop, a.task, a.timer, a.hunger = "nurse", 0.0, "fill", 1e9, 0.0
    WK.update(a, 0.1, col)
    assert a.crop == pytest.approx(C.NURSE_CROP)
    assert col.food == pytest.approx(1.0 - C.NURSE_CROP)


def test_nurse_on_founding_floor_does_not_fill_with_pantry(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    col.brood.append({"stage": "larva", "age": 100.0, "fed": 0.0, "pile": 0,
                      "hunger": 0.0, "neglect": 0.0})
    col.food = 1.0
    x, y = floor_cell(w, col, 0)
    from test_death import born as mk
    a = mk(col, x, y)
    a.role, a.crop, a.task, a.timer, a.hunger = "nurse", 0.0, "fill", 1e9, 0.0
    WK.update(a, 0.1, col)
    assert a.crop == 0.0


def crew(col, n):
    """n born workers."""
    a = Ant("worker", *col.nest.floor[0], 0, 1.0, random.Random(1), col.world)
    a.role = "idle"
    col.workers[:] = [a] * n


def fill_up(col):
    """Put pieces down until the food rooms take no more."""
    k = 0
    while ST.open_room(col) is not None:
        big = {"kind": "caterpillar", "look": k, "left": C.FOOD_LOAD}
        assert ST.add(col, big) or ST.add(col, dict(big, kind="seed"))
        k += 1
        assert k < 500
    while ST.add(col, {"kind": "seed", "look": k, "left": C.FOOD_LOAD}):
        k += 1


def test_another_food_room_when_full_and_short(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    crew(col, 60)
    col.food = 0.0
    assert ST.cap(col) < ST.need(col) and not col.pantry_due()
    fill_up(col)
    for _ in range(int(C.PANTRY_FULL_S / C.ROOM_CHECK_S)):
        assert not col.pantry_due()
        ST.step(col, C.ROOM_CHECK_S)
    assert col.pantry_due()
    crew(col, C.PANTRY_N)                         # few ants: what there is is enough
    assert not col.pantry_due()
    crew(col, 60)
    ST.eat(col, 0.3)                              # room again: the wait starts over
    ST.step(col, C.ROOM_CHECK_S)
    assert col.full_s == 0 and not col.pantry_due()


def test_a_failed_search_for_another_room_keeps_the_wait(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    crew(col, 60)
    fill_up(col)
    monkeypatch.setattr(RM, "crowd", lambda c: C.ROOM_FILL + 1.0)
    monkeypatch.setattr(RM, "plan_room", lambda *a: None)
    col.full_s, col.room_acc = C.PANTRY_FULL_S / 2, C.ROOM_CHECK_S
    fails = col.room_fails
    col.room_check(0.0)
    assert col.room_fails == fails + 1 and col.full_s >= C.PANTRY_FULL_S / 2
    col.full_s, col.room_acc = C.PANTRY_FULL_S, C.ROOM_CHECK_S
    col.room_check(0.0)                     # the search for a food room: the wait starts over
    assert col.room_fails == fails + 2 and col.full_s == C.ROOM_CHECK_S


def test_it_is_as_big_as_what_is_missing(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    first = col.nest.rooms[i - 1]["target"]
    sizes = []
    for n in (60, 120):
        crew(col, n)
        fill_up(col)
        col.full_s, col.room_acc = C.PANTRY_FULL_S, C.ROOM_CHECK_S
        rooms = len(col.nest.rooms)
        for _ in range(20):
            col.room_check(0.0)
            if len(col.nest.rooms) > rooms:
                break
            col.full_s, col.room_acc = C.PANTRY_FULL_S, C.ROOM_CHECK_S
        r = col.nest.rooms[-1]
        assert r["shape"] == "pantry" and r["wanted"] and not r["done"]
        want = (ST.need(col) - ST.cap(col)) / C.FOOD_LOAD * C.PIECE_CELLS
        assert r["target"] == pytest.approx(want, abs=1) and r["target"] > first
        sizes.append(r["target"])
        assert not col.pantry_due()               # one at a time
        del col.nest.rooms[-1]
        col.nest.work = []
    assert sizes[1] > 1.5 * sizes[0]


def test_no_limit_on_food_rooms(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    before, crowd = col.dug_rooms(), RM.room_cells(col.nest, w)
    for k in range(3):
        j = finish_pantry(w, col, seed=5 + k)
        col.nest.rooms[j - 1]["wanted"] = True
    assert len(col.pantries()) == 4 and col.pantry() == i
    assert col.dug_rooms() == before and RM.room_cells(col.nest, w) == crowd
    crew(col, 200)
    fill_up(col)
    assert {p["room"] for p in col.pieces} == set(col.pantries())
    col.full_s = C.PANTRY_FULL_S
    assert col.pantry_due() == (ST.cap(col) < ST.need(col))
    a = col.workers[0]
    for _ in range(40):
        WK.pick_room(a, col)
        assert a.room not in col.pantries()


def test_full_leaves_seeds_outside(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    x = col.nest.x1 + 20
    y = int(w.surface[x]) - 1
    for kind, left in (("seed", True), ("insect", True), ("honeydew", False), ("grub", False)):
        col.foods = [{"kind": kind, "x": x, "y": y, "t": 0.0, "dir": 1,
                      "left": C.BIG_PREY["grub"][0] if kind == "grub" else 2}]
        FD.reindex(col)
        col.full_s = 0.0
        assert FD.touching(col, x, y) is not None
        col.full_s = 30.0
        assert (FD.touching(col, x, y) is None) == left


def test_a_load_without_a_place_is_fed_to_nestmates(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    fill_up(col)
    a, b = Ant("worker", 0, 0, 0, 1.0, random.Random(1)), Ant("worker", 0, 0, 0, 1.0, random.Random(2))
    for c, h in ((a, 0.1), (b, 0.5)):
        c.role, c.hunger = "forage", h
        c.x, c.y = next((x, y) for x, y in col.nest.rooms[i - 1]["floor"] if w.walk[y * C.GRID_W + x])
    col.workers[:] = [a, b]
    a.task, a.carrying = "home", "seed"
    a.load = {"kind": "seed", "look": 1, "left": C.FOOD_LOAD}
    n, inn, used, over = len(col.pieces), col.food_in, col.food_used, col.food_over
    monkeypatch.setattr(WK, "can_eat", lambda c: False)
    WK._run_forage(a, 0.1, col)
    assert a.carrying is None and a.load is None and len(col.pieces) == n
    ate = (0.5 - b.hunger) * C.MEAL_FOOD + (0.1 - a.hunger) * C.MEAL_FOOD
    assert b.hunger < 0.5 and ate > 0
    assert col.food_used - used == pytest.approx(ate) and col.food_in - inn == pytest.approx(ate)
    assert ate + col.food_over - over == pytest.approx(C.FOOD_LOAD)


def test_the_wait_and_the_rooms_are_saved(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    col.full_s = 90.0
    col.nest.rooms[i - 1]["wanted"] = True
    c2 = S.colony_from_dict(S.colony_to_dict(col), w)
    assert c2.full_s == 90.0 and c2.nest.rooms[i - 1]["wanted"]
    d = S.colony_to_dict(col)
    del d["full_s"]
    assert S.colony_from_dict(d, w).full_s == 0.0


def test_a_room_with_a_gap_in_its_floor_still_has_a_stand(monkeypatch):
    """World 3 on CI: no floor 3 to 6 cells in from the anchor, so nurses with pupae for that
    room got lost and starved."""
    w, col, i = pantry_colony(monkeypatch)
    r = col.nest.rooms[i - 1]
    r["shape"] = "hall"
    whole = col.pile_stand(i)
    ax = col.pile_anchor(i)[0]
    lo, hi = C.PILE_STAND
    assert whole and all(lo <= abs(x - ax) <= hi for x, _, _ in whole)
    r["floor"] = [c for c in r["floor"] if not 1 <= abs(c[0] - ax) <= hi + 2]
    gap = col.pile_stand(i)
    assert gap and {(x, y) for x, y, _ in gap} <= set(r["floor"])
    f = col.pile_field(i).dist
    assert any(f[y * C.GRID_W + x] >= 0 for x, y in col.nest.floor)


def pot_colony(monkeypatch):
    w, col = colony(monkeypatch, workers=C.POT_FROM)
    finish_pantry(w, col)
    col.full_s, col.loose = 0.0, C.POT_MAX
    col._food = None
    return w, col


def test_a_tall_room_is_dug_for_the_honeypots(monkeypatch):
    w, col = pot_colony(monkeypatch)
    assert col.pantry_due()
    col.room_check(0.0)
    r = col.nest.rooms[-1]
    assert len(col.nest.rooms) == 2 and r["shape"] == "pantry" and r["target"] >= C.POT_ROOM
    r["done"] = True
    col.nest.work = []
    assert not col.pantry_due()                 # one room for this, no more


def test_no_tall_room_without_drops_or_ants(monkeypatch):
    w, col = pot_colony(monkeypatch)
    col.loose = C.POT_MAX - 0.01
    assert not col.pantry_due()
    col.loose = C.POT_MAX
    born(col, C.POT_FROM - 1)
    assert not col.pantry_due()


def test_a_failed_search_waits(monkeypatch):
    w, col = pot_colony(monkeypatch)
    monkeypatch.setattr(RM, "plan_room", lambda *a, **k: None)
    col.room_check(0.0)
    assert col.pot_wait == C.PANTRY_FULL_S and not col.pantry_due()
    col.room_acc = C.ROOM_CHECK_S
    col.pot_wait = C.ROOM_CHECK_S
    col.room_check(0.0)
    assert col.room_fails == 2
