"""The shortcuts in the ants' code give the same answers as the long way."""
import itertools
import random
from types import SimpleNamespace as NS

from modules.antfarm import ants as A
from modules.antfarm import config as C
from modules.antfarm import food as FD
from modules.antfarm import roles as R
from modules.antfarm import workers as WK
from modules.antfarm import world as W

from test_brood_rooms import add_room
from test_opening import fast, opened_colony


def item(x, y):
    return {"kind": "seed", "x": x, "y": y, "left": 5, "t": 0.0}


def test_food_follows_the_ground():
    w = W.World(3)
    x, s = 150, w.surface[150]
    col = NS(world=w, foods=[item(x, s - 1)])
    assert not FD.lift(col) and not FD.lift(col)
    w.set_cell(x, s, W.AIR)                     # the ground under it goes
    assert FD.lift(col) and col.foods[0]["y"] == s
    w.set_cell(x, s, W.SPOIL)                   # and comes back over it
    assert FD.lift(col) and col.foods[0]["y"] == s - 1
    assert not FD.lift(col)


def test_new_food_is_looked_at():
    w = W.World(3)
    s = w.surface[150]
    col = NS(world=w, foods=[item(150, s - 1)])
    FD.lift(col)
    col.foods.append(item(160, w.surface[160] - 6))
    assert FD.lift(col) and col.foods[1]["y"] == w.surface[160] - 1
    col.foods = [item(170, w.surface[170] - 6), item(180, w.surface[180] - 1)]
    assert FD.lift(col) and col.foods[0]["y"] == w.surface[170] - 1
    # one goes and one comes between two looks: the list is as long as before
    del col.foods[0]
    col.foods.append(item(190, w.surface[190] - 6))
    FD.reindex(col)
    assert FD.lift(col) and col.foods[1]["y"] == w.surface[190] - 1


def test_enough_counts_born_workers():
    rng = random.Random(1)
    for _ in range(300):
        ants = [NS(role=rng.choice(("test", "idle", "dig"))) for _ in range(rng.randrange(12))]
        born = sum(1 for a in ants if a.role != "test")
        for n in range(13):
            assert R.enough(ants, n) == (born >= n)


def test_open_and_solid_follow_the_cells():
    w = W.World(4)
    rng = random.Random(4)
    for _ in range(300):
        x, y = rng.randrange(C.GRID_W), rng.randrange(C.GRID_H)
        w.set_cell(x, y, rng.choice((W.AIR, W.TUNNEL, W.DIRT, W.SPOIL)))
        is_open = int(w.cells[y, x]) in (W.AIR, W.TUNNEL)
        assert w.is_open(x, y) is is_open and w.is_solid(x, y) is not is_open
    for x, y in ((-1, 0), (0, -1), (C.GRID_W, 0), (0, C.GRID_H)):
        assert not w.is_open(x, y) and not w.is_solid(x, y)


def test_tables_match_the_functions():
    for a, b in itertools.product(range(8), repeat=2):
        assert A.TURNS[a][b] == A.turn(a, b)
    for n in range(1, C.DIR_HISTORY + 1):
        for hist in itertools.product(range(8), repeat=n):
            want = A.quantise(sum(A.DX[i] for i in hist), sum(A.DY[i] for i in hist))
            assert A.facing(list(hist)) == want


def test_surface_normal_at_the_edges():
    w = W.World(4)
    right, last = C.GRID_W - 1, C.GRID_H - 1
    for x, y in ((0, 5), (right, 5), (5, -1), (0, -1), (right, last - 1)):
        for cx in range(x - 1, x + 2):
            for cy in range(y - 1, y + 2):
                if 0 <= cx <= right and 0 <= cy <= last:
                    w.set_cell(cx, cy, W.AIR)
        assert A.surface_normal(w, x, y) == (0, 0)
        w.set_cell(x, y + 1, W.DIRT)
        assert A.surface_normal(w, x, y) == (0, -1)
    w.set_cell(right, last, W.AIR)
    w.set_cell(0, 5, W.DIRT)
    for x, y in ((right, last), (-1, 4), (5, -9)):     # nothing below inside the grid
        assert A.surface_normal(w, x, y) == (0, 0)


def test_a_rest_ends_on_the_same_tick(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    a = col.workers[0]
    ends = []
    for crop in (0.0, 1e-9):                    # with food and hungry: the long way
        a.role, a.task, a.timer, a.crop = "idle", "rest", 1.23, crop
        a.hunger, a.role_t, a.emerge, a.sip, a.share_t = C.EAT_AT, 1e9, 0.0, 0.0, 0.0
        monkeypatch.setattr(WK, "eat_crop", lambda a, col: 0.0)
        n = 0
        while a.task == "rest":
            WK.update(a, 0.1, col)
            n += 1
        ends.append(n)
    assert ends[0] == ends[1]


def test_rest_cells_follow_the_cells(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    i = add_room(w, col, 1)
    rng = random.Random(2)

    def fresh(k):
        col._rest_cells = None
        return list(WK.rest_cells(col, k))
    for _ in range(60):
        for k in (0, i):
            kept = list(WK.rest_cells(col, k))
            assert kept == fresh(k)
        x, y = rng.choice(col.nest.rooms[i - 1]["cells"] + col.nest.chamber)
        w.set_cell(x, y, rng.choice((W.TUNNEL, W.DIRT)))


def test_a_save_after_a_change_holds_it():
    w = W.World(6)
    x, y = 200, w.surface[200]
    first = w.to_state()
    assert w.to_state() == first
    w.set_cell(x, y, W.SPOIL, 2)
    w.swap(x, y + 1, W.CLAY, 1)
    w2 = W.World.from_state(w.to_state())
    assert (w2.cells == w.cells).all() and (w2.shade == w.shade).all()
