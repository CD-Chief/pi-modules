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


@pytest.mark.parametrize("speed", (20.0, 25.0, 30.0, 32.0))
@pytest.mark.parametrize("direction", (1, -1))
def test_legs_over_a_wide_mouth(speed, direction):
    """A 12 cell mouth: no leg trails behind over it, the feet land on its rims."""
    k = C.SPIDER_LOOK
    mouth = (188, 188 + C.MOUTH_W_MAX * C.SCALE)

    def ground(x):
        return None if mouth[0] <= x < mouth[1] else 100

    prev = {}
    for g in walk(ground, direction, n=int(200 / speed / DT), speed=speed):
        for i, f in enumerate(g.feet):
            hip = g.x + g.dir * k["hips"][i % 4]
            assert math.hypot(f[0] - hip, f[1] - (g.y - k["ride"])) <= 1.15 * (k["thigh"] + k["shin"])
        now = planted(g)
        assert len(now) >= 4
        for i, f in now.items():
            assert ground(f[0]) is not None
            assert i not in prev or f == prev[i]
        prev = now


@pytest.mark.parametrize("direction", (1, -1))
def test_standing_over_a_wide_mouth_rests(direction):
    def ground(x):
        return None if 188 <= x < 212 else 100

    for stop in range(170, 232, 6):
        g = G.Gait(C.SPIDER_LOOK, ground, stop - 60.0 * direction, direction)
        for n in range(30):
            g.step(stop - 60.0 * direction + 2.0 * direction * (n + 1), direction, DT)
        keys = []
        for _ in range(150):
            g.step(g.x, direction, DT)
            keys.append(g.key())
        assert len(set(keys[90:])) == 1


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


class Still:
    """A still scene with a standing spider and a clock the test moves."""

    def __init__(self, seed=42):
        import random
        from datetime import datetime, timezone

        import pygame

        from modules.antfarm import palette
        from modules.antfarm import spider as SP
        from modules.antfarm.colony import Colony
        from modules.antfarm.render import Renderer
        from modules.antfarm.sky import Sky
        from runner.sun import SkyClock

        pygame.init()
        self.screen = pygame.display.set_mode((800, 480))
        self.t = 0.0
        w = W.World(seed)
        self.col = Colony(w, random.Random(seed))
        sky = Sky(1, (51.48, 0.0), SkyClock(at=datetime(2026, 6, 21, 12, tzinfo=timezone.utc),
                                            speed=1e-9), mono=lambda: 0.0)
        sky.set_weather(0)
        self.r = Renderer(w, palette.WORLD, sky, self.col, mono=lambda: self.t)
        x = C.GRID_W // 2
        self.s = SP.Spider(float(x), 1)
        self.s.x, self.s.y = x, int(w.surface[x]) - 1
        self.view = (2 * x - 200, 2 * self.s.y - 120, 400, 240, 1)

    def draw(self):
        self.t += DT
        return self.r.draw(self.screen, self.view)

    def pixels(self):
        """Screen places with the colour of a near or far leg."""
        import pygame

        from modules.antfarm import palette
        from modules.antfarm.sprites import dim

        a = pygame.surfarray.array3d(self.screen)
        hit = False
        for n in ("leg", "far", "b"):
            hit = hit | (a == dim(palette.SPIDER[n], self.r.light)).all(axis=2)
        return hit.nonzero()


def test_drawn_without_rebuilding_blits():
    st = Still()
    st.draw()
    assert not st.pixels()[0].size
    calls = []
    build = st.r._build_blits
    st.r._build_blits = lambda: (calls.append(1), build())
    st.col.spider = st.s
    assert st.draw()
    assert st.pixels()[0].size > 50 and not calls


def test_out_of_view_draws_nothing():
    st = Still()
    st.draw()
    st.col.spider = st.s
    st.s.fx += 600
    assert not st.draw()
    assert not st.pixels()[0].size and st.r.gait is None


def test_standing_stops_redrawing():
    st = Still()
    st.col.spider = st.s
    for _ in range(90):
        st.draw()
    assert not st.draw()
    st.col.spider = None
    assert st.draw()          # one more frame to wipe it


def test_drawn_spot_follows():
    st = Still()
    st.col.spider = st.s
    st.draw()
    x0 = st.pixels()[0].mean()
    for _ in range(30):
        st.s.fx += 1.0
        st.draw()
    for _ in range(30):
        st.draw()
    assert abs(st.r.gait.x - 2 * st.s.fx) < 1
    assert 45 < st.pixels()[0].mean() - x0 < 75


def legs_ok(g):
    k = C.SPIDER_LOOK
    for i, f in enumerate(g.feet):
        hip = g.x + g.dir * k["hips"][i % 4]
        assert math.hypot(f[0] - hip, f[1] - (g.y - k["ride"])) <= 1.15 * (k["thigh"] + k["shin"])


def hole24(x):
    return None if 188 <= x < 212 else 100


@pytest.mark.parametrize("ground", (flat, mound, hole24))
@pytest.mark.parametrize("direction", (1, -1))
@pytest.mark.parametrize("start", (170, 190, 200, 215))
def test_leap_keeps_legs_and_lands(ground, direction, start):
    x0, x1 = start - 8.0 * direction, start + 8.0 * direction
    g = G.Gait(C.SPIDER_LOOK, ground, x0, direction)
    for n in range(1, 6):
        g.leap(x0 + (x1 - x0) * n / 5, direction, n / 5)
        legs_ok(g)
    assert all(ground(f[0]) is not None and f[1] == ground(f[0]) for f in g.feet)
    assert not any(g.swing)


@pytest.mark.parametrize("ground", (flat, mound, hole24))
@pytest.mark.parametrize("direction", (1, -1))
def test_turn_then_flight(ground, direction):
    x = 200.0
    g = G.Gait(C.SPIDER_LOOK, ground, x, direction)
    for _ in range(int(C.SPIDER_TURN_S / DT)):
        g.step(x, -direction, DT)
        legs_ok(g)
    for _ in range(40):
        x -= direction * C.SPIDER_FLEE_SPEED * C.SCALE * DT
        g.step(x, -direction, DT)
        legs_ok(g)


def test_leap_skipped_by_a_fast_clock_lands():
    st = Still()
    st.col.spider = st.s
    st.draw()
    st.s.state, st.s.frac = "leap", 0.5
    st.draw()
    st.s.state = "eat"
    st.s.fx += 20
    st.draw()
    g = st.r.gait
    assert abs(g.x - 2 * st.s.fx) < 1 and not any(g.swing)
    ground = G.surface_ground(st.col.world)
    assert all(f[1] == ground(f[0]) for f in g.feet)


def test_meal_changes_the_picture():
    st = Still()
    st.col.spider = st.s
    for _ in range(90):
        st.draw()
    import pygame
    before = pygame.surfarray.array3d(st.screen)
    calls = []
    build = st.r._build_blits
    st.r._build_blits = lambda: (calls.append(1), build())
    st.s.meal = {"small": False}
    assert st.draw() and not calls
    assert (pygame.surfarray.array3d(st.screen) != before).any()
