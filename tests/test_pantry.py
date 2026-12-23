import random


from modules.antfarm import config as C
from modules.antfarm import rooms as RM
from modules.antfarm import workers as WK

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
    col.room_check(0.0)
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
