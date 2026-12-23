import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import random  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import wind as WD  # noqa: E402
from modules.antfarm import world as W  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


VIEW = (900, 200, 800, 480)


def test_wind_step_phase_bend():
    assert WD.wind_step(0.0) == 0.0 and WD.wind_step(0.29) == 0.0
    assert WD.wind_step(0.3) == C.SWAY_MIN
    assert WD.wind_step(0.55) == 0.5
    assert WD.wind_step(1.0) == 1.0
    assert WD.phase(37) == WD.phase(37)
    assert 0 <= WD.phase(5) < 6.2832
    for ph in (0.0, 1.3, 4.0):
        for k in range(C.SWAY_FRAMES):
            b = WD.bend(10.0, ph, k)
            assert 2.0 - 1e-9 <= b <= 10.0 + 1e-9


def make_drift(world):
    clk = Clock()
    return WD.Drift(7, clk), clk


def run(d, clk, world, wind, secs, view=VIEW):
    for _ in range(int(secs / 0.1)):
        clk.t += 0.1
        d.step(world, wind, view)


def test_no_spawn_at_low_wind_spawn_cap_at_high(screen):
    w = W.World(42)
    d, clk = make_drift(w)
    d.step(w, 0.4, VIEW)
    run(d, clk, w, 0.4, 30)
    assert d.items == []
    run(d, clk, w, 1.0, 60)
    assert 0 < d.air() <= C.DRIFT_MAX


