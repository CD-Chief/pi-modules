"""Phase 17 block 2: how the water in a flooded room looks."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from datetime import datetime, timezone  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import flood as FO  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from modules.antfarm.sprites import dim  # noqa: E402
from runner.sun import SkyClock  # noqa: E402

from test_flood import DEEP, G, scene  # noqa: E402

SIZE = (800, 480)
VIEW = (60, 2 * G - 150, 800, 480, 1)


@pytest.fixture(scope="module")
def screen():
    pygame.display.init()
    yield pygame.display.set_mode(SIZE)
    pygame.display.quit()


def make():
    col = scene(workers=0)
    clock = SkyClock(at=datetime(2026, 6, 21, 12, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=lambda: 0.0)
    return Renderer(col.world, palette.WORLD, sky, col, mono=lambda: 0.0), col


def wet(col, level):
    col.flood_cells = frozenset(FO.levels(col, DEEP)[level - 1]) if level else frozenset()
    col.flood_rev += 1
    col.version += 1


def frame(r, screen):
    r.draw(screen, VIEW)
    return screen.copy()


def changed(a, b):
    return {(x, y) for x in range(SIZE[0]) for y in range(SIZE[1]) if a.get_at((x, y)) != b.get_at((x, y))}


def box_px(cells):
    return {(2 * x + dx - VIEW[0], 2 * y + dy - VIEW[1])
            for x, y in cells for dx in (0, 1) for dy in (0, 1)}


def test_water_on_wet_cells_only_with_a_light_line(screen):
    r, col = make()
    dry = frame(r, screen)
    wet(col, 2)
    shot = frame(r, screen)
    px = changed(dry, shot)
    assert px and px <= box_px(col.flood_cells)
    body, top = dim(palette.WATER["body"], r.light), dim(palette.WATER["top"], r.light)
    top_y = min(y for _, y in col.flood_cells)
    x = next(x for x, y in col.flood_cells if y == top_y)
    assert shot.get_at((2 * x - VIEW[0], 2 * top_y - VIEW[1]))[:3] == top
    assert shot.get_at((2 * x - VIEW[0], 2 * top_y + 1 - VIEW[1]))[:3] == body
    assert shot.get_at((2 * x - VIEW[0], 2 * top_y + 2 - VIEW[1]))[:3] == body


def test_a_new_level_composes_once_and_a_walking_ant_does_not(screen, monkeypatch):
    r, col = make()
    wet(col, 1)
    frame(r, screen)
    calls = []
    real = r._compose_big
    monkeypatch.setattr(r, "_compose_big", lambda rect: calls.append(1) or real(rect))
    wet(col, 2)
    r.draw(screen, VIEW)
    r.draw(screen, VIEW)
    assert len(calls) == 1
    col.version += 1
    r.draw(screen, VIEW)
    assert len(calls) == 1


def test_without_a_flood_the_frame_is_as_before(screen):
    r, col = make()
    dry = frame(r, screen)
    wet(col, 3)
    frame(r, screen)
    wet(col, 0)
    assert not changed(dry, frame(r, screen))
