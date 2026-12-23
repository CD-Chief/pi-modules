"""Climbing stems and milking aphids (phase 11 block 2)."""
import pytest

from modules.antfarm import config as C
from modules.antfarm import workers as WK

from test_death import born
from test_opening import fast, opened_colony


@pytest.fixture
def opened(monkeypatch):
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.workers[:] = []
    monkeypatch.setattr(WK.AP, "shown", lambda world, st: True)
    monkeypatch.setattr(WK.FD, "touching", lambda c, x, y: None)
    monkeypatch.setattr(WK.Ant, "update", lambda self, dt, world, rng: False)
    monkeypatch.setattr(WK, "above_ground", lambda world, a: True)
    return w, col


def foot(col, with_cluster=True):
    """(stem index, cluster index or None) of a stem that has (or lacks) a cluster."""
    for i in range(len(col.stems)):
        if (i in col.stem_cluster) == with_cluster:
            return i, col.stem_cluster.get(i)
    raise AssertionError("no such stem")


def searcher(col, i, task="search"):
    st = col.stems[i]
    a = born(col, st["x"], col.world.surface[st["x"]] - 1)
    a.role, a.task, a.timer, a.hunger, a.trail_wait = "forage", task, 1e9, 0.0, 1e9
    a.far, a.perch, a.carrying, a.crop = 0.0, -1, None, 0.0
    return a


def run(a, col, n, dt=0.5):
    for _ in range(n):
        WK._run_forage(a, dt, col)


def test_certain_roll_climbs(opened, monkeypatch):
    w, col = opened
    i, ci = foot(col)
    col.traits["climb_p"] = 1.0
    a = searcher(col, i)
    run(a, col, 1)
    assert a.task == "climb" and a.perch == i and col.climbs == 1
    assert a.climb_to == col.clusters[ci]["s"]
    run(a, col, 3)
    assert a.climb == pytest.approx(3 * C.CLIMB_SPEED * 0.5)


def test_zero_chance_never_climbs(opened, monkeypatch):
    w, col = opened
    i, _ = foot(col)
    col.traits["climb_p"] = 0.0
    for _ in range(30):
        a = searcher(col, i)
        run(a, col, 3)
        assert a.task == "search"
    assert col.climbs == 0


def test_one_roll_per_visit(opened, monkeypatch):
    w, col = opened
    i, _ = foot(col)
    col.traits["climb_p"] = 0.5
    rolls = []
    a = searcher(col, i)
    col.rng.random = lambda: rolls.append(1) or 0.99     # every roll misses
    run(a, col, 20)
    assert len(rolls) == 1
    a.x += 1                       # off the column: perch resets, the next visit rolls again
    run(a, col, 1)
    assert a.perch == -1
    a.x -= 1
    run(a, col, 1)
    assert len(rolls) == 2


def test_milk_fills_crop_and_comes_down(opened, monkeypatch):
    w, col = opened
    i, ci = foot(col)
    col.traits["climb_p"] = 1.0
    col.aphid_dew[ci] = 3.0
    a = searcher(col, i)
    a.timer = 77.0
    before = col.food_in
    run(a, col, int((col.clusters[ci]["s"] / C.CLIMB_SPEED + C.MILK_S) / 0.5) + 6)
    assert a.task == "milk" or a.climb_to == 0.0
    run(a, col, 60)
    assert a.carrying == "crop" and a.crop == C.FOOD_LOAD
    assert col.aphid_dew[ci] == 2.0 and col.milks == 1
    assert a.task == "home" and a.climb == 0.0 and a.perch == -1
    assert a.timer == 77.0                    # the trip timer waited
    assert col.food_in == before              # counted when unloaded, once


def test_milk_with_residual_crop_keeps_books(opened, monkeypatch):
    w, col = opened
    i, ci = foot(col)
    a = searcher(col, i)
    a.crop = 0.25
    col.food_in = 1.0
    a.task, a.perch, a.climb, a.climb_to, a.climb_t = "milk", i, 5.0, 5.0, 0.0
    a.climb_to = col.clusters[ci]["s"]
    WK._run_forage(a, 0.1, col)
    assert a.crop == pytest.approx(0.25 + C.FOOD_LOAD)
    assert col.food_in == pytest.approx(0.75)


def test_empty_cluster_sends_it_down_empty(opened, monkeypatch):
    w, col = opened
    i, ci = foot(col)
    col.traits["climb_p"] = 1.0
    col.aphid_dew[ci] = 0.4
    a = searcher(col, i)
    run(a, col, 200)
    assert a.carrying is None and a.climb == 0.0 and a.task == "search"
    assert col.milks == 0 and col.aphid_dew[ci] == 0.4
    assert a.perch == a.x                     # no second roll on the same visit


