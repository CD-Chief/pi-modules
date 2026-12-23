import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import sprites as S  # noqa: E402


@pytest.fixture(scope="module")
def bank():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield S.SpriteBank()
    pygame.quit()


class FakeAnt:
    def __init__(self, kind="worker", normal=(0, -1), small=False):
        self.kind, self.normal, self.dir, self.frame = kind, normal, 0, 0
        self.winged = False
        self.small = small


QBASE = S.parse(S.QUEEN_SIDE_FINE_TEXT[0])
QNAMES = ("q_c1", "q_c2", "q_cdip", "q_sqz", "q_tip")


def test_queen_grids_shape_and_differ():
    assert set(S.QUEEN_POSE_GRIDS) == set(QNAMES)
    for g in S.QUEEN_POSE_GRIDS.values():
        assert len(g) == 8 and all(len(r) == 22 for r in g)
        assert g != QBASE


def test_queen_sprite_for_pose(bank):
    q = FakeAnt("queen")
    f = bank.facing(q)
    s = bank.sprite_for(q, "q_c1")
    assert s is bank.queen_pose["q_c1"][((0, 1), bank.facing(q))]
    assert s.get_size() == bank.sprite_for(q).get_size()
    assert s is not bank.sprite_for(q)
    assert f in (0, 4)


def test_pose_names_do_not_cross(bank):
    q, w = FakeAnt("queen"), FakeAnt("worker")
    assert bank.sprite_for(q, "up") is bank.sprite_for(q)
    assert bank.sprite_for(w, "q_c1") is bank.sprite_for(w)
    assert bank.sprite_for(w, "up") is bank.worker_pose["up"][((0, 1), bank.facing(w))]


def test_callow_differs_from_worker(bank):
    w = FakeAnt("worker")
    c = bank.callow_sprite(w, "base", 0)
    base = bank.worker_side[0][((0, 1), 0)]
    assert c.get_size() == base.get_size()
    assert pygame.image.tostring(c, "RGBA") != pygame.image.tostring(base, "RGBA")
    for name in ("base", "walk2", "up"):
        assert bank.callow_sprite(w, name, 4).get_size() == base.get_size()
        assert bank.callow_sprite(FakeAnt(small=True), name, 0).get_size() == (10, 6)
    assert bank.emerge_cocoon.get_size() == (9, 4)
    assert bank.emerge_case.get_size() == (9, 4)
