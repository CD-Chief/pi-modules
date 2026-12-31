"""Queens that come back (phase 15 block 3)."""
import json
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import flight as FL
from modules.antfarm import queens as QN
from modules.antfarm import shelter as SH
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest

SUMMER = 50 * C.LIFE_DAY_S


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def add_rooms(col, widths):
    """Finished flat rooms beside the founding chamber, one floor width each."""
    n, w = col.nest, col.world
    base = max(y for _, y in n.chamber)
    x = max(cx for cx, _ in n.chamber) + 1
    for i, width in enumerate(widths):
        y = base + 3 * i
        floor = [(x + k, y) for k in range(width)]
        cells = floor + [(cx, y - 1) for cx, _ in floor]
        for c in cells:
            w.dig(*c)
        n.rooms.append({"kind": "room", "side": 1, "path": 10 + i, "done": True, "tunnel": 0,
                        "cells": cells, "floor": floor, "near": x, "far": x + width - 1,
                        "floor_y": y})
        x += width + 2


def make(widths=(6, 8, 10, 7), workers=20, seed=42):
    """A colony with a hand-made open nest, finished rooms and every worker below ground."""
    w = W.World(seed)
    col = Colony(w, random.Random(seed), test_workers=workers)
    x = C.GRID_W // 2
    col.nest = plan_nest(w, (x, int(w.surface[x]) - 1), random.Random(seed))
    col.nest.opened = True
    for c in col.nest.shaft + col.nest.chamber + col.nest.plug:
        w.dig(*c)
    add_rooms(col, widths)
    col.queen.phase = "colony"
    col.queen.winged = False
    col.queen.x, col.queen.y = col.nest.floor[0]
    for a in col.workers:
        a.role = "idle"
        a.x, a.y = col.nest.floor[0]
    col.t = SUMMER
    return col


def fly(col, queens=1):
    """A flight in which `queens` mated queens have just parted; returns them."""
    cx = (col.nest.x0 + col.nest.x1) // 2
    col.flight = FL.Flight([], 0, cx, [])
    out = []
    for k in range(queens):
        q = FL.Flyer("queen", cx, 10, col.flight_rng)
        m = FL.Flyer("male", cx, 10, col.flight_rng, own=False)
        q.fx, q.fy = 2.0 * cx - 60 + 20 * k, 2.0 * col.world.surface[cx] - 100
        q.state = m.state = "mate"
        q.mate, m.mate = m, q
        q.wait = 0.0
        q.speed = m.speed = C.FLIGHT_SPEED[0]
        q.goal = (q.fx, q.fy)
        col.flyers += [q, m]
        out.append(q)
    return out


def run(col, seconds, dt=0.1, until=None):
    for _ in range(int(seconds / dt)):
        FL.step(col, dt)
        if until is not None and until():
            return True
    return until is None


def test_two_come_back_and_the_third_flies_away():
    col = make()
    a, b, c = fly(col, 3)
    FL.step(col, 0.1)
    assert [f.state for f in (a, b, c)] == ["down", "down", "leave"]
    assert col.mated == 3 and a.room != b.room and a.mate is None
    assert [a.room, b.room] == [3, 2]              # the largest floors first
    assert a.goal[1] == 2 * col.world.surface[a.side_x]
    lo, hi = col.nest.keep
    assert C.RETURN_NEAR[0] <= lo - a.side_x <= C.RETURN_NEAR[1]
    run(col, 120, until=lambda: col.flight is None)
    assert col.flight is None and col.queens_back == 2 and len(col.extra_queens) == 2
    for q, room in zip(col.extra_queens, (3, 2)):
        assert q.room == room and q.phase == "enter" and not q.winged
        assert q.y == col.world.surface[q.x] - 1 and q.reserve == C.RETURN_RESERVE
        assert C.QUEEN_LIFE_D[0] <= q.life_d <= C.QUEEN_LIFE_D[1]
    wings = sorted((it["x"], it["y"]) for it in col.items if it["kind"] == "wings")
    assert wings == sorted((q.x, q.y) for q in col.extra_queens)


def test_none_without_a_free_room_or_at_the_maximum():
    col = make(widths=())
    q, = fly(col)
    FL.step(col, 0.1)
    assert q.state == "leave"
    col = make(widths=(6,) * 6)
    col.extra_queens = [type("Q", (), {"room": i})() for i in (1, 2, 3)]
    q, = fly(col)
    FL.step(col, 0.1)
    assert q.state == "leave"


def test_free_room_leaves_out_home_pantry_and_taken():
    col = make()
    col.nest.home, col.nest.home_to = 3, 2
    col.nest.rooms[3]["shape"] = "pantry"
    assert QN.free_room(col) == 1
    col.extra_queens = [type("Q", (), {"room": 1})()]
    assert QN.free_room(col) == 0


@pytest.mark.parametrize("state_", ["down", "shed"])
def test_rain_lets_her_in_and_holds_the_plug(state_):
    col = make()
    q, = fly(col)
    run(col, 60, until=lambda: q.state == state_)
    col.wx.update(rain=0.5)
    assert not SH.everyone_in(col)
    run(col, 120, until=lambda: col.extra_queens)
    assert col.extra_queens and not SH.everyone_in(col)     # she is still above ground


def test_the_flight_draws_nothing_from_the_colony():
    col = make()
    fly(col, 2)
    before = col.rng.getstate()
    run(col, 120, until=lambda: col.flight is None)
    assert col.queens_back == 2 and col.rng.getstate() == before


def test_saved_and_loaded_and_an_old_save():
    col = make()
    fly(col, 2)
    run(col, 120, until=lambda: col.flight is None)
    col.queens_lost = 1
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    new = state.colony_from_dict(d, col.world)
    again = state.colony_to_dict(new)
    for k in ("extra_queens", "queens_back", "queens_lost"):
        assert again[k] == d[k]
    assert (new.queens_back, new.queens_lost, len(new.extra_queens)) == (2, 1, 2)
    for k in ("extra_queens", "queens_back", "queens_lost"):
        del d[k]
    old = state.colony_from_dict(d, col.world)
    assert old.extra_queens == [] and old.queens_back == old.queens_lost == 0
