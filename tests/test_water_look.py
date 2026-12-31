"""Phase 17 block 1: how puddles, dew and a drinking ant look."""
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm import water as WA  # noqa: E402
from modules.antfarm.ants import Ant  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from modules.antfarm.sprites import dim  # noqa: E402
from modules.antfarm.world import World  # noqa: E402
from runner.sun import SkyClock  # noqa: E402

SIZE = (800, 480)


@pytest.fixture(scope="module")
def screen():
    pygame.display.init()
    yield pygame.display.set_mode(SIZE)
    pygame.display.quit()


def make(season=None):
    from datetime import datetime, timezone
    world = World(42)
    col = Colony(world, random.Random(42))
    clock = SkyClock(at=datetime(2026, 6, 21, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    r = Renderer(world, palette.WORLD, sky, col, mono=lambda: 0.0, season=season)
    return r, col


def look(col, wet=0.0, dew=0.0):
    col.wx["wet"], col.wx["dew"] = wet, dew
    col.water_wait = 0.0
    WA.step(col, 1.0)


def view_of(r, pool):
    cx = pool[0] + pool[1]
    sy = 2 * int(r.world.surface[pool[0]])
    return (max(0, min(C.GRID_W * 2 - SIZE[0], cx - 400)), max(0, sy - 240), *SIZE, 1)


def frame(r, screen, view):
    r.drawn_view = None
    r.draw(screen, view)
    return screen.copy()


def water_px(r, shot, pool, view):
    """How many pixels of the water body show in the rows around a dip."""
    body = dim(palette.WATER["body"], r.light)
    y = 2 * int(r.world.surface[pool[0]]) - view[1]
    return sum(1 for x in range(2 * pool[0] - view[0], 2 * pool[1] + 2 - view[0])
               for dy in range(-2, 3) if 0 <= x < SIZE[0] and shot.get_at((x, y + dy))[:3] == body)


def test_puddle_shows_shrinks_and_dries(screen):
    r, col = make()
    look(col, wet=1.0)
    pool = col.puddles[0]
    view = view_of(r, pool)
    look(col, wet=0.0)
    dry = frame(r, screen, view)
    assert water_px(r, dry, pool, view) == 0
    look(col, wet=1.0)
    full = water_px(r, frame(r, screen, view), pool, view)
    look(col, wet=0.5)
    low = water_px(r, frame(r, screen, view), pool, view)
    assert full > low > 0
    look(col, wet=0.0)
    after = frame(r, screen, view)
    assert pygame.image.tostring(after, "RGB") == pygame.image.tostring(dry, "RGB")


def test_no_puddle_in_winter_look(screen):
    r, col = make(season="winter")
    look(col, wet=1.0)
    pool = col.puddles[0]
    view = view_of(r, pool)
    assert water_px(r, frame(r, screen, view), pool, view) == 0


def count(surface, rgb):
    target = surface.map_rgb(rgb)
    px = pygame.surfarray.pixels2d(surface)
    n = int((px == target).sum())
    del px
    return n


def test_dew_only_on_shown_plants(screen, monkeypatch):
    r, col = make()
    r.flora_span = (0, C.GRID_W * 2)
    look(col, dew=1.0)
    r.cur_view = (0, 0, C.GRID_W * 2, 480)
    r._paint_flora()
    drop = dim(palette.WATER["dew"], r.light)
    assert count(r.flora, drop) > 0 and r.dew_painted == C.DEW_STEPS
    monkeypatch.setattr("modules.antfarm.plants.shown", lambda *a: False)
    r._paint_flora()
    assert count(r.flora, drop) == 0


def test_drinking_ant_has_a_drop_and_repaints_nothing(screen, monkeypatch):
    r, col = make()
    look(col, wet=1.0)
    x = col.puddles[0][0]
    a = Ant("worker", x, int(r.world.surface[x]) - 1, 0, C.WORKER_SPEED, random.Random(1),
            r.world)
    a.role = "forage"
    col.workers.append(a)
    view = view_of(r, col.puddles[0])
    frame(r, screen, view)
    assert r.bank.drop(a, r.light) is None
    calls = []
    monkeypatch.setattr(r, "_compose_big", lambda *a: calls.append("big"))
    monkeypatch.setattr(r, "_paint_flora", lambda *a: calls.append("flora"))
    a.sip = 5.0
    col.version += 1
    r.draw(screen, view)
    drop = r.bank.drop(a, r.light)
    assert drop is not None and any(s is drop for s, _ in r.blit_list)
    assert calls == []


def test_water_flag_makes_no_sway_frames(screen, monkeypatch):
    r, col = make()
    wx = type("Wx", (), {"wind": 1.0})()
    monkeypatch.setattr(r.sky, "weather", wx)
    monkeypatch.setattr(r.sky, "water", True)
    assert r._sway_update() is False and all(f is None for f in r.sway)
    monkeypatch.setattr(r.sky, "water", False)
    r.flora_span = (0, C.GRID_W * 2)
    r.cur_view = (0, 0, C.GRID_W * 2, 480)
    r._paint_flora()
    r._sway_update()
    assert any(f is not None for f in r.sway)
