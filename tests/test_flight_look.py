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


# Drawing and camera

from modules.antfarm import camera, config as C, flight as FL, palette  # noqa: E402
from modules.antfarm.director import Director  # noqa: E402
from modules.antfarm.render import Renderer, draw_rank  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from modules.antfarm import sun  # noqa: E402
from test_flight import SUMMER, make, run  # noqa: E402


@pytest.fixture
def drawn(monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", True)
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    col = make()
    now = [0.0]
    clock = sun.SkyClock("2026-06-21T12:00:00", 1.0)
    sky = Sky(1, (50.0, 14.0), clock)
    r = Renderer(col.world, palette.WORLD, sky, col, mono=lambda: now[0])
    yield col, r, screen, now
    pygame.quit()


def view_of(col, zoom=1):
    w, h = camera.view_size(zoom)
    x = 2 * col.nest.keep[0] - w // 2
    y = 2 * int(col.world.surface[col.nest.keep[0]]) - h // 2
    return x, y, w, h


def in_the_air(col):
    assert run(col, 900, until=lambda: any(f.state == "air" and f.own for f in col.flyers))
    return next(f for f in col.flyers if f.state == "air" and f.own)


def test_nothing_outside_the_view(drawn):
    col, r, _, _ = drawn
    in_the_air(col)
    x, y, w, h = view_of(col)
    assert r._flight_step((x, y, w, h)) and r.flight_blits
    assert r._flight_step((x + 10000, y, w, h)) and not r.flight_blits
    assert not r._flight_step((x + 10000, y, w, h))


def test_the_picture_changes_with_time_and_place(drawn):
    col, r, _, now = drawn
    f = in_the_air(col)
    rect = view_of(col)
    r._flight_step(rect)
    assert not r._flight_step(rect)
    now[0] += 1.0 / C.FLIGHT_BEAT_FPS
    assert r._flight_step(rect)
    f.fx += 4
    assert r._flight_step(rect)


def test_one_in_the_air_builds_no_blits(drawn, monkeypatch):
    col, r, screen, now = drawn
    f = in_the_air(col)
    view = view_of(col) + (1,)
    r.draw(screen, view)
    built = []
    monkeypatch.setattr(r, "_build_blits", lambda: built.append(1))
    f.fx += 4
    now[0] += 0.1
    assert r.draw(screen, view) and not built


def test_those_on_foot_go_with_the_ants(drawn):
    col, r, _, _ = drawn
    r.cur_view = view_of(col)
    r._build_blits()
    before = len(r.blit_list)
    FL.step(col, 0.1)
    r._build_blits()
    assert len(r.blit_list) == before      # it was drawn while it waited
    assert len(col.flyers) == 1 and len(col.winged) == 15
    assert draw_rank(col.workers[0]) < draw_rank(col.flyers[0]) < draw_rank(col.queen)


def test_the_director_sees_the_swarm_and_follows_the_pair(drawn):
    col = drawn[0]
    col.events.t = 0.0
    d = Director(1)
    d.reset(col)

    def alive(a):
        return a in col.flyers

    assert run(col, 900, until=lambda: any(e["kind"] == "swarm" for e in col.events.items))
    d.step(SUMMER, col.events, alive, col)
    col.events.t = SUMMER
    for e in col.events.items:
        e["t"] = SUMMER
    d.step(SUMMER + 100, col.events, alive, col)
    assert d.kind == "swarm" and d.ant is None
    col.events.clear()
    assert run(col, 900, until=lambda: any(f.state == "mate" for f in col.flyers))
    for e in col.events.items:
        e["t"] = SUMMER + 200
    d.step(SUMMER + 200, col.events, alive, col)
    assert d.kind == "pair" and d.ant.sex == "queen"