def test_trail_follower_climbs_to_dew(opened, monkeypatch):
    w, col = opened
    i, ci = foot(col)
    monkeypatch.setattr(WK.Ant, "follow", lambda self, dt, world, rng, grid: True)
    col.traits["climb_p"] = 0.0
    a = searcher(col, i, task="trail")
    WK._run_trail(a, 0.5, col)
    assert a.task == "climb" and a.perch == i
    col.aphid_dew[ci] = 0.5
    b = searcher(col, i, task="trail")
    WK._run_trail(b, 0.5, col)
    assert b.task == "trail"


def test_go_home_mid_climb_drops_to_ground(opened):
    w, col = opened
    i, ci = foot(col)
    a = searcher(col, i)
    a.task, a.perch, a.climb, a.climb_to, a.climb_t = "milk", i, 30.0, 30.0, 3.0
    WK.go_home(a, col)
    assert (a.task, a.climb, a.perch, a.climb_t) == ("home", 0.0, -1, 0.0)


# Drawing

import os  # noqa: E402

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import random  # noqa: E402

import pygame  # noqa: E402

from modules.antfarm import aphids as AP  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def make_renderer(col):
    from datetime import datetime, timezone
    clock = SkyClock(at=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    sky.set_weather(0)
    return Renderer(col.world, palette.WORLD, sky, col)


def shown_cluster(r):
    for cl in r.clusters:
        if AP.shown(r.world, r.stems[cl["stem"]]):
            return cl
    raise AssertionError("no shown cluster")


def test_aphids_are_blits_not_in_flora_layer(screen):
    w = W.World(42)
    col = Colony(w, random.Random(42))
    r = make_renderer(col)
    cl = shown_cluster(r)
    st = r.stems[cl["stem"]]
    fx = 2 * st["x"] + st["bx"]
    fy = 2 * int(w.surface[st["x"]]) + 1 - r.flora_y0
    dx, dy = cl["aphids"][0]
    want = {tuple(r._tone(c))[:3] for c in palette.WORLD["aphid"]}
    assert tuple(r.flora.get_at((fx + dx, fy + dy)))[:3] not in want


def climber(col, r, i, climb, up=True, task="climb"):
    st = r.stems[i]
    a = born(col, st["x"], col.world.surface[st["x"]] - 1)
    a.role, a.task, a.perch, a.climb = "forage", task, i, float(climb)
    a.climb_to = 60.0 if up else 0.0
    return a


def test_climber_drawn_at_stem_point(screen):
    w = W.World(42)
    col = Colony(w, random.Random(42))
    r = make_renderer(col)
    cl = shown_cluster(r)
    i = cl["stem"]
    st = r.stems[i]
    a = climber(col, r, i, 40.0)
    px, py = AP.point(st, 40.0)
    fx = 2 * st["x"] + st["bx"] + px
    fy = 2 * int(w.surface[st["x"]]) + 1 + py
    up_spr = r.bank.climb_sprite(a, True)
    dn_spr = r.bank.climb_sprite(a, False)
    assert up_spr is not dn_spr
    r._build_blits()
    spr, pos = [b for b in r.blit_list if b[0] is up_spr][0]
    assert abs(pos[0] + up_spr.get_width() - fx) <= 2
    assert abs(pos[1] + up_spr.get_height() / 2 - fy) <= 2
    a.climb_to = 0.0
    r._build_blits()
    assert any(b[0] is dn_spr for b in r.blit_list)
    n = len(r.blit_list)
    a.task, a.climb_to, a.climb_t = "milk", 40.0, C.MILK_S      # first half: no aphid drop
    r._build_blits()
    assert len(r.blit_list) == n + 1                    # the honeydew drop
    assert any(b[0] is up_spr for b in r.blit_list)


def test_follower_climb_trait(opened, monkeypatch):
    w, col = opened
    i, ci = foot(col)
    monkeypatch.setattr(WK.Ant, "follow", lambda self, dt, world, rng, grid: True)
    col.traits["follow_climb"] = 0.0
    a = searcher(col, i, task="trail")
    WK._run_trail(a, 0.5, col)
    WK._run_trail(a, 0.5, col)
    assert a.task == "trail" and a.perch == a.x and col.climbs == 0   # one roll per visit
    col.traits["follow_climb"] = 1.0
    b = searcher(col, i, task="trail")
    WK._run_trail(b, 0.5, col)
    assert b.task == "climb"

