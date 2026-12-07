import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import palette  # noqa: E402
from modules.antfarm import sprites as S  # noqa: E402
from modules.antfarm.config import COLORKEY  # noqa: E402


def dims(g):
    return len(g[0]), len(g)


def test_grids_rectangular_and_sizes():
    groups = {
        "we": (S.WORKER_E_TEXT, (7, 4)), "wn": (S.WORKER_NE_TEXT, (6, 6)),
        "qe": (S.QUEEN_E_TEXT, (11, 5)), "qn": (S.QUEEN_NE_TEXT, (8, 8)),
    }
    for texts, size in groups.values():
        for t in texts:
            g = S.parse(t)
            assert len({len(r) for r in g}) == 1
            assert dims(g) == size
    for f in (0, 1):
        g = S.winged(f)
        assert len({len(r) for r in g}) == 1
        assert dims(g) == (11, 7)
    assert dims(S.parse(S.WINGS_ITEM_TEXT)) == (6, 2)


def test_eight():
    e = S.parse(S.WORKER_E_TEXT[0])
    ne = S.parse(S.WORKER_NE_TEXT[0])
    d = S.eight(e, ne)
    assert len(d) == 8
    assert d[4] == S.flip_x(e)
    assert d[6] == S.rot_ccw(e)
    assert dims(d[6]) == (4, 7)
    assert d[2] == S.rot_cw(e)
    assert S.rot_cw(S.rot_ccw(e)) == e


@pytest.fixture
def pg():
    pygame.init()
    pygame.display.set_mode((10, 10))
    yield
    pygame.quit()


def test_surfaces(pg):
    bank = S.SpriteBank()
    s = bank.worker[0][0]
    assert s.get_size() == (7, 4)
    assert tuple(s.get_at((0, 2)))[:3] == palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]["body"]
    assert tuple(s.get_at((0, 0)))[:3] == COLORKEY
    assert S.winged(1)[0][8] == "W"
    assert S.winged(0)[0][8] != "W"
    assert bank.wings_item.get_size() == (6, 2)


def test_place():
    assert S.place(7, 4, 100, 50, (0, -1)) == (97, 47)
    assert S.place(7, 4, 100, 50, (1, 0)) == (100, 48)
    assert S.place(7, 4, 100, 50, (-1, 0)) == (94, 48)
    assert S.place(7, 4, 100, 50, (0, 0)) == (97, 48)


def test_pellet_pos_and_bank():
    assert S.pellet_pos(11, 5, 0, 0, 0) == (10, 1)
    assert S.pellet_pos(5, 11, 0, 0, 6) == (1, -2)
    bank = S.SpriteBank()
    assert len(bank.pellet) == 3 and bank.pellet[1].get_size() == (2, 2)
    assert tuple(bank.pellet[2].get_at((0, 0)))[:3] == palette.WORLD["spoil"][2]
