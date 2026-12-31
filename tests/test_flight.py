"""The flight day in the simulation (phase 15 block 1)."""
import json
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import flight as FL
from modules.antfarm import shelter as SH
from modules.antfarm import state
from modules.antfarm import world as W
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest

SUMMER = 50 * C.LIFE_DAY_S      # colony day 50 of the first summer


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


def make(workers=60, seed=42):
    """A colony with a hand-made open nest, every worker below ground, on a summer day."""
    w = W.World(seed)
    col = Colony(w, random.Random(seed), test_workers=workers)
    x = C.GRID_W // 2
    col.nest = plan_nest(w, (x, int(w.surface[x]) - 1), random.Random(seed))
    col.nest.opened = True
    for c in col.nest.shaft + col.nest.chamber + col.nest.plug:
        w.dig(*c)
    col.queen.phase = "sealed"
    for a in col.workers:
        a.role = "idle"
        a.x, a.y = col.nest.floor[0]
    col.t = SUMMER
    out = [{"stage": "pupa", "age": 0.0, "caste": c, "pile": 0}
                for c in ["queen"] * 6 + ["male"] * 10]
    col.hatch(out)
    col.flight_wait = 0.0
    return col


def run(col, seconds, dt=0.1, until=None):
    for _ in range(int(seconds / dt)):
        FL.step(col, dt)
        if until is not None and until():
            return True
    return until is None


def test_starts_when_all_conditions_hold():
    col = make()
    assert FL.allowed(col)
    FL.step(col, 0.1)
    assert col.flight is not None and col.flights == 1 and col.flight_year == 1
    assert 5 + 10 <= len(col.flight.queue) + len(col.flyers) <= 8 + 16


@pytest.mark.parametrize("spoil", [
    lambda c: setattr(c, "t", 10 * C.LIFE_DAY_S),            # early summer
    lambda c: setattr(c, "t", 160 * C.LIFE_DAY_S),           # autumn
    lambda c: setattr(c, "day", 0.5),                        # dusk
    lambda c: c.wx.update(rain=0.2),
    lambda c: setattr(c, "rain_plug", True),
    lambda c: setattr(c, "shelter", True),
    lambda c: c.winged.clear(),
    lambda c: c.brood.append({"stage": "pupa", "caste": "male"}),
    lambda c: setattr(c.workers[0], "held", {"stage": "pupa", "caste": "queen"}),
    lambda c: setattr(c, "spider", object()),
    lambda c: setattr(c, "quarry", object()),
    lambda c: setattr(c, "intruder", object()),
    lambda c: c.nest.spurs.append({"beetle": True, "keep": (0, 1), "cells": []}),
    lambda c: setattr(c.nest, "opened", False),
])
def test_one_condition_stops_it(spoil):
    col = make()
    spoil(col)
    assert not FL.allowed(col)
    FL.step(col, 0.1)
    assert col.flight is None


def test_no_second_flight_once_nobody_waits():
    col = make()
    fly(col, 0.5)
    assert col.winged == [] and not FL.allowed(col)


def test_winged_brood_holds_it_back_until_late():
    col = make()
    col.brood.append({"stage": "pupa", "caste": "male"})
    assert not FL.allowed(col)
    col.t = (C.FLIGHT_LATE_D + 1) * C.LIFE_DAY_S
    assert FL.allowed(col)


def test_every_ant_that_comes_out_was_waiting():
    col = make()
    waiting = set(map(id, col.winged))
    FL.step(col, 0.1)
    assert col.flight.queue and all(id(q) in waiting for q in col.flight.queue)
    seen = set()
    while col.flight is not None:
        FL.step(col, 0.5)
        seen |= {id(f) for f in col.flyers if f.own}
    assert seen == waiting


def test_rain_keeps_the_rest_at_home_and_they_fly_later():
    col = make()
    assert run(col, 100, until=lambda: any(f.state == "go" for f in col.flyers))
    col.wx["rain"] = 0.5
    FL.step(col, 0.1)
    kept = len(col.winged)
    assert kept > 0 and not any(f.state == "out" for f in col.flyers)
    assert run(col, 600, until=lambda: col.flight is None)
    assert len(col.winged) == kept
    col.wx["rain"] = 0.0
    assert run(col, C.FLIGHT_WAIT_S[1] + 10, 1.0, until=lambda: col.flight is not None)
    assert col.flights == 2


def test_the_demo_leaves_the_waiting_ants_alone():
    col = make()
    FL.demo(col)
    FL.step(col, 0.1)
    assert all(isinstance(q, str) for q in col.flight.queue)
    fly(col, 0.5)
    assert len(col.winged) == 16


def test_round_trip_and_old_save():
    col = make()
    col.flight_year = 3
    d = json.loads(json.dumps(state.colony_to_dict(col)))
    assert state.colony_from_dict(d, col.world).flight_year == 3
    del d["flight_year"]
    old = state.colony_from_dict(d, col.world)
    assert old.flight_year == 0 and old.flyers == [] and old.flight is None


