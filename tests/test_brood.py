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
    assert B.SIZES["pupa"] == size(S.COCOON_FINE_TEXT)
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