def test_leaf_settles_fades_and_goes(screen):
    w = W.World(42)
    d, clk = make_drift(w)
    x = 950
    gy = 2 * int(w.surface[x // 2])
    d.items.append([float(x), gy - 5.0, "leaf", 0, 0.0, 0.0])
    run(d, clk, w, 0.0, 12.0)
    st = d.settled()
    assert len(st) == 1
    assert abs(st[0][1] - (2 * int(w.surface[int(st[0][0]) // 2]) - 1)) < 1.5
    t0 = st[0][5]
    steps = set()
    while clk.t - t0 < C.LEAF_STAY_S + C.LEAF_FADE_S - 0.5:
        clk.t += 0.5
        d.step(w, 0.0, VIEW)
        steps.add(d._fade_step(st[0], clk.t))
    assert steps == {0, 1, 2, 3}
    run(d, clk, w, 0.0, 2.0)
    assert d.settled() == []


def test_settled_cap_and_fluff_never_settles(screen):
    w = W.World(42)
    d, clk = make_drift(w)
    for i in range(C.SETTLED_MAX + 5):
        d.items.append([900.0 + i, 0.0, "settled", 0, 0.0, 100.0 + i * 0.01])
    fl = [950.0, 2 * float(w.surface[475]) - 3, "fluff", 0, 0.0, 0.0]
    d.items.append(fl)
    run(d, clk, w, 1.0, 3.0)
    assert len(d.settled()) == C.SETTLED_MAX
    assert fl[2] == "fluff"
    assert all(it[2] != "settled" or it[5] >= 100.0 + 5 * 0.01 for it in d.items)


def _leaf_x_after(secs, hz, monkeypatch, step):
    monkeypatch.setattr(C, "DRIFT_STEP_S", step)
    w = W.World(42)
    d, clk = make_drift(w)
    leaf = [900.0, 300.0, "leaf", 0, 0.0, 0.0]
    d.items.append(leaf)
    d.step(w, 1.0, VIEW)
    n = 0
    for _ in range(int(secs * hz)):
        clk.t += 1.0 / hz
        n += bool(d.step(w, 1.0, VIEW))
    return leaf[0], n


def test_drift_moves_five_times_a_second(screen, monkeypatch):
    _, n = _leaf_x_after(1.0, 30, monkeypatch, C.DRIFT_STEP_S)
    assert 4 <= n <= 6


def test_drift_distance_per_second_unchanged(screen, monkeypatch):
    x0 = 900.0
    a, _ = _leaf_x_after(4.0, 30, monkeypatch, 0.2)
    b, _ = _leaf_x_after(4.0, 30, monkeypatch, 0.0)
    assert abs((a - x0) - (b - x0)) <= 0.05 * (b - x0)


def test_stream_apart_from_random_module(screen):
    w = W.World(42)
    random.seed(11)
    want = random.random()
    random.seed(11)
    d, clk = make_drift(w)
    run(d, clk, w, 1.0, 20)
    assert random.random() == want


# ---- the renderer's sway frames ----

from modules.antfarm import aphids as AP  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402


class FakeWeather:
    def __init__(self, wind=0.0):
        self.wind = wind
        self.cover = self.gloom = self.rain = self.wet = 0.0

    def update(self, when):
        pass


def make(world, wind, colony=None):
    from datetime import datetime, timezone
    clock = SkyClock(at=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    wx = FakeWeather(wind)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0, weather=wx)
    clk = Clock()
    r = Renderer(world, palette.WORLD, sky, colony, mono=clk)
    return r, wx, clk


def view_of(r):
    from modules.antfarm.camera import view_size
    w, h = view_size(1)
    x = r.world.surface.__len__() * 2 // 2 - w // 2
    return (x, 200, w, h, 1)


def test_calm_wind_draws_as_today(screen):
    r, wx, clk = make(W.World(42), 0.2)
    v = view_of(r)
    assert r.draw(screen, v) is True
    assert r.draw(screen, v) is False
    assert all(f is None for f in r.sway) and r.sway_builds == 0
    clk.t += 5
    assert r.draw(screen, v) is False


def test_sway_frames_follow_the_clock(screen):
    r, wx, clk = make(W.World(42), 1.0)
    v = view_of(r)
    assert r.draw(screen, v) is True
    assert sum(f is not None for f in r.sway) == 1 and r.sway_builds == 1
    assert r.draw(screen, v) is False
    for i in range(3):
        clk.t += C.SWAY_STEP_S
        before = r.sway_builds
        assert r.draw(screen, v) is True
        assert r.sway_builds == before + 1
    assert all(f is not None for f in r.sway)
    clk.t += C.SWAY_STEP_S
    before = r.sway_builds
    assert r.draw(screen, v) is True and r.sway_builds == before
    wx.wind = 0.2
    r.sky._next = None
    assert r.draw(screen, v) is True
    assert all(f is None for f in r.sway) and r.sway_shown is None


def test_frames_differ_at_the_top_and_match_at_the_ground(screen):
    r, wx, clk = make(W.World(42), 1.0)
    v = view_of(r)
    for _ in range(C.SWAY_FRAMES):
        r.draw(screen, v)
        clk.t += C.SWAY_STEP_S
    a, b = (pygame.surfarray.array3d(f).astype(int) for f in r.sway[:2])
    diff = (a != b).any(axis=2)
    assert diff.any()
    h = diff.shape[1]
    assert not diff[:, h - 3:].any()          # on the ground row the blades stand still
    assert diff[:, :h // 2].any()


def test_tone_change_clears_the_frames(screen):
    r, wx, clk = make(W.World(42), 1.0)
    v = view_of(r)
    for _ in range(2):
        r.draw(screen, v)
        clk.t += C.SWAY_STEP_S
    assert sum(f is not None for f in r.sway) == 2
    r.sky.light = 0.5
    r.draw(screen, v)
    assert sum(f is not None for f in r.sway) == 1


def test_stem_dx_matches_the_painted_tip(screen):
    w = W.World(42)
    r, wx, clk = make(w, 1.0)
    v = view_of(r)
    for st in r.stems:
        assert WD.stem_dx(st, 0, 1.0, 1) == 0.0
    # centre the view on each tested stem so it lies in the painted span
    key = tuple(r.flora.get_colorkey())[:3]
    for kind in ("clump", "shrub"):
        st = next(s for s in r.stems if s["src"][0] == kind and AP.shown(w, s))
        x0 = max(0, min(2400 - v[2], 2 * st["x"] - v[2] // 2))
        v2 = (x0, v[1], v[2], v[3], 1)
        clk.t = 0.0
        r.draw(screen, v2)
        for k in range(C.SWAY_FRAMES):
            clk.t = k * C.SWAY_STEP_S + 0.01
            r.draw(screen, v2)
            fr = r.sway[k]
            tip = st["pts"][-1]
            fx = 2 * st["x"] + st["bx"] - r.flora_span[0] + round(tip[0] + WD.stem_dx(st, -tip[1], 1.0, k))
            fy = 2 * int(w.surface[st["x"]]) + 1 - r.flora_y0 + round(tip[1])
            hit = False
            for dx in (-1, 0, 1):
                for dy in (0, 1, 2):
                    if tuple(fr.get_at((fx + dx, fy + dy)))[:3] != key:
                        hit = True
            assert hit, (kind, k)


def test_climber_follows_its_stem(screen):
    from test_climb import foot, searcher
    from test_opening import fast, opened_colony
    from _pytest.monkeypatch import MonkeyPatch
    mp = MonkeyPatch()
    try:
        fast(mp)
        w, col = opened_colony(1)
        col.workers[:] = []
        mp.setattr(AP, "shown", lambda world, st: True)
        i, _ = foot(col)
        a = searcher(col, i)
        a.task, a.climb, a.perch, a.climb_to = "climb", 20.0, i, 40.0
        col.workers.append(a)
        r, wx, clk = make(w, 1.0, col)
        spr = r.bank.climb_sprite(a, True)
        pos = {}
        for k in (0, 2):
            r.sway_ws, r.sway_shown = 1.0, k
            r._build_blits()
            pos[k] = next(p for s, p in r.blit_list if s is spr)
        st = col.stems[i]
        px, py = AP.point(st, 20.0)
        d = WD.stem_dx(st, -py, 1.0, 2) - WD.stem_dx(st, -py, 1.0, 0)
        assert abs((pos[2][0] - pos[0][0]) - d) <= 1.0
        assert pos[2][0] != pos[0][0] or abs(d) < 0.5
    finally:
        mp.undo()


# ---- leaves in the renderer ----

def leaf_pixels(surf, light=1.0):
    cols = {tuple(c) for c in palette.WIND["leaf"]} | {palette.WIND["fluff"]}
    arr = pygame.surfarray.array3d(surf)
    n = 0
    for c in cols:
        n += int((arr == np.array(c)).all(axis=2).sum())
    return n


import numpy as np  # noqa: E402


def test_leaves_show_in_wind_and_not_in_calm(screen):
    r, wx, clk = make(W.World(42), 1.0)
    v = view_of(r)
    r.draw(screen, v)
    seen = 0
    for _ in range(300):
        clk.t += 0.1
        r.draw(screen, v)
        seen = max(seen, leaf_pixels(screen))
    assert seen > 0
    assert len(r.drift.items) > 0
    r2, wx2, clk2 = make(W.World(42), 0.4)
    r2.draw(screen, v)
    for _ in range(300):
        clk2.t += 0.1
        r2.draw(screen, v)
    assert r2.drift.items == []


def test_still_frame_at_low_wind_returns_false(screen):
    r, wx, clk = make(W.World(42), 0.2)
    v = view_of(r)
    r.draw(screen, v)
    clk.t += 0.1
    assert r.draw(screen, v) is False


def test_settled_leaf_redraws_only_on_a_fade_step(screen):
    r, wx, clk = make(W.World(42), 0.2)
    v = view_of(r)
    x = v[0] + 100
    gy = 2 * int(r.world.surface[x // 2])
    r.draw(screen, v)
    r.draw(screen, v)
    r.drift.items.append([float(x), gy - 1.0, "settled", 0, 0.0, clk.t])
    r.draw(screen, v)                      # first sight of it
    clk.t += 1.0
    assert r.draw(screen, v) is False
    clk.t += C.LEAF_STAY_S
    assert r.draw(screen, v) is True       # the first fade step
