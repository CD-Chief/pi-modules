"""Queens that come back (phase 15 block 3)."""
import json
import random

import pytest

from modules.antfarm import brood as B
from modules.antfarm import config as C
from modules.antfarm import flight as FL
from modules.antfarm import queens as QN
from modules.antfarm import roles as R
from modules.antfarm import rooms as RM
from modules.antfarm import shelter as SH
from modules.antfarm import state
from modules.antfarm import workers as WK
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest

SUMMER = 50 * C.LIFE_DAY_S


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def add_rooms(col, widths):
    """Finished flat rooms in a row beside the founding chamber, one floor width each."""
    n, w = col.nest, col.world
    base = max(y for _, y in n.chamber)
    x = max(cx for cx, _ in n.chamber) + 1
    for i, width in enumerate(widths):
        y = base
        for cx in (x - 2, x - 1):          # the passage from the room before
            w.dig(cx, y)
            w.dig(cx, y - 1)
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


def arrive(col, n=1):
    """n queens back from a flight, standing on the grass."""
    fly(col, n)
    assert run(col, 120, until=lambda: col.flight is None and len(col.extra_queens) == n)
    return col.extra_queens


def live(col, seconds, dt=0.1, until=None):
    for _ in range(int(seconds / dt)):
        QN.step(col, dt)
        if until is not None and until():
            return True
    return until is None


def in_room(col, q):
    return (q.x, q.y) in {(x, y - up) for x, y in col.room_floor(q.room) for up in (0, 1)}


def test_she_walks_in_and_stays_in_her_room():
    col = make()
    q, = arrive(col)
    assert live(col, 300, until=lambda: q.phase == "colony")
    assert in_room(col, q) and q.task == "rest" and col.brood == []
    seen = set()
    for _ in range(20000):
        QN.step(col, 0.1)
        seen.add(q.task)
        assert in_room(col, q)
    assert seen == {"rest", "walk"} and col.brood == [] and q.laid == 0


@pytest.mark.parametrize("cause", ["age", "starved"])
def test_she_dies_and_her_body_fades(cause, monkeypatch):
    col = make()
    q, = arrive(col)
    if cause == "age":
        q.life_d = 0.0
    else:
        q.reserve = 0.0
        monkeypatch.setattr(C, "QUEEN_DIE_D", 1e9)
    assert live(col, 100, until=lambda: not col.extra_queens)
    assert q.cause == cause and col.queens_lost == 1
    body, = [it for it in col.items if it.get("extra")]
    assert body["queen"] and body["kind"] == "body"
    col.refuse_step(C.DECAY_D["body"] * C.LIFE_DAY_S - 1)
    assert body in col.items
    col.refuse_step(C.BROOD_STEP_S)
    assert body not in col.items


def test_home_move_skips_her_room_and_room_need_counts_her(monkeypatch):
    col = make()
    monkeypatch.setattr(C, "HOME_MOVE_N", 1)
    monkeypatch.setattr(C, "HOME_DEEPER", 0)
    for r in col.nest.rooms:
        r["shape"] = "hall"
    for a in col.workers:
        a.role = "idle"
    need = RM.room_need(col)
    q, = arrive(col)
    assert RM.room_need(col) == need + C.ROOM_QUEEN
    col.nest.rooms = col.nest.rooms[:q.room]
    for i, r in enumerate(col.nest.rooms):
        r["done"] = i + 1 == q.room
    col.home_check(C.ROOM_CHECK_S)
    assert col.nest.home_to is None


@pytest.mark.parametrize("who", ["queen", "winged"])
def test_a_passage_with_her_in_it_is_not_packed(who):
    col = make()
    q, = arrive(col)
    cell = col.room_floor(1)[0]
    far = (cell[0] + 1, cell[1])
    col.nest.spurs.append({"cells": [far], "done": True, "fill": True, "used": 0.0,
                           "beetle": True})
    col.world.dig(*far)
    q.x, q.y = far
    if who == "winged":
        col.extra_queens.remove(q)
        col.winged.append(q)
    assert col.fill_target() is None and col.nest.spurs


def test_queen_check_draws_as_before():
    col = make()
    col.queen.reserve, col.queen.life_d = 0.05, 1e9
    rng = random.Random()
    rng.setstate(col.rng.getstate())
    reserve, dt = col.queen.reserve, 1.0
    for _ in range(500):
        reserve = max(0.0, reserve - C.QUEEN_UPKEEP_D * dt * col.pace / C.LIFE_DAY_BASE)
        x = (C.QUEEN_LOW - reserve) / C.QUEEN_LOW
        if B.chance(rng, C.QUEEN_DIE_D * x * x, dt / C.LIFE_DAY_S):
            break
        col.queen_check(dt)
    assert col.rng.getstate() == rng.getstate() and col.queen.reserve == reserve


