import math
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import trails as T
from modules.antfarm.trails import Trails


class FakeWorld:
    def __init__(self, surface=60):
        self.surface = [surface] * C.GRID_W
        self.walk = bytearray([1]) * (C.GRID_W * C.GRID_H)


def steps(tr, n):
    for _ in range(n):
        tr.step(C.PHER_STEP_S)


def test_lay_caps():
    tr = Trails(FakeWorld())
    assert tr.empty
    tr.lay(10, 10, 0)
    assert tr.empty
    for _ in range(10):
        tr.lay(10, 10, 1.0)
    assert tr.at(10, 10) == pytest.approx(C.PHER_MAX)
    assert not tr.empty
    assert tr.at(-1, 5) == 0.0 and tr.at(C.GRID_W, 5) == 0.0


def test_decay_half_life(monkeypatch):
    monkeypatch.setattr(C, "PHER_SPREAD", 0.0)
    tr = Trails(FakeWorld())
    tr.lay(50, 20, 2.0)
    steps(tr, int(C.PHER_HALF_S / C.PHER_STEP_S))
    assert tr.at(50, 20) == pytest.approx(1.0, rel=0.05)


def test_spread_four_neighbours_no_wrap():
    w = FakeWorld()
    w.walk[20 * C.GRID_W + 52] = 0          # a solid cell two to the right
    tr = Trails(w)
    tr.lay(51, 20, 4.0)
    tr.lay(0, 10, 4.0)
    steps(tr, 1)
    for x, y in ((50, 20), (51, 19), (51, 21)):
        assert tr.at(x, y) > 0
    assert tr.at(52, 20) == 0               # solid
    for x, y in ((50, 19), (52, 21), (50, 21), (52, 19)):
        assert tr.at(x, y) == 0             # diagonals
    assert tr.at(C.GRID_W - 1, 10) == 0     # no wrap
    assert tr.at(1, 10) > 0


def test_floor_zeroes():
    tr = Trails(FakeWorld())
    tr.lay(30, 30, C.PHER_FLOOR * 1.05)
    steps(tr, 1)
    assert tr.at(30, 30) == 0 and tr.empty


def test_empty_skips():
    tr = Trails(FakeWorld())
    steps(tr, 50)
    assert tr.ms == 0.0 and tr.steps == 0


def test_fade_rule():
    tr = Trails(FakeWorld())
    tr.lay(100, 30, C.PHER_MAX)
    steps(tr, math.ceil(Trails.fade_s() / C.PHER_STEP_S))
    assert tr.stats()["trail_cells"] == 0
    steps(tr, 200)
    assert tr.empty


def test_rows_below_band_untouched():
    w = FakeWorld(surface=40)
    tr = Trails(w)
    tr.grid[100, 100] = 1.0                 # never laid there in the game; must not change
    tr.lay(100, 30, 1.0)
    steps(tr, 5)
    assert tr.grid[100, 100] == 1.0


def test_line():
    assert T.line(0, 0, 3, 0) == [(0, 0), (1, 0), (2, 0), (3, 0)]
    assert T.line(2, 2, 2, 2) == [(2, 2)]
    c = T.line(0, 0, 1, 1)
    assert c[0] == (0, 0) and c[-1] == (1, 1)


def test_follow_p():
    r = random.Random(0)
    for _ in range(50):
        c, h, lib = r.uniform(0.05, 4), r.uniform(0, 1), r.uniform(0, 0.9)
        p = T.follow_p(c, h, lib)
        assert T.follow_p(c * 1.5, h, lib) > p
        assert T.follow_p(c, min(1, h + 0.1), lib) >= p
        assert T.follow_p(c, h, lib + 0.05) < p
    assert T.follow_p(2.0, 0.5, 1.0) == 0


# Laying and following on the opened colony fixture.

from modules.antfarm import food as FD  # noqa: E402
from modules.antfarm.nest import fall  # noqa: E402

from test_forage import foragers  # noqa: E402


