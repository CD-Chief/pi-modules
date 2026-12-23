import random

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import roles as R
from modules.antfarm import rooms as RM
from modules.antfarm import workers as WK

from test_opening import fast, opened_colony


def add_room(w, col, seed):
    n = col.nest
    for k in range(10):
        site = RM.plan_room(w, n, random.Random(seed * 13 + k))
        if site is not None:
            break
    assert site is not None
    for c in RM.work_cells(w, site):
        w.dig(*c)
    if "seed" in site:                  # grow the chamber to its target, then finish it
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


def pupa(age=0.0, pile=0):
    return {"stage": "pupa", "age": age, "fed": 0.0, "pile": pile, "small": False}


def nursing(monkeypatch, seed, rooms=1):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    idx = [add_room(w, col, seed + i) for i in range(rooms)]
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "nurse")
    for a in col.workers:
        a.role, a.task, a.life_d = "nurse", "", 1e9
    col.queen.next_lay = 1e9          # no new eggs
    return w, col, idx


def run(col, secs):
    t = 0.0
    while t < secs:
        col.food = C.FOOD_MAX
        for a in col.workers:
            a.hunger = 0.0
        col.update(0.5)
        t += 0.5


@pytest.mark.parametrize("seed", [1, 2])
def test_pupae_move_eggs_and_larvae_stay(monkeypatch, seed):
    w, col, (i,) = nursing(monkeypatch, seed)
    col.brood = [pupa() for _ in range(4)] + [B.new_egg(False), B.new_egg(False),
                                              {"stage": "larva", "age": 0.0, "fed": 0.0,
                                               "pile": 0, "small": False}]
    run(col, 200)
    piles = {(b["stage"], b["pile"]) for b in col.brood}
    assert ("pupa", i) in piles
    assert ("egg", i) not in piles and ("larva", i) not in piles
    assert col.pupae_moved >= 1


def test_full_pile_sends_to_next_room(monkeypatch):
    w, col, (i, j) = nursing(monkeypatch, 3, rooms=2)
    n = col.nest
    near = min((i, j), key=lambda k: n.rooms[k - 1]["path"])
    far = j if near == i else i
    col.brood = [pupa(pile=near) for _ in range(C.PILE_CAP)] + [pupa() for _ in range(3)]
    run(col, 250)
    assert sum(1 for b in col.brood if b["pile"] == near) == C.PILE_CAP
    assert any(b["pile"] == far for b in col.brood)


def test_no_room_no_move(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(4)
    monkeypatch.setattr(R, "pick_role", lambda a, stim, rng: "nurse")
    for a in col.workers:
        a.role, a.task, a.life_d = "nurse", "", 1e9
    col.queen.next_lay = 1e9
    col.brood = [pupa() for _ in range(3)]
    run(col, 200)
    assert all(b["pile"] == 0 for b in col.brood) and col.pupae_moved == 0


def test_workers_come_out_in_the_room(monkeypatch):
    w, col, (i,) = nursing(monkeypatch, 5)
    col.brood = [pupa(age=C.PUPA_D * C.LIFE_DAY_S - 0.1, pile=i)]
    born = len(col.workers)
    col.brood_acc = C.BROOD_STEP_S
    col.update(0.5)
    assert len(col.workers) == born + 1
    a = col.workers[-1]
    assert any(abs(a.x - x) <= 3 and abs(a.y - y) <= 3 for x, y, _ in col.pile_stand(i))


def test_dead_carrier_returns_pupa(monkeypatch):
    w, col, (i,) = nursing(monkeypatch, 6)
    a = col.workers[0]
    b = pupa()
    col.brood = [b]
    WK._take_pupa(a, col)
    assert a.held is b and not col.brood and a.carrying == "pupa"
    age = b["age"]
    WK.update(a, 5.0, col)
    assert b["age"] > age
    col.kill(a, "hunger")
    assert col.brood == [b] and b["pile"] == 0


def test_two_piles_do_not_overlap(monkeypatch):
    w, col, (i,) = nursing(monkeypatch, 7)
    items = [pupa() for _ in range(5)] + [pupa(pile=i) for _ in range(5)]
    pos = B.pile_layout(items, col.nest)
    assert len(pos) == len(items)
    boxes = []
    for b, left, top in pos:
        wd, h = B.sprite_size(b)
        boxes.append((b["pile"], left, top, left + wd, top + h))
    for p, *a in boxes:
        for q, *b in boxes:
            if p != q:
                assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


def test_room_pile_stays_inside(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    i = add_room(w, col, 1)
    r = col.nest.rooms[i - 1]
    cells = r["cells"][r["tunnel"]:]
    top = min(c[1] for c in cells)
    xs = [c[0] for c in r["floor"]]
    brood = [pupa(pile=i) for _ in range(C.PILE_CAP)]
    for b, left, t in B.pile_layout(brood, col.nest):
        w_, h = B.SIZES["pupa"]
        assert t >= 2 * top               # inside the chamber's top row at worst
        assert 2 * min(xs) <= left and left + w_ - 1 <= 2 * max(xs) + 1
        # the heap may roll down the ragged floor (block 8): never below the room's lowest floor
        assert t + h - 1 <= 2 * max(y for _, y in r["floor"]) + 1


# Phase 9 block 3 step 2: a small chamber for the pupae of a young nest

def young(monkeypatch, seed=1):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    col.nest.rooms[:] = []
    col.nest.work = []
    col.brood = []
    col.room_acc = C.ROOM_CHECK_S
    monkeypatch.setattr(RM, "room_need", lambda c: 0.0)
    return w, col


def test_pupa_plans_a_small_room(monkeypatch):
    w, col = young(monkeypatch)
    col.brood = [pupa()]
    col.room_check(0.0)
    assert len(col.nest.rooms) == 1
    r = col.nest.rooms[0]
    assert r["target"] == C.PUPA_ROOM_CELLS and r["half"] == list(C.SMALL_HALF)


def test_no_pupa_low_need_plans_none(monkeypatch):
    w, col = young(monkeypatch)
    col.brood = [B.new_egg(False)]
    col.room_check(0.0)
    assert col.nest.rooms == []


def test_finished_room_means_no_pupa_room(monkeypatch):
    w, col = young(monkeypatch)
    add_room(w, col, 3)
    col.brood = [pupa()]
    col.room_acc = C.ROOM_CHECK_S
    col.room_check(0.0)
    assert len(col.nest.rooms) == 1
    assert col.pupa_target() == 1
