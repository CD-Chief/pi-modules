import types

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C

DAY = C.LIFE_DAY_S


def queen(**kw):
    q = types.SimpleNamespace(phase="sealed", reserve=1.0, laid=0, eaten=0,
                              next_lay=0.0, sealed_t=0.0)
    for k, v in kw.items():
        setattr(q, k, v)
    return q


def colony(items, **kw):
    return types.SimpleNamespace(brood=items, brood_acc=0.0, queen=queen(**kw))


def run(col, seconds):
    out, changed = [], False
    left = seconds
    while left > 0:
        dt = min(left, 500.0)
        o, ch = B.step(col, dt)
        out += o
        changed = changed or ch
        left -= dt
    return out, changed


def test_egg_to_larva_at_egg_d():
    col = colony([B.new_egg()])
    run(col, C.EGG_D * DAY - 2)
    assert col.brood[0]["stage"] == "egg"
    _, ch = run(col, 2)
    assert col.brood[0]["stage"] == "larva" and ch


def test_larva_to_pupa_and_out():
    col = colony([{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0}])
    run(col, C.LARVA_D * DAY - 2)
    assert col.brood[0]["stage"] == "larva"
    run(col, 2)
    assert col.brood[0]["stage"] == "pupa"
    out, _ = run(col, C.PUPA_D * DAY - 2)
    assert not out
    out, ch = run(col, 2)
    assert len(out) == 1 and not col.brood and ch


def test_hungry_larva_waits():
    col = colony([{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0}], phase="digging")
    run(col, (C.LARVA_D + 5) * DAY)
    assert col.brood[0]["stage"] == "larva" and col.brood[0]["fed"] == 0.0


def test_reserve_falls_by_expected():
    col = colony([{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0} for _ in range(2)])
    run(col, 5 * DAY)
    assert col.queen.reserve == pytest.approx(1.0 - 2 * 5 * C.FEED_COST_D, abs=1e-6)
    assert col.brood[0]["fed"] == pytest.approx(5 / C.LARVA_FEED_D, abs=1e-6)


def test_reserve_never_below_zero_and_floor():
    col = colony([{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0} for _ in range(50)],
                 reserve=0.1)
    run(col, 20 * DAY)
    assert 0.0 <= col.queen.reserve
    assert col.queen.reserve <= C.FEED_MIN_RESERVE + 1e-9
    fed = col.brood[0]["fed"]
    run(col, 5 * DAY)
    assert col.brood[0]["fed"] == fed


def test_no_feeding_under_min():
    col = colony([{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0}],
                 reserve=C.FEED_MIN_RESERVE)
    run(col, 3 * DAY)
    assert col.brood[0]["fed"] == 0.0 and col.queen.reserve == C.FEED_MIN_RESERVE


def test_larva_size_change_reported():
    col = colony([{"stage": "larva", "age": 0.0, "fed": 0.0, "pile": 0}])
    _, ch = run(col, C.LARVA_SIZE_D[0] * DAY - 5)
    assert not ch
    _, ch = run(col, 10)
    assert ch and B.larva_size(col.brood[0]) == 1


def test_want_lay():
    q = queen(sealed_t=1.9 * DAY)
    assert not B.want_lay(q, [])
    q.sealed_t = 2.0 * DAY
    assert B.want_lay(q, [])
    q.next_lay = 2.8
    assert not B.want_lay(q, [])
    q.sealed_t = 2.8 * DAY
    assert B.want_lay(q, [])
    q.laid = C.FIRST_CLUTCH
    q.sealed_t = 20 * DAY
    assert not B.want_lay(q, [])
    q.sealed_t = C.SECOND_BATCH_D * DAY
    assert B.want_lay(q, [])
    q.laid = C.FIRST_CLUTCH + C.SECOND_BATCH
    assert not B.want_lay(q, [])
    q.laid = 0
    q.reserve = C.LAY_MIN_RESERVE
    assert not B.want_lay(q, [])


def test_want_eat():
    eggs = [B.new_egg() for _ in range(7)]
    q = queen(sealed_t=8.9 * DAY)
    assert not B.want_eat(q, eggs)
    q.sealed_t = 9.0 * DAY
    assert B.want_eat(q, eggs)
    assert not B.want_eat(q, eggs[:6])
    q.sealed_t = 15.0 * DAY
    assert not B.want_eat(q, eggs)
    q.sealed_t = 10 * DAY
    q.eaten = C.EAT_EGGS
    assert not B.want_eat(q, eggs)


def test_counts():
    items = [B.new_egg(), B.new_egg(), {"stage": "larva", "age": 0, "fed": 0, "pile": 0},
             {"stage": "pupa", "age": 0, "fed": 0, "pile": 0}]
    assert B.counts(items) == {"eggs": 2, "larvae": 1, "pupae": 1}


