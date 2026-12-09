import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import AntFarm  # noqa: E402
from modules.antfarm import state  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def make(path):
    m = AntFarm({"seed": 3, "save_path": path, "sky_at": "2026-12-07T12:00"})
    m.start()
    return m


def lagging_save(tmp_path, summary=False):
    p = str(tmp_path / "antfarm" / "save.json")
    a = make(p)
    for _ in range(40):
        a.update(0.5)
    a.colony.start_t = 0.0
    a.colony.t = 1000.0
    a.sim_time = 101000.0
    if summary:
        a.summary = a.colony.summary()
        a.end_left = 10.0
    a.save()
    return p


def test_resume_realigns(tmp_path, screen):
    p = lagging_save(tmp_path)
    m = make(p)
    assert m.resumed
    col = m.colony
    assert abs(col.start_t + col.t - m.sim_time) <= 1.0
    col.events.t = col.start_t + col.t
    col.events.emit("lay", 100, 150)
    m._direct()
    assert m.director.kind != "wide"
    assert m.director.shots > 0


def test_end_card_not_realigned(tmp_path, screen):
    p = lagging_save(tmp_path, summary=True)
    m = make(p)
    assert m.resumed and m.summary is not None
    assert m.colony.start_t == 0.0
