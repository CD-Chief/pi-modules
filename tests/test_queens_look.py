"""The look of queens that come back (phase 15 block 3)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import director as DR  # noqa: E402
from modules.antfarm import flight as FL  # noqa: E402
from modules.antfarm import palette, poses, sun  # noqa: E402
from modules.antfarm.render import Renderer, card_lines  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from test_queens import arrive, fly, make, run  # noqa: E402


@pytest.fixture(autouse=True)
def seasons_on(monkeypatch, seasons_off):
    monkeypatch.setattr(C, "SEASONS_ON", True)


@pytest.fixture(scope="module")
def screen():
    pygame.init()
    yield pygame.display.set_mode((800, 480))
    pygame.quit()


def renderer(col):
    sky = Sky(1, (50.0, 14.0), sun.SkyClock("2026-06-21T12:00:00", 1.0))
    return Renderer(col.world, palette.WORLD, sky, col, mono=lambda: 0.0)


def drawn(r, sprite):
    return sum(1 for s, _ in r.blit_list if s is sprite)


def test_drawn_coming_down_shedding_and_after(screen):
    col = make()
    q, = fly(col)
    r = renderer(col)
    FL.step(col, 0.1)
    assert q.state == "down"
    r._flight_step((0, 0, 1600, 960))
    assert len(r.flight_blits) >= 1
    assert run(col, 60, until=lambda: q.state == "shed")
    r._build_blits()
    assert drawn(r, r.bank.sprite_for(q)) == 1
    assert r.bank.sprite_for(q) in r.bank.winged_side["gyne"][q.frame].values()
    assert run(col, 60, until=lambda: col.extra_queens)
    new = col.extra_queens[0]
    r._build_blits()
    plain = r.bank.sprite_for(new)        # the founding queen's sprite too
    assert new.kind == "queen" and drawn(r, plain) == 2

def test_the_founding_queens_pose_stays_hers(screen):
    col = make()
    q, = arrive(col)
    col.queen.normal = q.normal = (0, -1)
    r = renderer(col)
    r.queen_pose_f = "q_sqz"
    r._build_blits()
    assert drawn(r, r.bank.sprite_for(col.queen, "q_sqz")) == 1
    assert drawn(r, r.bank.sprite_for(q)) == 1


def test_the_director_follows_her(screen):
    col = make()
    col.events.clear()
    q, = arrive(col)
    ev = next(e for e in col.events.items if e["kind"] == "return")
    assert ev["ant"] is q
    col.events.items = [ev]
    d = DR.Director(1)
    d.step(C.CAM_WIDE_S + 1, col.events, lambda a: a in col.extra_queens, col)
    assert d.kind == "return" and d.ant is q


def test_a_laying_extra_queen_shows_her_pulse(screen):
    col = make()
    q, = arrive(col)
    q.phase, q.normal = "colony", (0, -1)
    q.task, q.timer = "lay", poses.LAY_PULSE_LEN
    col.queen.normal = (0, -1)
    r = renderer(col)
    r._pose_update((0, 0, 1600, 960))
    assert r.queen_pose_f is None and r.extra_pose_f[q.room] is not None
    r._build_blits()
    assert drawn(r, r.bank.sprite_for(q, r.extra_pose_f[q.room])) == 1


def test_the_card_names_the_last_queen():
    s = {"colony": 1, "queen_cause": "age", "queen_life_y": 1.5, "screen_days": 3.0,
         "born": 1, "peak": 1, "laid": 1, "rooms": 1, "finds": 1, "deaths_age": 0,
         "deaths_hunger": 0}
    assert card_lines(s, 1)[1].startswith("The queen died")
    assert card_lines(dict(s, heirs=0), 1)[1].startswith("The queen ")
    assert card_lines(dict(s, heirs=2), 1)[1].startswith("The last queen died")


def test_the_heir_reaches_the_director():
    col = make()
    col.events.clear()
    col.events.emit("heir", 10, 10, col.queen)
    d = DR.Director(1)
    d.step(C.CAM_WIDE_S + 1, col.events, lambda a: True, col)
    assert d.kind == "heir" and d.ant is col.queen
