"""Passing creatures (phase 11 block 3)."""
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import creatures as CR
from modules.antfarm import world as W
from modules.antfarm.colony import Colony


def make(seed=42, workers=3):
    w = W.World(seed)
    col = Colony(w, random.Random(seed), test_workers=workers)
    return col


@pytest.fixture
def col():
    c = make()
    c.creature_wait = 0.0
    return c


def force(col, kind):
    """Spawn a given kind by pinning the weights."""
    old = {k: dict(v) for k, v in C.CREATURE_KINDS.items()}
    try:
        for k in C.CREATURE_KINDS:
            C.CREATURE_KINDS[k]["w"] = 1.0 if k == kind else 0.0
        CR.spawn(col)
    finally:
        for k, v in old.items():
            C.CREATURE_KINDS[k].update(v)
    return col.creature


def test_one_at_a_time_and_gap(col):
    seen, gaps, was = 0, [], None
    for _ in range(40000):
        col.creature_rng  # noqa
        CR.step(col, 1.0)
        c = col.creature
        if c is not None and was is None:
            seen += 1
        if c is None and was is not None:
            assert C.CREATURE_GAP_S[0] <= col.creature_wait <= C.CREATURE_GAP_S[1]
            gaps.append(col.creature_wait)
        was = c
    assert col.creatures == seen and seen >= 5


def test_kinds_follow_weights():
    col = make()
    kinds = set()
    for _ in range(200):
        col.creature = None
        CR.spawn(col)
        kinds.add(col.creature.kind)
        assert not col.nest or not col.nest.in_keep(col.creature.x) or col.creature.kind == "ladybird"
    assert kinds == set(C.CREATURE_KINDS)


def test_own_stream(col):
    before = col.rng.getstate()
    for _ in range(3000):
        CR.step(col, 1.0)
    assert col.rng.getstate() == before


def test_off(col, monkeypatch):
    monkeypatch.setattr(C, "CREATURES_ON", False)
    for _ in range(100):
        CR.step(col, 1.0)
    assert col.creature is None and col.creatures == 0


def test_fresh_load_waits():
    col = make()
    assert col.creature is None
    assert C.CREATURE_FIRST_S[0] <= col.creature_wait <= C.CREATURE_FIRST_S[1]


def test_woodlouse_and_beetle_speed(col):
    w = force(col, "woodlouse")
    x0 = w.fx
    CR.step(col, 10.0)
    assert abs(abs(w.fx - x0) - 8.0) < 0.01 or w.state == "gone"
    col.creature = None
    b = force(col, "beetle")
    x0 = b.fx
    CR.step(col, 1.0)
    assert abs(b.fx - x0) > abs(8.0 / 10) * 5 or b.state == "gone"
    for _ in range(100):
        CR.step(col, 5.0)
        if col.creature is None:
            break
    assert col.creature is None


def test_springtail_hops(col):
    s = force(col, "springtail")
    states, lifts = set(), []
    for _ in range(300):
        CR.step(col, 0.25)
        if col.creature is None:
            break
        states.add(s.state)
        lifts.append((s.state, s.lift))
    assert {"rest", "hop"} <= states
    assert all(l == 0 for st, l in lifts if st == "rest")
    assert any(l > 0 for st, l in lifts if st == "hop")


def ladybird(col):
    for _ in range(50):
        col.creature = None
        c = force(col, "ladybird")
        if c.kind == "ladybird":
            return c
    pytest.skip("no shown stem with aphids")


def test_ladybird_stays_then_flies(col):
    c = ladybird(col)
    for w in col.workers:
        w.y = col.world.surface[w.x] + 20     # underground
    top = col.clusters[col.stem_cluster[c.stem]]["s"] - 6.0
    for _ in range(200):
        CR.step(col, 1.0)
        if c.state == "wait":
            break
    assert c.state == "wait" and abs(c.lift - top) < 0.5
    for _ in range(int(C.LADYBIRD_STAY_S[1]) + 5):
        CR.step(col, 1.0)
    assert c.state in ("fly", "gone") and col.chased == 0


def test_ladybird_chased(col):
    c = ladybird(col)
    for _ in range(200):
        CR.step(col, 1.0)
        if c.state == "wait":
            break
    a = col.workers[0]
    a.x = c.x
    a.y = col.world.surface[c.x] - 1
    CR.step(col, 0.1)
    assert c.state == "fly" and col.chased == 1
    assert any(e["kind"] == "chase" for e in col.events.items)


def test_catch(col, monkeypatch):
    s = force(col, "springtail")
    s.state, s.timer = "rest", 100.0
    a = col.workers[0]
    a.x, a.y = s.x, s.y
    monkeypatch.setattr(C, "SPRINGTAIL_CATCH_P", 0.0)
    assert not CR.catch(a, col) and col.creature is s
    assert not CR.catch(a, col)            # one roll per ant
    b = col.workers[1]
    b.x, b.y = s.x, s.y
    monkeypatch.setattr(C, "SPRINGTAIL_CATCH_P", 1.0)
    assert CR.catch(b, col)
    assert b.carrying == "prey" and col.caught == 1 and col.creature is None