def one_forager(monkeypatch, dx=40, kind="insect"):
    w, col = foragers(monkeypatch, every=1e12)
    col.foods = []
    col.food_next = 1e12
    col.trails = Trails(w)
    col.trail_follows = col.trail_ignores = 0
    cx = FD.entrance(col.nest)
    x, y = fall(w, cx + dx, 0)
    it = {"kind": kind, "x": x, "y": y, "left": FD.loads(kind), "t": 0.0}
    col.foods.append(it)
    a = col.workers[0]
    col.workers = [a]
    a.x, a.y, a.task, a.timer, a.heading = x, y, "search", 300.0, 0
    a.hunger = 0.0
    return w, col, a, it, cx


def trip(col, a, limit=2000.0):
    t = 0.0
    took = False
    while t < limit:
        col.update(0.5)
        t += 0.5
        if a.carrying in ("seed", "prey", "crop"):
            took = True
        elif took:
            return t
    raise AssertionError("never home")


def test_trip_lays_trail_strongest_at_food(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch)
    trip(col, a)
    g = col.trails.grid
    near_food = max(g[y, x] for x in range(it["x"] - 4, it["x"] + 5)
                    for y in range(0, w.surface[x]))
    near_door = max(g[y, x] for x in range(cx - 4, cx + 5) for y in range(0, w.surface[x]))
    assert near_food > near_door
    for x in range(C.GRID_W):
        assert not g[w.surface[x]:, x].any()


def test_refuse_lays_nothing(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch)
    col.foods = []
    a.carrying, a.task, a.role = "case", "home", "forage"
    for _ in range(200):
        col.update(0.5)
    assert col.trails.empty


def seeded_positions(monkeypatch, patch):
    with monkeypatch.context() as m:
        if patch:
            m.setattr(C, "PHER_LAY", 0.0)
        else:
            m.setattr("modules.antfarm.trails.Trails.lay", lambda self, x, y, amt: None)
        w, col = foragers(m)
        for _ in range(1200):
            col.update(0.5)
        return col.finds, col.food_spawned, [(a.x, a.y) for a in col.workers]


def test_no_laying_same_seeded_run(monkeypatch):
    assert seeded_positions(monkeypatch, True) == seeded_positions(monkeypatch, False)


from modules.antfarm import ants as A  # noqa: E402
from modules.antfarm.ants import Ant, turn  # noqa: E402


def lay_line(w, col, x0, x1):
    """A trail on the resting cells from x0 to x1, stronger toward x1."""
    n = abs(x1 - x0)
    s = 1 if x1 > x0 else -1
    for i in range(n + 1):
        x = x0 + s * i
        x, y = fall(w, x, 0)
        for yy in (y, y - 1):
            col.trails.lay(x, yy, 0.3 + 3.0 * i / n)


def test_follower_reaches_food(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch, dx=40)
    start = cx + 12
    lay_line(w, col, start, it["x"])
    a.x, a.y = fall(w, start, 0)
    a.task, a.heading, a.timer, a.liberty = "trail", 0, 300.0, 0.0
    monkeypatch.setattr(C, "PHER_HALF_S", 1e9)
    moves = []
    real = Ant._take

    def take(self, world, d):
        if self.task == "trail":
            moves.append(turn(self.heading, d))
        return real(self, world, d)
    monkeypatch.setattr(Ant, "_take", take)
    cells = abs(it["x"] - start)
    bound = cells / a.speed * 3 + 2 * C.TASK_PAUSE_S[1] * 4
    t = 0.0
    while a.carrying is None and t < bound:
        px, py = a.x, a.y
        col.update(0.5)
        t += 0.5
        if a.task == "trail":
            assert max(abs(a.x - px), abs(a.y - py)) <= a.speed * 0.5 + 1
        assert a.task in ("trail", "home"), a.task
    assert a.carrying == "prey"
    assert moves and max(moves) <= 2