def test_first_nanitic_real_pace():
    assert C.LIFE_DAY_S == 864.0
    assert 40000 <= B.first_nanitic_s() <= 47000


def test_whole_clutch_affordable():
    # Reserve covers the first clutch, the eaten eggs and feeding every larva to 1.
    left = 1.0 - C.FIRST_CLUTCH * C.EGG_COST + C.EAT_EGGS * C.EGG_COST / 2
    left -= (C.FIRST_CLUTCH - C.EAT_EGGS) * C.LARVA_FEED_D * C.FEED_COST_D
    assert left > C.LAY_MIN_RESERVE


def _brood_mix():
    items = [{"stage": "pupa", "age": float(i), "fed": 0.0, "pile": 0} for i in range(3)]
    items += [{"stage": "larva", "age": d * DAY, "fed": 0.5, "pile": 0} for d in (1, 8, 14, 3)]
    items += [B.new_egg() for _ in range(5)]
    return items


def _nest(side):
    import random
    from modules.antfarm import world as W
    from modules.antfarm.nest import plan_nest
    w = W.World(1)
    for s in range(20):
        n = plan_nest(w, (200, w.surface[200] - 1), random.Random(s))
        if n.side == side:
            return n
    raise AssertionError


def test_sizes_match_sprites():
    from modules.antfarm import sprites as S
    def size(t):
        g = S.parse(t)
        return len(g[0]), len(g)
    assert B.SIZES["egg"] == size(S.EGG_FINE_TEXT)
    assert B.SIZES["pupa"] == size(S.COCOON_FINE_TEXT[0])
    for i, t in enumerate(S.LARVA_FINE_TEXT):
        assert B.SIZES[("larva", i)] == size(t)


@pytest.mark.parametrize("side", [1, -1])
def test_pile_layout(side):
    n = _nest(side)
    items = _brood_mix()
    pos = B.pile_layout(items, n)
    assert len(pos) == len(items)
    xs = [x for x, _ in n.chamber]
    ys = [y for _, y in n.chamber]
    box = (2 * min(xs), 2 * min(ys), 2 * max(xs) + 1, 2 * max(ys) + 1)
    ax, ay = max(n.floor, key=lambda c: c[0] * side)
    for b, left, top in pos:
        w, h = B.SIZES[B.size_key(b)]
        assert box[0] <= left and left + w - 1 <= box[2]
        assert box[1] <= top and top + h - 1 <= box[3]
    # First item (a pupa) sits on the floor's bottom pixel row, at the far edge.
    b, left, top = pos[0]
    w, h = B.SIZES["pupa"]
    assert top + h - 1 == 2 * ay + 1
    if side > 0:
        assert left + w - 1 == 2 * ax + 1
    else:
        assert left == 2 * ax
    # Drawing order: pupae, larvae oldest first, eggs last; eggs no lower than the pile top.
    stages = [b["stage"] for b, _, _ in pos]
    assert stages == ["pupa"] * 3 + ["larva"] * 4 + ["egg"] * 5
    ages = [b["age"] for b, _, _ in pos if b["stage"] == "larva"]
    assert ages == sorted(ages, reverse=True)
    assert B.pile_layout(items, n) == pos


def test_pile_layout_mirrors():
    a, b = _nest(1), _nest(-1)
    items = _brood_mix()
    pa, pb = B.pile_layout(items, a), B.pile_layout(items, b)
    fa = 2 * max(x for x, _ in a.floor) + 1
    fb = 2 * min(x for x, _ in b.floor)
    for (i1, l1, t1), (i2, l2, t2) in zip(pa, pb):
        w = B.SIZES[B.size_key(i1)][0]
        assert fa - (l1 + w - 1) == l2 - fb
        assert t1 - 2 * a.floor[0][1] == t2 - 2 * b.floor[0][1]
    assert B.pile_layout([], a) == []


# Open nest (phase 3 block 2, phase 9 block 2): nurses feed from their crops.

def open_colony(items, nurses=1, food=0.5, crop=1.0, **kw):
    """Open nest; each nurse stands at the pile (task feed) with crop food."""
    import types
    col = colony(items, phase="colony", **kw)
    col.food = food
    col.food_used = col.nurse_food = 0.0
    col.workers = [types.SimpleNamespace(role="nurse", task="feed", crop=crop)
                   for _ in range(nurses)] + \
        [types.SimpleNamespace(role="forage", task="", crop=0.0)]
    return col


def larvae(n, fed=0.0):
    return [{"stage": "larva", "age": float(i), "fed": fed, "pile": 0} for i in range(n)]


