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
    assert bank.wings_item.get_size() == (10, 3)


def test_place():
    assert S.place(7, 4, 100, 50, (0, -1)) == (97, 47)
    assert S.place(7, 4, 100, 50, (1, 0)) == (100, 48)
    assert S.place(7, 4, 100, 50, (-1, 0)) == (94, 48)
    assert S.place(7, 4, 100, 50, (0, 0)) == (97, 48)


def test_pellet_pos_and_bank():
    assert S.pellet_pos(11, 5, 0, 0, 0) == (11, 1)
    assert S.pellet_pos(5, 11, 0, 0, 6) == (1, -3)
    bank = S.SpriteBank()
    assert len(bank.pellet) == 3 and bank.pellet[1].get_size() == (3, 3)
    assert tuple(bank.pellet[2].get_at((0, 0)))[:3] == palette.WORLD["spoil"][2]


def test_fine_grids_rectangular():
    for texts in (S.QUEEN_E_FINE_TEXT, S.QUEEN_NE_FINE_TEXT, S.QUEEN_SIDE_FINE_TEXT,
                  S.QUEEN_WINGED_FINE_TEXT, S.WORKER_E_FINE_TEXT, S.WORKER_SIDE_FINE_TEXT):
        for t in texts:
            assert len({len(r) for r in S.parse(t)}) == 1
    qw = dims(S.parse(S.QUEEN_SIDE_FINE_TEXT[0]))[0]
    ww = dims(S.parse(S.WORKER_SIDE_FINE_TEXT[0]))[0]
    assert 1.4 <= qw / ww <= 1.8


def test_fine_bank_keys(pg):
    bank = S.SpriteBank()
    keys = set(S.side_views(S.parse(S.WORKER_SIDE_FINE_TEXT[0])))
    for f in (0, 1):
        for top in (bank.worker_top, bank.queen_top):
            assert len(top[f]) == 8
        for side in (bank.worker_side, bank.queen_side):
            assert set(side[f]) == keys
        assert len(bank.winged[0]) == 2 and len(bank.winged[1]) == 2


def test_wall_sprite_legs_on_wall_side(pg):
    bank = S.SpriteBank()
    leg = palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]["leg"]
    s = bank.worker_side[0][((1, 0), 6)]           # wall to the right
    w, h = s.get_size()
    assert h > w
    col = [tuple(s.get_at((w - 1, y)))[:3] for y in range(h)]
    assert leg in col
    s = bank.worker_side[0][((-1, 0), 6)]          # wall to the left
    assert leg in [tuple(s.get_at((0, y)))[:3] for y in range(h)]


class FakeAnt:
    def __init__(self, normal, dir, kind="worker"):
        self.kind, self.normal, self.dir, self.frame = kind, normal, dir, 0
        self.winged = False


def test_sprite_for_by_normal(pg):
    bank = S.SpriteBank()
    a = FakeAnt((0, -1), 0)
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    a.dir = 6                                        # straight up: keep east
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    a.dir = 3
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 4)]
    assert bank.sprite_for(FakeAnt((0, 1), 0)) is bank.worker_side[0][((0, -1), 0)]
    assert bank.sprite_for(FakeAnt((-1, 0), 2)) is bank.worker_side[0][((1, 0), 2)]
    assert bank.sprite_for(FakeAnt((1, 0), 7)) is bank.worker_side[0][((-1, 0), 6)]
    assert bank.sprite_for(FakeAnt((0, 0), 5)) is bank.worker_top[0][5]
    assert bank.sprite_for(FakeAnt((0, 0), 5, "queen")) is bank.queen_top[0][5]


def test_unknown_letter_raises(pg):
    with pytest.raises(KeyError):
        S.to_surface(S.parse("B X"), {"B": (1, 2, 3)})


def test_place_fine():
    assert S.place_fine(14, 7, 10, 20, (0, -1)) == (14, 35)   # bottom row 41 = 2y+1
    assert S.place_fine(7, 14, 10, 20, (-1, 0)) == (15, 34)   # right col 21 = 2x+1
    assert S.place_fine(7, 14, 10, 20, (1, 0)) == (20, 34)
    assert S.place_fine(14, 7, 10, 20, (0, 1)) == (14, 40)
    assert S.place_fine(14, 7, 10, 20, (0, 0)) == (14, 38)
