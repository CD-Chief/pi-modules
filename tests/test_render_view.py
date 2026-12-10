"""The renderer composes only the camera's view of the 1200x360 world (phase 8 block 1)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import random  # noqa: E402

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.ants import Ant  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from modules.antfarm.render import Rain, Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402

S = C.SCALE
FW, FH = C.GRID_W * S, C.GRID_H * S


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def make(world, colony=None, hour=12):
    from datetime import datetime, timezone
    clock = SkyClock(at=datetime(2026, 12, 7, hour, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    sky.set_weather(0)
    return Renderer(world, palette.WORLD, sky, colony)


def view(x, y, z=1):
    from modules.antfarm.camera import view_size
    w, h = view_size(z)
    return (x, y, w, h, z)


def test_grid_is_three_screens_wide():
    assert (C.GRID_W, C.GRID_H) == (1200, 360)
    assert FW == 2400 and FH == 720


def test_two_views_show_their_part_of_the_world(screen):
    w = W.World(1)
    r = make(w)
    # a deep dug cell in the left third and another in the right third
    y = int(w.surface[100]) + 40
    for x in (100, 1000):
        for yy in range(y, y + 5):
            for xx in range(x, x + 5):
                w.dig(xx, yy)
    r.draw(screen, view(0, 2 * y - 100))
    left = tuple(screen.get_at((2 * 102, 100 + 4)))[:3]
    assert left == palette.WORLD["tunnel"]
    r.draw(screen, view(FW - 800, 2 * y - 100))
    right = tuple(screen.get_at((2 * 1002 - (FW - 800), 100 + 4)))[:3]
    assert right == palette.WORLD["tunnel"]
    r.draw(screen, view(800, 2 * y - 100))        # cells 400 to 800: neither tunnel
    cols = {tuple(screen.get_at((px, 104)))[:3] for px in range(0, 800, 7)}
    assert palette.WORLD["tunnel"] not in cols


def test_sky_part_of_the_view(screen):
    r = make(W.World(1))
    r.draw(screen, view(600, 0))
    top = palette.SKY["day"][0]
    assert tuple(screen.get_at((5, 0)))[:3] == top
    assert tuple(screen.get_at((795, 0)))[:3] == top


def test_only_sprites_in_the_view_are_blitted(screen):
    w = W.World(1)
    col = Colony(w, random.Random(1))
    col.queen.x, col.queen.y = 5, 130
    for x in (100, 700, 1100):
        a = Ant("worker", x, w.surface[x] - 1, 0, 6.0, random.Random(x), w)
        a.role = "test"
        col.workers.append(a)
    r = make(w, colony=col)

    class Spy(pygame.Surface):
        counts = []

        def blits(self, seq, doreturn=True):
            Spy.counts.append(len(list(seq)))
            return None

    spy = Spy((800, 480))
    r.draw(spy, view(0, 2 * w.surface[100] - 200))
    assert Spy.counts
    total = len(r.blit_list)
    assert 0 < Spy.counts[-1] < total
    vx, vy, vw, vh = 0, 2 * w.surface[100] - 200, 800, 480
    inside = sum(1 for sp, (x, y) in r.blit_list
                 if x < vx + vw and y < vy + vh and x + sp.get_width() > vx
                 and y + sp.get_height() > vy)
    assert Spy.counts[-1] == inside


def test_rain_lands_on_the_surface_under_it():
    w = W.World(1)
    rain = Rain(3, mono=lambda: 0.0)
    t = [0.0]
    rain.mono = lambda: t[0]
    vx, vy = 900, 200
    rect = (vx, vy, 800, 480)
    rain.step(w, 1.0, 0.0, rect)
    for _ in range(80):
        t[0] += 0.1
        rain.step(w, 1.0, 0.0, rect)
        for x, y in rain.drops[:rain.active]:
            assert vy + y + C.RAIN_DROP[1] <= w.surface[(vx + int(x)) // S] * S + 400 * 0.1 + 4
    # a drop that reached the ground was moved back above the view
    assert any(y < 0 for _, y in rain.drops[:rain.active])


def test_rain_count_follows_the_view_area():
    w = W.World(1)
    rain = Rain(3, mono=lambda: 0.0)
    rain.step(w, 1.0, 0.0, (0, 0, 800, 480))
    whole = rain.active
    rain.step(w, 1.0, 0.0, (0, 0, 400, 240))
    assert whole == C.RAIN_DROPS_MAX and rain.active == round(whole / 4)


def full_colours(r):
    from modules.antfarm.render import paint
    return paint(r.lut, r.mat2, r.shade2, r.fac2)


def test_lazy_recolour_equals_full_recolour_after_a_pan(screen):
    w = W.World(2)
    r = make(w)
    r.draw(screen, view(0, 200))
    assert r.set_tone(0.5, 0.25)           # light and wet change: only the view repaints
    r.draw(screen, view(0, 200))
    assert r.stale.any()
    n_view = r.recolour_tiles
    r.draw(screen, view(FW - 800, 200))    # pan to the far side: stale tiles repaint
    r.draw(screen, view(FW // 2 - 400, 100))
    r.draw(screen, view(0, FH - 480))
    r.draw(screen, view(FW - 800, FH - 480))
    r.draw(screen, view(800, 0))
    assert r.recolour_tiles > n_view
    for sx in range(0, FW, 800):           # visit the rest of the world
        for sy in (0, FH - 480):
            r.draw(screen, view(sx, sy))
    assert not r.stale.any()
    want = full_colours(r)
    got = pygame.surfarray.array3d(r.base).transpose(1, 0, 2)
    assert np.array_equal(got, want)


def test_unchanged_view_draws_nothing(screen):
    r = make(W.World(3))
    v = view(600, 100)
    assert r.draw(screen, v) is True
    snap = pygame.image.tostring(screen, "RGB")
    assert r.draw(screen, v) is False
    assert pygame.image.tostring(screen, "RGB") == snap
    assert r.draw(screen, view(602, 100)) is True


def test_zoom2_view_is_scaled_part_of_zoom1(screen):
    r = make(W.World(3))
    r.draw(screen, view(1000, 300, 2))
    assert tuple(screen.get_at((0, 0))) == tuple(screen.get_at((1, 1)))
    assert tuple(screen.get_at((2, 2))) == tuple(screen.get_at((3, 3)))


def test_default_view_is_the_frame_centre(screen):
    r1 = make(W.World(3))
    r1.draw(screen)
    a = pygame.image.tostring(screen, "RGB")
    r2 = make(W.World(3))
    r2.draw(screen, ((FW - 800) // 2, (FH - 480) // 2, 800, 480, 1))
    assert pygame.image.tostring(screen, "RGB") == a


def test_food_blits_follow_the_view(screen):
    """Food blits are built only for the view plus FOOD_MARGIN, and rebuilt on a pan."""
    from modules.antfarm.render import FOOD_MARGIN
    w = W.World(1)
    col = Colony(w, random.Random(1))
    col.queen.x, col.queen.y = 5, 130
    col.foods = [{"kind": "seed", "x": x, "y": w.surface[x] - 1, "left": 1, "t": 0.0}
                 for x in (100, 600, 1100)]
    r = make(w, colony=col)

    def food_xs():
        return sorted(it["x"] for it in col.foods
                      if any(sp is r.bank.food_sprite(it, r.light) and abs(px - 2 * it["x"]) < 8
                             for sp, (px, py) in r.blit_list))

    y = 2 * w.surface[100] - 200
    r.draw(screen, view(0, y))
    assert r.food_span == (-FOOD_MARGIN, 800 + FOOD_MARGIN)
    assert food_xs() == [100]
    r.draw(screen, view(FW - 800, y))                     # pan: no ant moved
    assert food_xs() == [1100]
    assert r.food_span[0] <= FW - 800 and r.food_span[1] >= FW
