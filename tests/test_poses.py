import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import sprites as S  # noqa: E402


@pytest.fixture(scope="module")
def pg():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


class FakeAnt:
    def __init__(self, normal, dir, kind="worker"):
        self.kind, self.normal, self.dir, self.frame = kind, normal, dir, 0
        self.winged = False


BASE = S.parse(S.WORKER_SIDE_FINE_TEXT[0])
NAMES = ("up", "fwd", "tap", "c1", "c2", "c3", "dip", "low", "low2", "gdown")


def test_pose_grids_shape_and_differ():
    assert set(S.WORKER_POSE_GRIDS) == set(NAMES)
    for name, g in S.WORKER_POSE_GRIDS.items():
        assert len(g) == 7 and all(len(r) == 14 for r in g), name
        assert g != BASE, name


def test_low_rests_on_the_floor():
    for name in ("low", "low2"):
        g = S.WORKER_POSE_GRIDS[name]
        assert all(c == "." for r in (0, 1) for c in g[r])
        assert any(c != "." for c in g[6])


def test_sprite_for_pose(pg):
    bank = S.SpriteBank()
    assert len(bank.worker_pose) == 10
    a = FakeAnt((0, -1), 0)
    assert bank.sprite_for(a) is bank.worker_side[0][((0, 1), 0)]
    assert bank.sprite_for(a, "up") is bank.worker_pose["up"][((0, 1), 0)]
    assert bank.sprite_for(a, "up", 4) is bank.worker_pose["up"][((0, 1), 4)]
    w = FakeAnt((1, 0), 6)
    assert bank.sprite_for(w, "tap") is bank.worker_pose["tap"][((-1, 0), 6)]
    assert bank.sprite_for(w, "tap", 4) is bank.worker_pose["tap"][((-1, 0), 6)]
    q = FakeAnt((0, -1), 0, kind="queen")
    assert bank.sprite_for(q, "up") is bank.sprite_for(q)
    back = FakeAnt((0, 0), 5)
    assert bank.sprite_for(back, "up") is bank.worker_top[0][5]