def test_sealed_feeds_from_reserve_not_food():
    col = colony(larvae(1))
    col.food = 0.5
    run(col, DAY)
    assert col.brood[0]["fed"] > 0 and col.queen.reserve < 1.0 and col.food == 0.5


def test_open_feeds_from_crop_not_reserve_or_store():
    col = open_colony(larvae(1), reserve=1.0)
    run(col, DAY)
    assert col.brood[0]["fed"] == pytest.approx(C.FEED_BOOST / C.LARVA_FEED_D, abs=0.01)
    assert col.queen.reserve == 1.0
    assert col.food == 0.5
    cost = C.FEED_COST_D * C.FEED_BOOST
    assert col.workers[0].crop == pytest.approx(1.0 - cost, abs=0.001)
    assert col.nurse_food == pytest.approx(cost, abs=0.001) and col.food_used == col.nurse_food


def test_nurse_cap_oldest_first():
    """The oldest are fed first; the others are fed once their hunger reaches danger."""
    col = open_colony(larvae(C.NURSE_LARVAE + 3), nurses=1)
    run(col, C.BROOD_STEP_S)
    fed = sorted(col.brood, key=lambda b: -b["age"])
    assert all(b["fed"] > 0 for b in fed[:C.NURSE_LARVAE])
    assert all(b["fed"] == 0 for b in fed[C.NURSE_LARVAE:])
    run(col, DAY)
    assert all(b["fed"] == 0 for b in fed[C.NURSE_LARVAE:])
    run(col, 3 * DAY)
    assert all(b["fed"] > 0 for b in col.brood)
    col = open_colony(larvae(C.NURSE_LARVAE + 3), nurses=2)
    run(col, DAY)
    assert all(b["fed"] > 0 for b in col.brood)


def test_no_feeding_without_crop_or_nurse():
    """A full store alone feeds nobody: the food has to be in a nurse's crop."""
    col = open_colony(larvae(2), crop=0.0, reserve=0.5)
    run(col, DAY)
    assert all(b["fed"] == 0 for b in col.brood) and col.food == 0.5
    assert col.queen.reserve == 0.5
    col = open_colony(larvae(2), nurses=0, reserve=0.5)
    run(col, DAY)
    assert all(b["fed"] == 0 for b in col.brood) and col.food == 0.5
    assert col.queen.reserve == 0.5


def test_queen_not_refilled_from_the_store():
    col = open_colony([], reserve=0.5)
    run(col, DAY)
    assert col.queen.reserve == 0.5 and col.food == 0.5


def test_food_bounds():
    col = open_colony(larvae(8), nurses=2, food=0.001, reserve=0.2)
    run(col, 5 * DAY)
    assert col.food == 0.001
    col = open_colony([], food=5.0)
    run(col, 10)
    assert col.food == C.FOOD_MAX


def test_want_lay_open():
    q = queen(phase="colony", sealed_t=50 * DAY, next_lay=49.0)
    assert B.want_lay_open(q, [], 1, 5)
    q.next_lay = 51.0
    assert not B.want_lay_open(q, [], 1, 5)
    q.next_lay = 0.0
    q.reserve = C.LAY_MIN_RESERVE
    assert not B.want_lay_open(q, [], 1, 5)


def test_lay_per_nurse_at_the_edge():
    q = queen(phase="colony", sealed_t=50 * DAY, next_lay=0.0)
    n = C.BROOD_PER_NURSE
    assert B.want_lay_open(q, [B.new_egg()] * (2 * n - 1), 2, 100)
    assert not B.want_lay_open(q, [B.new_egg()] * (2 * n), 2, 100)
    # No nurse yet counts as one.
    assert B.want_lay_open(q, [B.new_egg()] * (n - 1), 0, 100)
    assert not B.want_lay_open(q, [B.new_egg()] * n, 0, 100)


def test_lay_safety_limit_at_the_edge():
    q = queen(phase="colony", sealed_t=50 * DAY, next_lay=0.0)
    brood = [B.new_egg()] * 10
    assert B.want_lay_open(q, brood, 20, C.COLONY_MAX - 11)
    assert not B.want_lay_open(q, brood, 20, C.COLONY_MAX - 10)


def _old_layout(items, n):
    """The block 4 layout (fixed widths), for small piles."""
    side = n.side
    ax, ay = max(n.floor, key=lambda c: c[0] * side)
    bottom = 2 * ay + 2
    pupae = [b for b in items if b["stage"] == "pupa"]
    larvae = sorted((b for b in items if b["stage"] == "larva"), key=lambda b: -b["age"])
    eggs = [b for b in items if b["stage"] == "egg"]
    pile = B._pack(pupae + larvae, 0, C.PILE_W, bottom)
    egg_pos = B._pack(eggs, -B.EGG_IN, B.EGG_W,
                      B._top_at(pile, -B.EGG_IN - 6, -B.EGG_IN, bottom))
    out = []
    for b, left, top in pile + egg_pos:
        w = B.SIZES[B.size_key(b)][0]
        out.append((b, 2 * ax + 1 + left if side > 0 else 2 * ax - (left + w - 1), top))
    return out


