import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

import json  # noqa: E402
import random  # noqa: E402

from modules.antfarm import AntFarm  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import state  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from tests.test_founding import check_end_state  # noqa: E402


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
    for k in ("grains", "nav_cache", "saves", "save_ms", "save_kb", "nurses", "diggers",
              "foragers", "idle", "food", "finds", "opened", "deaths_age",
              "deaths_hunger", "cleaners", "refuse_in", "midden", "hunger", "rooms",
              "room_cells", "room_need", "room_work", "room_fails", "pupae_moved", "crowd", "room_grow", "colony_n",
              "queen_age_d", "queen_life_d", "peak", "ended", "end_left", "dead_eggs",
              "dead_larvae", "dead_pupae", "food_back", "larva_hunger", "food_items",
              "food_loads", "food_spawned", "food_expired"):
        assert k in st
    assert st["saves"] == 1 and st["save_kb"] > 0


def test_straight_nest_save_still_finishes(monkeypatch):
    """A save from before the slanting shaft keeps its straight plan."""
    monkeypatch.setattr(C, "SHAFT_SLANT", 0)
    w = W.World(4)
    col = Colony(w, random.Random(4))
    t = 0
    while col.queen.phase != "digging":
        col.update(0.5)
        t += 1
    old = json.loads(json.dumps(state.snapshot(w, col, t * 0.5)))
    monkeypatch.setattr(C, "SHAFT_SLANT", 2)
    w, col, _ = state.restore(old)
    n = col.nest
    assert all(n.x0 <= x <= n.x1 for x, _ in n.shaft)
    q = col.queen
    rested = False
    while t < 9600:
        col.update(0.5)
        t += 1
        assert not w.is_solid(q.x, q.y)
        if q.phase == "sealed" and q.task == "rest":
            rested = True
            break
    assert rested
    check_end_state(w, col)


def test_resume_during_card(tmp_path, screen, monkeypatch):
    monkeypatch.setattr(C, "QUEEN_LIFE_D", (0.02, 0.02))
    monkeypatch.setattr(C, "END_S", 120.0)
    p = str(tmp_path / "antfarm" / "save.json")
    a = make(p)
    while a.summary is None:
        a.update(0.5)
    for _ in range(20):
        a.update(0.5)
    a.save()
    b = make(p)
    assert b.resumed and b.summary == a.summary and b.end_left == a.end_left
    st = b.stats()
    assert st["ended"] == 1 and st["end_left"] == round(a.end_left, 1)
    assert st["colony_n"] == 1
    b.draw(screen)
    assert b.renderer.card is not None
    while a.summary is not None:
        a.update(0.5)
        b.update(0.5)
    assert b.summary is None and b.seed == a.seed and b.colony.number == 2
    assert b.stats()["end_left"] == 0.0
