import random

import pytest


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


# Step 3: the heap in the pantry (look P1)

from modules.antfarm import food as FD


def test_store_count_cap():
    assert FD.store_count(C.FOOD_MAX, C.PANTRY_PELLETS) == C.PANTRY_PELLETS
    assert FD.store_count(0.0, C.PANTRY_PELLETS) == 0
    assert FD.store_count(1e-6, C.PANTRY_PELLETS) == 1
    assert FD.store_count(C.FOOD_MAX) == C.STORE_PELLETS      # default cap unchanged


def test_pantry_pattern_and_rows():
    assert len(C.PANTRY_PATTERN) == C.PANTRY_PELLETS == sum(C.PANTRY_ROWS)
    assert set(C.PANTRY_PATTERN) == set("SHP")
    assert all(a != b for a, b in zip(C.PANTRY_PATTERN, C.PANTRY_PATTERN[1:]))


def test_pantry_heap_layout(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    nest = col.nest
    heap = FD.store_layout(nest, C.PANTRY_PELLETS, i)
    assert FD.store_layout(nest, 0, i) == []
    assert 0 < len(heap) <= C.PANTRY_PELLETS
    assert len(FD.store_layout(nest, 1, i)) == 1
    r = nest.rooms[i - 1]
    xs = [c[0] for c in r["cells"][r["tunnel"]:]]
    ys = [c[1] for c in r["cells"][r["tunnel"]:]]
    for kind, left, top in heap:
        assert 2 * min(xs) <= left and left + FD.STORE_W[kind] <= 2 * max(xs) + 2
        assert top >= 2 * min(ys)
        assert top + FD.STORE_HT[kind] <= 2 * (max(ys)) + 2
    rows = {}
    for kind, left, top in heap:
        rows.setdefault(top + FD.STORE_HT[kind], []).append((left, kind))
    order = sorted(rows, reverse=True)           # bottom row first
    widths = [len(rows[t]) for t in order]
    assert widths == sorted(widths, reverse=True)
    bottom = sorted(rows[order[0]])
    mid = (bottom[0][0] + bottom[-1][0] + FD.STORE_W[bottom[-1][1]]) / 2
    by_row = {}
    for x, y in r["floor"]:
        by_row.setdefault(y, []).append(x)
    runs = []
    for y, v in by_row.items():
        v = sorted(v)
        start = v[0]
        for a, b in zip(v, v[1:] + [None]):
            if b != a + 1:
                runs.append((a - start, y, start, a))
                start = b
    run = max(runs)
    assert abs(mid - (2 * run[2] + 2 * run[3] + 2) / 2) <= 3
    assert all(2 * run[2] <= left and left + FD.STORE_W[k] <= 2 * run[3] + 2
               for k, left, _ in heap)
    for n in (1, 5, 13):
        assert len(FD.store_layout(nest, n, i)) == min(n, len(heap))
    assert {k for k, _, _ in heap} <= set("SHP")
    assert {k for k, _, _ in FD.store_layout(nest, 28, i)} >= set("SHP") or len(heap) < 4


def test_founding_layout_unchanged_with_zero(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    assert FD.store_layout(col.nest, 12, 0) == FD.store_layout(col.nest, 12)


def test_store_view(monkeypatch):
    w, col = colony(monkeypatch)
    col.food = C.FOOD_MAX
    assert FD.store_view(col) == (C.STORE_PELLETS, 0)
    i = finish_pantry(w, col)
    assert FD.store_view(col) == (C.PANTRY_PELLETS, i)


def test_render_redraws_when_pantry_finishes(monkeypatch):
    import pygame
    from test_render import make
    w, col = colony(monkeypatch)
    col.food = C.FOOD_MAX
    col.version += 1
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    r = make(w, colony=col)
    r.draw(screen)
    key = r.store_key
    assert key[:2] == (C.STORE_PELLETS, 0)
    finish_pantry(w, col)
    assert r.draw(screen)
    assert r.store_key[:2] == (C.PANTRY_PELLETS, col.pantry())
    assert r.store_key != key
    pygame.quit()


def test_pantry_base_trait_caps_heap(monkeypatch):
    w, col, i = pantry_colony(monkeypatch)
    col.traits["pantry_base"] = 4
    col.food = C.FOOD_MAX
    assert FD.store_view(col)[0] == 10
    heap = FD.store_layout(col.nest, 10, i, 4)
    assert 0 < len(heap) <= 10
    bottom = max(t for _, _, t in heap)
    assert sum(1 for _, _, t in heap if t == bottom) <= 4