def test_a_saved_and_a_running_colony_stay_the_same():
    col = make(workers=0)
    arrive(col, 2)
    live(col, 5)
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    other = state.colony_from_dict(d, col.world)
    for _ in range(600):
        QN.step(col, 0.5)
        QN.step(other, 0.5)
    a, b = state.colony_to_dict(col), state.colony_to_dict(other)
    assert a["extra_queens"] == b["extra_queens"] and a["rng"] == b["rng"]


def nurses(col, n=1):
    out = col.workers[:n]
    for a in out:
        a.role = "nurse"
        a.role_t = 1e9
        a.hunger = 0.0
    return out


def settled(col, n=1):
    """n extra queens resting in their rooms, the founding queen fed."""
    queens = arrive(col, n)
    assert live(col, 600, until=lambda: all(q.phase == "colony" for q in queens))
    col.queen.task, col.queen.timer, col.queen.reserve = "rest", 1e9, 1.0
    for q in queens:
        q.walk_at = 1e18
        q.reserve = 1.0
    return queens


def work(col, a, seconds, dt=0.1, until=None):
    for _ in range(int(seconds / dt)):
        WK.update(a, dt, col)
        if until is not None and until():
            return True
    return until is None


def test_a_nurse_feeds_the_hungriest_queen_and_goes_back_to_the_founding_one():
    col = make()
    q, p = settled(col, 2)
    a, = nurses(col)
    col.food = 3.0
    q.reserve, p.reserve, col.queen.reserve = 0.5, 0.3, 0.6
    assert WK.hungry_queen(col) is p
    books = col.food + a.crop + p.reserve + q.reserve + col.queen.reserve
    assert work(col, a, 600, until=lambda: p.reserve > 0.3)
    assert a.whom == p.room and col.queen_feeds == 1
    p.reserve = q.reserve = 1.0
    assert work(col, a, 600, until=lambda: col.queen.reserve > 0.6)
    assert a.whom == 0
    assert col.food + a.crop + col.food_used == pytest.approx(3.0)
    assert books == pytest.approx(3.0 + 1.4)


def test_ties_go_to_the_founding_queen_and_a_dead_one_is_given_up():
    col = make()
    q, = settled(col)
    a, = nurses(col)
    q.reserve = col.queen.reserve = 0.5
    assert WK.hungry_queen(col) is col.queen
    col.queen.reserve = 1.0
    col.food = 3.0
    assert work(col, a, 60, until=lambda: a.task == "queen")
    assert a.whom == q.room and WK.queen_of(col, a.whom) is q
    col.extra_queens.remove(q)
    WK.update(a, 0.1, col)
    assert a.task == "tend" and WK.queen_of(col, a.whom) is None


def test_tenders_stand_by_the_founding_queen_first_then_two_by_an_extra_one():
    col = make(workers=24)
    q, = settled(col)
    ants = nurses(col, 6)
    while ants:
        whom = WK._court_for(col)
        if whom is None:
            break
        a = ants.pop()
        a.whom, a.task = whom, "court"
        a.timer = 1e9
    court = [a.whom for a in col.workers if a.task == "court"]
    assert sorted(court) == [0, 0, q.room, q.room] and WK._court_for(col) is None
    for a in col.workers:
        if a.task == "court" and a.whom == q.room:
            a.x, a.y = q.x, q.y
            work(col, a, 60)
            assert a.task == "court" and abs(a.x - q.x) <= C.COURT_DX[1] + 2


def test_a_tender_with_food_feeds_the_queen_it_stands_by():
    col = make(workers=24)
    q, = settled(col)
    a, = nurses(col)
    a.whom, a.task, a.timer, a.crop = q.room, "court", 1e9, 0.05
    q.reserve, col.queen.reserve = 0.6, 0.2
    a.x, a.y = q.x, q.y
    WK.update(a, 0.1, col)
    assert a.task == "queen" and a.whom == q.room


def test_the_nurse_stimulus_hears_every_queen():
    col = make()
    q, = settled(col)
    q.reserve = 0.0
    assert R.decide(col)["nurse"] == pytest.approx(1.0)


def test_without_extra_queens_nothing_changes():
    cols = [make(), make()]
    for col in cols:
        nurses(col, 6)
        col.queen.reserve, col.queen.task, col.queen.timer, col.food = 0.5, "rest", 1e9, 2.0
    del cols[1].extra_queens
    for col in cols:
        for _ in range(600):
            for a in col.workers:
                WK.update(a, 0.5, col)
    assert cols[0].rng.getstate() == cols[1].rng.getstate()
    assert cols[0].queen.reserve == cols[1].queen.reserve