def test_caught_prey_unloads_once(monkeypatch):
    from modules.antfarm import workers as WK
    from test_death import born
    from test_opening import fast, opened_colony
    from test_share import floor_cells
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    col.brood[:] = []
    col.food = C.FOOD_MAX * 0.5
    (x, y), = floor_cells(w, col, 1)
    a = born(col, x, y)
    a.role, a.task, a.timer, a.hunger = "forage", "search", 1e9, 0.0
    col.creature_wait = 0.0
    s = force(col, "springtail")
    s.state, s.timer = "rest", 100.0
    a.x, a.y = s.x, s.y
    monkeypatch.setattr(C, "SPRINGTAIL_CATCH_P", 1.0)
    assert CR.catch(a, col) and a.carrying == "prey"
    a.x, a.y, a.task = x, y, "home"
    f0, in0 = col.food, col.food_in
    for _ in range(4000):
        WK.update(a, 0.25, col)
        if a.carrying is None:
            break
    assert a.carrying is None
    assert abs(col.food - (f0 + C.FOOD_LOAD)) < 1e-6
    assert abs(col.food_in - in0 - C.FOOD_LOAD) < 1e-6


def test_director_drops_gone_creature(col):
    from modules.antfarm.director import Director
    c = force(col, "woodlouse")
    d = Director()
    alive = lambda a: a is col.queen or a in col.workers or a is col.creature  # noqa: E731
    t = 0.0
    d.step(t, col.events, alive, col)
    while d.ant is not c and t < 200:
        t += C.CAM_DIRECT_S
        d.step(t, col.events, alive, col)
    assert d.ant is c and alive(c)
    CR._end(col)
    assert not alive(c)
    d.step(t + C.CAM_DIRECT_S, col.events, alive, col)
    assert d.ant is None


def test_climbing_worker_chases_ladybird(col):
    c = ladybird(col)
    for _ in range(200):
        CR.step(col, 1.0)
        if c.state == "wait":
            break
    assert c.state == "wait"
    a = col.workers[0]
    a.y = col.world.surface[a.x] + 20          # not on the column itself
    a.task, a.perch = "climb", c.stem
    CR.step(col, 0.1)
    assert c.state == "fly" and col.chased == 1
    assert sum(e["kind"] == "chase" for e in col.events.items) == 1


def test_hopping_not_caught(col):
    s = force(col, "springtail")
    s.state = "hop"
    a = col.workers[0]
    a.x, a.y = s.x, s.y
    assert not CR.catch(a, col)


def test_beetle_turns_once(col):
    b = force(col, "beetle")
    b.fx = 600.0
    b.x = 600
    b.dir = 1
    b.y = int(col.world.surface[600]) - 1
    ahead, behind = col.workers[0], col.workers[1]
    for a, dx in ((ahead, 3), (behind, -3)):
        a.x, a.y, a.task, a.heading = 600 + dx, b.y, "search", 0
    CR._avoid(col, b)
    CR._avoid(col, b)
    assert ahead.heading == 4 and behind.heading == 0 and col.avoids == 1


def test_director_alive(col):
    c = force(col, "woodlouse")
    assert any(e["ant"] is c for e in col.events.items)


def test_sprite_widths():
    from modules.antfarm.sprites import SpriteBank
    import pygame
    pygame.init()
    bank = SpriteBank()
    for k, w in C.CREATURE_WIDTHS.items():
        s = bank.creature(k, 1.0)
        assert abs(s.get_width() - w) <= 1
        assert bank.creature(k, 1.0, True).get_width() == s.get_width()


def _renderer(col):
    import pygame
    from datetime import datetime, timezone
    from modules.antfarm import palette
    from modules.antfarm.render import Renderer
    from modules.antfarm.sky import Sky
    from runner.sun import SkyClock
    pygame.init()
    pygame.display.set_mode((800, 480))
    clock = SkyClock(at=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    sky.set_weather(0)
    return Renderer(col.world, palette.WORLD, sky, col)


def test_blit_added_and_hop_lifted():
    col = make()
    r = _renderer(col)
    r.cur_view = (0, 0, 300, 100)
    r._build_blits()
    n0 = len(r.blit_list)
    s = force(col, "springtail")
    s.state, s.lift, s.fx = "rest", 0.0, 100.0
    CR._place(col, s)
    r._build_blits()
    assert len(r.blit_list) == n0 + 1
    y_rest = r.blit_list[-1][1][1]
    s.state, s.lift = "hop", 8.0
    r._build_blits()
    assert r.blit_list[-1][1][1] < y_rest
    s.fx = 1000.0
    r._build_blits()
    assert len(r.blit_list) == n0
