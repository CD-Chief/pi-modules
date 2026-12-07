import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import AntFarm  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


def make(path, **kw):
    s = {"seed": 3, "save_path": path, "sky_at": "2026-12-07T12:00"}
    s.update(kw)
    m = AntFarm(s)
    m.start()
    return m


def test_resume(tmp_path, screen):
    p = str(tmp_path / "antfarm" / "save.json")
    a = make(p)
    for _ in range(4000):
        a.update(0.5)
    a.save()
    b = make(p, seed=99)
    assert b.resumed and b.seed == 3
    assert b.sim_time == a.sim_time
    qa, qb = a.colony.queen, b.colony.queen
    assert (qa.phase, qa.x, qa.y, qa.task) == (qb.phase, qb.x, qb.y, qb.task)
    assert a.sky.stars == b.sky.stars
    assert a.colony.nest.dug == b.colony.nest.dug
    assert (a.world.cells == b.world.cells).all()
    assert (a.world.shade == b.world.shade).all()
    assert a.world.surface == b.world.surface
    assert bytes(a.world.walk) == bytes(b.world.walk)
    c = make(p, seed=99, new_world=True)
    assert not c.resumed and c.sim_time == 0 and c.seed == 99
    for _ in range(10):
        b.update(0.5)
    b.draw(screen)


def test_garbage(tmp_path, screen):
    p = tmp_path / "antfarm" / "save.json"
    p.parent.mkdir()
    p.write_text("garbage")
    m = make(str(p), seed=5)
    assert not m.resumed and m.seed == 5
    assert (tmp_path / "antfarm" / "save.bad.json").exists()


def test_no_save_path(tmp_path, screen):
    m = make(None)
    m.update(0.5)
    m.save()
    assert list(tmp_path.iterdir()) == []


def test_stats_keys(tmp_path, screen):
    m = make(str(tmp_path / "s.json"))
    m.save()
    st = m.stats()
    for k in ("grains", "nav_cache", "saves", "save_ms", "save_kb"):
        assert k in st
    assert st["saves"] == 1 and st["save_kb"] > 0