def test_lost_when_cleared(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch, dx=40)
    col.foods = []
    a.x, a.y = fall(w, cx + 20, 0)
    a.task, a.pause, a.bout = "trail", 0.0, 100.0
    col.update(0.5)
    assert a.task == "search" and a.trail_wait > 0


def test_follows_and_ignores(monkeypatch):
    w, col = foragers(monkeypatch, every=1e12)
    col.foods, col.food_next = [], 1e12
    col.trails = Trails(w)
    col.trail_follows = col.trail_ignores = 0
    monkeypatch.setattr(C, "PHER_HALF_S", 1e9)
    monkeypatch.setattr(C, "PHER_SPREAD", 0.0)
    cx = FD.entrance(col.nest)
    for i, a in enumerate(col.workers):
        a.liberty = (i * 0.618034) % 1.0 * C.PHER_LIBERTY_MAX
    # Trail everywhere above ground in range: every search meets it.
    for x in range(cx - C.FORAGE_RANGE, cx + C.FORAGE_RANGE):
        for y in range(w.surface[x] - 3, w.surface[x]):
            col.trails.lay(x, y, 0.4)
    for _ in range(1200):
        col.update(0.5)
    assert col.trail_follows > 0 and col.trail_ignores > 0


def test_refusal_waits(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch, dx=40)
    col.foods = []
    a.x, a.y = fall(w, cx + 20, 0)
    for x in range(a.x - 3, a.x + 4):
        for y in range(a.y - 3, a.y + 1):
            col.trails.lay(x, y, 3.0)
    monkeypatch.setattr(C, "PHER_HALF_S", 1e9)
    monkeypatch.setattr(A.Ant, "update", lambda self, dt, world, rng: False)
    monkeypatch.setattr(T, "follow_p", lambda c, h, lib: 0.0)
    a.task, a.timer, a.trail_wait = "search", 1e6, 0.0
    col.update(0.5)
    assert col.trail_ignores == 1 and a.trail_wait == C.PHER_RECHECK_S
    n = int(C.PHER_RECHECK_S / 0.5) - 2
    for _ in range(n):
        col.update(0.5)
    assert col.trail_ignores == 1
    for _ in range(4):
        col.update(0.5)
    assert col.trail_ignores == 2 and a.task == "search"


def test_trail_fades_when_food_gone(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch)
    trip(col, a)
    assert col.stats()["trail_cells"] > 0
    col.foods = []
    monkeypatch.setattr(C, "FOOD_EVERY_S", 1e12)
    col.food_next = 1e12
    for _ in range(int((Trails.fade_s() + 10) / 0.5)):
        col.update(0.5)
    s = col.stats()
    assert s["trail_cells"] == 0
    assert not any(b.task == "trail" for b in col.workers)
    for k in ("trail_max", "trail_cells", "followers", "trail_follows", "trail_ignores",
              "trail_ms"):
        assert k in s


def test_lowered_surface_steps_uncovered_cells():
    w = FakeWorld(surface=40)
    w.surface_rev = 0
    tr = Trails(w)
    w.surface[70] = 45                      # worn: cells 40..44 of column 70 now above ground
    w.surface_rev += 1
    tr.lay(70, 44, C.PHER_MAX)
    steps(tr, math.ceil(Trails.fade_s() / C.PHER_STEP_S) + 1)
    assert tr.stats()["trail_cells"] == 0
    steps(tr, 200)
    assert tr.empty


def test_range_turn_back_waits(monkeypatch):
    w, col, a, it, cx = one_forager(monkeypatch, dx=40)
    col.foods = []
    a.x, a.y = fall(w, cx + C.FORAGE_RANGE + 2, 0)
    a.task, a.pause, a.bout, a.trail_wait = "trail", 0.0, 100.0, 0.0
    for x in range(a.x - 3, a.x + 4):
        for y in range(a.y - 3, a.y + 1):
            col.trails.lay(x, y, 3.0)
    col.update(0.5)
    assert a.task == "search" and a.trail_wait == pytest.approx(C.PHER_RECHECK_S)
