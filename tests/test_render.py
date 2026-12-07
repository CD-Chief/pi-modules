import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def px(screen, gx, gy):
    return tuple(screen.get_at((gx * C.SCALE, gy * C.SCALE)))[:3]


def test_size_and_blocks(screen):
    r = Renderer(W.World(1), palette.WORLD)
    r.draw(screen)
    assert screen.get_size() == (800, 480)
    arr = pygame.surfarray.array3d(screen)
    blocks = arr.reshape(C.GRID_W, 2, C.GRID_H, 2, 3)
    assert (blocks == blocks[:, :1, :, :1, :]).all()


def test_air_is_sky(screen):
    w = W.World(1)
    r = Renderer(w, palette.WORLD)
    r.draw(screen)
    assert px(screen, 0, 0) == palette.WORLD["sky"]


def test_dug_cell_is_tunnel(screen):
    w = W.World(1)
    r = Renderer(w, palette.WORLD)
    r.draw(screen)
    ys, xs = np.where(w.cells == W.DIRT)
    x, y = int(xs[0]), int(ys[0])
    w.dig(x, y)
    r.draw(screen)
    assert px(screen, x, y) == palette.WORLD["tunnel"]
    assert not w.dirty
