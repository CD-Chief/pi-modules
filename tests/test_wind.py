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


def test_stream_apart_from_random_module(screen):
    w = W.World(42)
    random.seed(11)
    want = random.random()
    random.seed(11)
    d, clk = make_drift(w)
    run(d, clk, w, 1.0, 20)
    assert random.random() == want