def test_the_way_out_to_the_ground():
    col = make()
    state_before = col.rng.getstate()
    assert run(col, 200, until=lambda: any(f.state in ("climb", "beat") for f in col.flyers))
    f = next(f for f in col.flyers if f.state in ("climb", "beat"))
    assert f.x == f.side_x
    assert f.y == int(col.world.surface[f.x]) - 1 and f not in col.workers
    assert f.kind in ("gyne", "male")
    assert col.rng.getstate() == state_before


def test_no_stem_near(monkeypatch):
    monkeypatch.setattr(C, "FLIGHT_NEAR", 0)
    col = make()
    FL.step(col, 0.1)
    assert col.flight.stems == []
    assert run(col, 300, until=lambda: any(f.sex == "queen" for f in col.flyers))
    lo, hi = col.nest.keep
    f = next(f for f in col.flyers if f.sex == "queen")
    assert 6 <= max(lo - f.side_x, f.side_x - hi) <= 30


def test_the_plug_waits_for_those_on_the_way_out():
    col = make()
    for a in col.workers:
        a.x, a.y = col.nest.floor[0]
    col.queen.x, col.queen.y = col.nest.floor[0]
    assert SH.everyone_in(col)
    FL.step(col, 0.1)
    assert col.flyers[0].state == "out"
    assert not SH.everyone_in(col)
    f = col.flyers[0]
    f.state, f.x = "go", col.nest.x0
    assert not SH.everyone_in(col)
    f.x = col.nest.keep[1] + 20
    assert SH.everyone_in(col)


def test_lost_in_the_nest(monkeypatch):
    monkeypatch.setattr(C, "FLIGHT_LOST_S", 0.0)
    col = make()
    FL.step(col, 0.1)
    assert col.flyers == []
    assert len(col.winged) == 16 and col.winged[-1].task == "home"


def fly(col, dt, limit=C.FLIGHT_MAX_S + 180):
    """Run a whole flight. (pairs formed, sim s taken)."""
    t = 0.0
    FL.step(col, dt)
    while col.flight is not None:
        FL.step(col, dt)
        t += dt
        assert t <= limit, "it never ends"
        for f in col.flyers:
            assert f.mate is None or f.mate in col.flyers or f.state == "leave"
    return col.mated, t


@pytest.mark.parametrize("dt", [0.1, 0.5])
def test_a_whole_flight(dt):
    col = make()
    before = col.rng.getstate()
    mated, _ = fly(col, dt)
    assert mated >= 1 and col.flyers == [] and col.flights == 1
    assert col.rng.getstate() == before


def test_the_camera_hears_of_the_swarm_and_a_pair():
    col = make()
    seen = []
    col.events.emit = lambda kind, *a: seen.append(kind)
    fly(col, 0.5)
    assert "swarm" in seen and "pair" in seen


def test_one_queen_and_no_guests(monkeypatch):
    monkeypatch.setattr(C, "FLIGHT_QUEENS", (1, 1))
    monkeypatch.setattr(C, "FLIGHT_GUESTS", (0, 0))
    col = make()
    mated, _ = fly(col, 0.5)
    assert mated == 0 and col.flyers == []


def test_our_males_never_pair_with_our_queens(monkeypatch):
    monkeypatch.setattr(C, "FLIGHT_GUESTS", (0, 0))
    col = make()
    mated, _ = fly(col, 0.5)
    assert mated == 0


@pytest.mark.parametrize("state_name", ["out", "go", "climb", "beat", "air", "mate"])
def test_rain_at_each_state(state_name):
    col = make()
    assert run(col, 900, until=lambda: any(f.state == state_name for f in col.flyers))
    col.wx["rain"] = 0.5
    FL.step(col, 0.1)
    assert col.flight is None or (col.flight.queue == [] and col.flight.guests == 0)
    assert not any(f.state in ("air", "mate") for f in col.flyers)
    n = len(col.flyers)
    assert run(col, 600, until=lambda: col.flight is None)
    assert col.flyers == [] and n >= 0


def test_a_partner_taken_away_mid_pair():
    col = make()
    assert run(col, 900, until=lambda: any(f.state == "mate" for f in col.flyers))
    q = next(f for f in col.flyers if f.state == "mate" and f.sex == "queen")
    m = q.mate
    col.flyers.remove(m)
    FL.step(col, 0.1)
    assert all(f.mate is None or f.mate in col.flyers for f in col.flyers)
    assert q.mate is not m and q.state == "air" and col.mated == 0


def test_nobody_stays_outside_the_frame():
    col = make()
    out = {}
    FL.step(col, 0.5)
    while col.flight is not None:
        FL.step(col, 0.5)
        for f in col.flyers:
            if f.state in ("air", "mate", "leave") and not 0 <= f.fx < FL.FRAME_W:
                out[f] = out.get(f, 0.0) + 0.5
    assert out and max(out.values()) <= 3.0


def test_the_demo_flies_again_and_leaves_the_year_alone():
    col = make(workers=5)
    col.t = 0.0
    col.day = 0.0
    FL.demo(col)
    FL.step(col, 0.5)
    assert col.flight is not None and col.flight_year == 0
    fly(col, 0.5)
    assert col.flight is None and col.flight_wait == C.FLIGHT_DEMO_GAP_S
    run(col, 11, 0.5)
    assert col.flights == 2
