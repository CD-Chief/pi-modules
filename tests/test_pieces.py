import random
from types import SimpleNamespace

import pytest

from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import state as S
from modules.antfarm import store as ST
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.ants import Ant

from test_opening import fast, opened_colony
from test_pantry import finish_pantry


def nest_store(monkeypatch, seed):
    """A colony with one finished food room, and the plain holder store.py reads."""
    fast(monkeypatch)
    w, col = opened_colony(seed)
    col.nest.rooms[:] = []
    i = finish_pantry(w, col, seed)
    return w, SimpleNamespace(world=w, nest=col.nest, pieces=[], pieces_n=0, piles={}), i


def fill(st, i, n=60, seed=5):
    r = random.Random(seed)
    for _ in range(n):
        p = {"kind": r.choice(ST.KINDS), "look": r.randrange(ST.LOOKS), "left": C.FOOD_LOAD}
        at = ST.fits(st, p, [i])
        if at is not None:
            p["room"], p["x"] = at
            st.pieces.append(p)
            st.pieces_n += 1


def test_a_look_gives_the_same_shape():
    for kind in ST.KINDS:
        for look in range(200):
            rows = ST.shape(kind, look)
            ST.shape.cache_clear()
            assert rows == ST.shape(kind, look)
            assert len({len(r) for r in rows}) == 1
            assert "." not in rows[-1]                  # it lies on a whole last row
            assert len(rows[0]) >= 2 and len(rows) >= 2
    assert len({ST.shape("grub", k) for k in range(50)}) > 25


def test_a_bitten_piece_gets_shorter():
    p = {"kind": "caterpillar", "look": 8, "left": C.FOOD_LOAD}
    whole = ST.size(p)
    widths = []
    for k in range(10, -1, -1):
        p["left"] = C.FOOD_LOAD * k / 10
        widths.append(ST.size(p)[0])
        assert ST.size(p)[1] == whole[1]
        assert {len(r) for r in ST.rows(p["kind"], p["look"], widths[-1])} == {widths[-1]}
    assert widths[0] == whole[0] and widths[-1] == 1
    assert widths == sorted(widths, reverse=True)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_pieces_lie_in_the_room(monkeypatch, seed):
    w, st, i = nest_store(monkeypatch, seed)
    fill(st, i)
    layout = ST.settle(st, i)
    assert len(layout) == len(st.pieces) >= 6
    own = set(ST.room_cells(st, i))
    pile = ST.Pile(sorted(own))
    taken = {}
    for p, left, top in layout:
        pw, ph = ST.size(p)
        for x in range(left, left + pw):
            assert top >= pile.limit[x]
            for y in range(top, top + ph):
                assert (x // 2, y // 2) in own          # never in soil
                taken[x, y] = taken.get((x, y), 0) + 1
        bottom = top + ph
        below = [pile.surf[x] for x in range(left, left + pw)]
        assert min(below) in (bottom, bottom - 1)       # it rests on something
        pile.put(left, top, pw)
    assert max(taken.values()) <= 2
    for p, left, top in layout:                         # over another by 1 px at most
        pw, ph = ST.size(p)
        for x in range(left, left + pw):
            assert sum(taken[x, y] > 1 for y in range(top, top + ph)) <= 2


def test_settles_again_when_the_floor_changes(monkeypatch):
    w, st, i = nest_store(monkeypatch, 2)
    fill(st, i)
    first = ST.settle(st, i)
    assert ST.settle(st, i) is first
    p, left, top = first[0]
    x, y = left // 2, (top + ST.size(p)[1] - 1) // 2
    w.set_cell(x, y, W.DIRT)
    again = ST.settle(st, i)
    assert again is not first
    own = set(ST.room_cells(st, i))
    assert (x, y) not in own
    for q, a, b in again:
        pw, ph = ST.size(q)
        assert all((cx // 2, cy // 2) in own for cx in range(a, a + pw) for cy in range(b, b + ph))
    assert len(st.pieces) >= len(again)                 # none lost
    w.set_cell(x, y, W.TUNNEL)
    assert [(a, b) for _, a, b in ST.settle(st, i)] == [(a, b) for _, a, b in first]


def test_a_dig_elsewhere_keeps_the_pile(monkeypatch):
    w, st, i = nest_store(monkeypatch, 3)
    fill(st, i)
    first = ST.settle(st, i)
    w.version += 1
    assert ST.settle(st, i) is first


@pytest.mark.parametrize("kind", ["seed", "insect", "caterpillar", "grub", "worm", "honeydew"])
def test_the_piece_taken_is_the_piece_carried(monkeypatch, kind):
    fast(monkeypatch)
    w, col = opened_colony(1)
    a = next(a for a in col.workers if a.role != "test")
    a.role, a.task, a.timer, a.carrying = "forage", "trail", 50.0, None
    x = col.nest.x1 + 20
    a.x, a.y = x, w.surface[x] - 1
    item = {"kind": kind, "x": x, "y": a.y, "left": 2, "t": 3.5, "dir": 1}
    monkeypatch.setattr(FD, "touching", lambda c, x, y: item)
    col.foods.append(item)
    FD.reindex(col)
    want = None if kind == "honeydew" else ST.found(w.seed, item)
    WK._run_forage(a, 0.1, col)
    for _ in range(50):
        if a.carrying is not None:
            break
        WK._run_trail(a, 0.1, col) if a.task == "trail" else WK._run_forage(a, 0.1, col)
    assert a.carrying == {"seed": "seed", "honeydew": "crop"}.get(kind, "prey")
    assert a.load == want
    b = S.ant_from_dict(S.ant_to_dict(a))
    assert b.load == a.load and (b.load is None or b.load is not a.load)


def test_an_old_save_gets_a_plain_piece():
    a = Ant("worker", 5, 5, 0, 1.0, random.Random(1))
    a.carrying, a.prey_left = "prey", 0.012
    d = S.ant_to_dict(a)
    del d["load"]
    assert S.ant_from_dict(d).load == {"kind": "insect", "look": 0, "left": 0.012}
    d["carrying"] = 2
    assert S.ant_from_dict(d).load is None
