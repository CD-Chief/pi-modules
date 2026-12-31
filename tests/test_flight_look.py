"""The look of the flight day (phase 15 block 1)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import sprites as S  # noqa: E402
from modules.antfarm.ants import DX, DY  # noqa: E402


@pytest.fixture(scope="module")
def bank():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield S.SpriteBank()
    pygame.quit()


class FakeAnt:
    def __init__(self, kind, normal=(0, -1), d=0, frame=0):
        self.kind, self.normal, self.dir, self.frame = kind, normal, d, frame
        self.small = False
        self.hface, self.vface = 1, -1
        self.side, self.winged, self.wing_frame = 1, False, 0
        self.age = 0.0


def pixels(s):
    return pygame.image.tostring(s, "RGBA")


def test_sizes_and_mirror(bank):
    for kind, width in (("gyne", 22), ("male", 18)):
        a = bank.flyer(kind, False, 0)
        assert a.get_width() == width + S.FLYER_PAD
        b = bank.flyer(kind, True, 0)
        assert pixels(pygame.transform.flip(a, True, False)) == pixels(b)
        assert bank.flyer(kind, False, 0) is a


def test_the_beats_differ(bank):
    for kind in S.WINGED_KINDS:
        got = [pixels(bank.flyer(kind, False, b)) for b in range(4)]
        assert got[0] != got[1] and got[1] != got[2] and len(set(got)) >= 3


@pytest.mark.parametrize("kind", S.WINGED_KINDS)
def test_every_normal_and_direction_has_a_sprite(bank, kind):
    for normal in ((0, -1), (1, 0), (-1, 0), (0, 1), (0, 0)):
        for d in range(8):
            for frame in (0, 1):
                s = bank.sprite_for(FakeAnt(kind, normal, d, frame), pose="up")
                assert s.get_width() > 0 and (DX[d], DY[d]) != (0, 0)
    assert bank.climb_sprite(FakeAnt(kind), True).get_height() >= 17


def test_the_top_view_shows_wings(bank):
    for kind in S.WINGED_KINDS:
        top = bank.sprite_for(FakeAnt(kind, (0, 0)))
        wing = bank.winged_text[kind][1]["W"]
        w, h = top.get_size()
        assert any(tuple(top.get_at((x, y)))[:3] == tuple(wing) for x in range(w)
                   for y in range(h))


def test_the_founding_queen_is_as_before(bank):
    q = FakeAnt("queen")
    q.winged = True
    assert bank.sprite_for(q) is bank.winged[0][0]
    q.winged = False
    assert bank.sprite_for(q) is bank.queen_side[0][((0, 1), 0)]