@pytest.mark.parametrize("side", [1, -1])
def test_big_pile_stays_below_chamber_top(side):
    n = _nest(side)
    items = []
    for i in range(30):
        if i % 2:
            items.append({"stage": "egg", "age": 0.0, "fed": 0.0, "pile": 0})
        else:
            items.append({"stage": "larva", "age": i * C.LIFE_DAY_S, "fed": 0.0, "pile": 0})
    pos = B.pile_layout(items, n)
    assert len(pos) == 30
    for b, left, top in pos:
        assert top >= 2 * (n.ctop + 1), (b["stage"], top)


@pytest.mark.parametrize("side", [1, -1])
@pytest.mark.parametrize("k", range(1, 9))
def test_small_piles_keep_layout(side, k):
    n = _nest(side)
    items = _brood_mix()[:k]
    assert B.pile_layout(items, n) == _old_layout(items, n)


def test_want_lay_open_food_gate():
    q = queen(phase="colony", sealed_t=50 * DAY, next_lay=0.0)
    n = 10
    brood = [B.new_egg()] * n
    need = B.food_need_d(n, 0.3)
    assert B.want_lay_open(q, brood, 5, 40, 1.0, need, 0.3)
    assert not B.want_lay_open(q, brood, 5, 40, 1.0, need - 0.001, 0.3)
    assert not B.want_lay_open(q, brood, 5, 40, C.LAY_FOOD_MIN - 0.01, need, 0.3)
    # More brood on the way, same intake and use: no laying.
    assert not B.want_lay_open(q, [B.new_egg()] * 20, 10, 40, 1.0, need, 0.3)


# Phase 9 block 3 step 3: pupae heaped against the end wall of their chamber

def _room_nest(side, width=18):
    n = _nest(side)
    xs = range(100, 100 + width)
    floor = [(x, 120) for x in xs]
    cells = [(x, y) for x in xs for y in range(116, 121)]
    n.rooms = [{"floor": floor, "side": side, "cells": cells, "tunnel": 0, "done": True}]
    return n


def _pupae(k):
    return [{"stage": "pupa", "age": 0.0, "fed": 0.0, "pile": 1, "small": False}
            for _ in range(k)]


@pytest.mark.parametrize("side", [1, -1])
def test_pupa_heap_rows(side):
    n = _room_nest(side)
    pos = B.pile_layout(_pupae(12), n)
    ax, ay = B.pile_anchor(n, 1)
    rows = {}
    for b, left, top in pos:
        rows.setdefault(top, []).append(left)
    assert sorted(len(v) for v in rows.values()) == [3, 4, 5]
    bottom = max(rows)
    assert bottom + 4 - 1 == 2 * ay + 1 or bottom + 4 == 2 * ay + 2
    w = B.SIZES["pupa"][0]
    lefts = rows[bottom]
    if side > 0:
        assert max(lefts) + w - 1 == 2 * ax + 1
    else:
        assert min(lefts) == 2 * ax


def test_two_pupae_one_row():
    n = _room_nest(1)
    pos = B.pile_layout(_pupae(2), n)
    assert len({top for _, _, top in pos}) == 1


def test_mixed_pile_keeps_the_old_layout():
    n = _room_nest(1)
    items = _pupae(3) + [{"stage": "larva", "age": 5.0, "fed": 0.5, "pile": 1,
                          "small": False, "hunger": 0.0}]
    pos = B.pile_layout(items, n)
    ax, ay = B.pile_anchor(n, 1)
    # the old packing starts at the wall too, but in one tight row of widths 9 plus step
    assert len(pos) == 4
    assert B._heap(_pupae(3), 2 * ay + 2, 36) != [(b, l, t) for b, l, t in pos[:3]]


def test_heap_mirrors():
    a, b = _room_nest(1), _room_nest(-1)
    pa, pb = B.pile_layout(_pupae(12), a), B.pile_layout(_pupae(12), b)
    fa = 2 * max(x for x, _ in a.rooms[0]["floor"]) + 1
    fb = 2 * min(x for x, _ in b.rooms[0]["floor"])
    w = B.SIZES["pupa"][0]
    for (i1, l1, t1), (i2, l2, t2) in zip(pa, pb):
        assert t1 == t2 and fa - (l1 + w - 1) == l2 - fb
