"""The spider's gait and drawing (phase 16 block 1)."""
import math

import pytest

from modules.antfarm import config as C
from modules.antfarm import gait as G
from modules.antfarm import world as W

DT = 1.0 / 15
HOLE = (200, 208)


def flat(x):
    return 100


def mound(x):
    return int(100 - 10 * math.exp(-((x - 200) / 20) ** 2)) // 2 * 2


def holed(x):
    return None if HOLE[0] <= x < HOLE[1] else 100


def walk(ground, direction, n=200, speed=30.0):
    """Yields the gait after each step of a walk across x 100 to 300."""
    x = 100.0 if direction > 0 else 300.0
    g = G.Gait(C.SPIDER_LOOK, ground, x, direction)
    for _ in range(n):
        x += direction * speed * DT
        g.step(x, direction, DT)
        yield g


def planted(g):
    return {i: f for i, (f, s) in enumerate(zip(g.feet, g.swing)) if s is None}


@pytest.mark.parametrize("ground", (flat, mound, holed))
@pytest.mark.parametrize("direction", (1, -1))
def test_planted_feet_stay(ground, direction):
    prev = {}
    for g in walk(ground, direction):
        now = planted(g)
        assert len(now) >= 4
        for i, f in now.items():
            if i in prev:
                assert f == prev[i]
            assert ground(f[0]) is not None
        prev = now


@pytest.mark.parametrize("direction", (1, -1))
def test_standing_comes_to_rest(direction):
    g = None
    for g in walk(mound, direction, n=45):
        pass
    for turn in (direction, -direction):
        keys = []
        for _ in range(150):
            g.step(g.x, turn, DT)
            keys.append(g.key())
        assert len(set(keys[90:])) == 1


def test_knee():
    a, b = C.SPIDER_LOOK["thigh"], C.SPIDER_LOOK["shin"]
    for fx, fy in ((20, 6), (-20, 6), (8, 10), (-4, 12), (25, 0)):
        kx, ky = G.knee(0.0, 0.0, fx, fy, a, b)
        assert abs(math.hypot(kx, ky) - a) < 0.1
        assert abs(math.hypot(fx - kx, fy - ky) - b) < 0.1
        along = (kx * fx + ky * fy) / (fx * fx + fy * fy)
        assert ky < fy * along              # above the line from hip to foot


def test_surface_ground():
    w = W.World(42)
    ground = G.surface_ground(w)
    x = 100
    y = int(w.surface[x])
    assert ground(2 * x) == ground(2 * x + 1) == 2 * y
    w.dig(x, y)
    assert ground(2 * x) is None
    assert ground(-30) == 2 * int(w.surface[0])
    assert ground(2 * C.GRID_W + 30) == 2 * int(w.surface[C.GRID_W - 1])
