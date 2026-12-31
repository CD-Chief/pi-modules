"""The season palettes, flowers and --season (phase 14 block 2)."""
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from datetime import datetime, timezone  # noqa: E402

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm import plants as PL  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.camera import view_size  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from modules.antfarm.render import Renderer  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402

from test_seasons import AUTUMN, SUMMER, WINTER, t_of  # noqa: E402

NAMES = ("spring", "summer", "autumn", "winter")


def make_sky(hour=12, mono=lambda: 0.0):
    clock = SkyClock(at=datetime(2026, 6, 21, hour, 0, tzinfo=timezone.utc), speed=1e-9)
    sky = Sky(1, (51.48, 0.0), clock, mono=mono)
    sky.set_weather(0)
    return sky


# Season colours and the sky

def test_summer_is_world_itself():
    assert P.world("summer") is P.WORLD
    assert P.world("nonsense") is P.WORLD
    assert P.world("winter") is P.world("winter")


@pytest.mark.parametrize("season", sorted(P.SEASON_WORLD))
def test_season_keys_match_world(season):
    for key, val in P.SEASON_WORLD[season].items():
        assert key in P.WORLD
        if isinstance(P.WORLD[key][0], tuple):
            assert len(val) == len(P.WORLD[key])
        else:
            assert len(val) == 3


@pytest.mark.parametrize("season", NAMES)
def test_soil_and_food_colours_stay(season):
    for key in ("topsoil", "dirt", "clay", "stone", "spoil", "tunnel", "tunnel_edge", "root",
                "aphid", "seed", "grub", "honeydew", "prey"):
        assert P.world(season)[key] == P.WORLD[key]


def test_day_and_night_sky_by_season():
    noon, night = {}, {}
    for name in NAMES:
        for out, hour in ((noon, 12), (night, 0)):
            sky = make_sky(hour)
            sky.set_season(name)
            sky.refresh(force=True)
            out[name] = (sky.top, sky.low)
    assert noon["winter"] == P.SEASON_DAY["winter"]
    assert noon["spring"] == P.SEASON_DAY["spring"]
    assert noon["summer"] == noon["autumn"] == P.SKY["day"]
    assert len(set(night.values())) == 1


def test_set_season_refreshes_at_once():
    sky = make_sky()
    sky.refresh(force=True)
    assert sky.refresh() is False
    sky.set_season("summer")
    assert sky.refresh() is False
    sky.set_season("winter")
    assert sky.refresh() is True


# The renderer

@pytest.fixture
def screen():
    pygame.init()
    yield pygame.display.set_mode((800, 480))
    pygame.quit()


@pytest.fixture
def seasons_on(seasons_off, monkeypatch):
    monkeypatch.setattr(C, "SEASONS_ON", True)


class Weather:
    def __init__(self, wind=0.0):
        self.wind = wind
        self.cover = self.gloom = self.rain = self.wet = 0.0

    def update(self, when):
        pass


def make(doy=None, season=None, wind=0.0, sky=None, clk=lambda: 0.0):
    """A renderer over a new colony whose clock reads day doy of the year."""
    world = W.World(42)
    col = Colony(world, random.Random(42))
    if doy is not None:
        col.t = t_of(doy)
    if sky is None:
        sky = make_sky()
        sky.weather = Weather(wind)
    return Renderer(world, P.WORLD, sky, col, mono=clk, season=season)


def view_of(r):
    w, h = view_size(1)
    return (C.GRID_W - w // 2, 2 * int(r.world.surface[C.GRID_W // 2]) - 330, w, h, 1)


def colours(surf):
    a = pygame.surfarray.array3d(surf).reshape(-1, 3)
    return {tuple(int(v) for v in c) for c in np.unique(a, axis=0)}


def toned(r, season, key):
    return {r._tone(c) for c in P.world(season)[key]}


def assert_look(r, season):
    """Grass cells and blades are drawn in the season's colours and no other season's."""
    grass, blade = colours(r.base), colours(r.flora)
    assert r.season == season
    assert r.sky.season == season
    assert toned(r, season, "blade") & blade
    assert {tuple(int(v) for v in r.lut[W.GRASS, i]) for i in range(2)} == toned(r, season, "grass")
    for other in NAMES:
        if other != season:
            assert not toned(r, other, "blade") - toned(r, season, "blade") - toned(
                r, season, "shrub_leaf") & blade
    return grass


def test_first_frame_in_winter_is_winter(screen, seasons_on):
    r = make(WINTER + 1)
    assert_look(r, "winter")
    assert r.sky.top == P.SEASON_DAY["winter"][0]


def test_season_change_repaints_once(screen, seasons_on):
    r = make(AUTUMN - 1)
    v = view_of(r)
    r.draw(screen, v)
    assert_look(r, "summer")
    assert r.draw(screen, v) is False
    builds = r.flora_builds
    before = colours(r.base)
    r.colony.t = t_of(AUTUMN) + 1.0
    assert r.draw(screen, v) is True
    assert r.flora_builds == builds + 1
    assert_look(r, "autumn")
    new = colours(r.base) - before
    assert new                                    # grass cells took autumn colours
    assert r.draw(screen, v) is False


def test_sway_frames_take_the_new_colours(screen, seasons_on):
    r = make(AUTUMN - 1, wind=1.0)
    v = view_of(r)
    r.draw(screen, v)
    old = r.sway[0]
    r.colony.t = t_of(AUTUMN) + 1.0
    r.draw(screen, v)
    assert r.sway[0] is not None and r.sway[0] is not old
    got = colours(r.sway[0])
    assert toned(r, "autumn", "blade") & got
    assert not toned(r, "summer", "blade") - toned(r, "autumn", "shrub_leaf") & got


def test_new_summer_renderer_resets_a_winter_sky(screen, seasons_on):
    sky = make(WINTER + 1).sky
    r = make(SUMMER + 1, sky=sky)
    assert r.sky.season == "summer"
    assert r.sky.top == P.SKY["day"][0]


def test_fixed_look_wins_over_the_clock(screen, seasons_on):
    r = make(WINTER + 1, season="spring")
    r.draw(screen, view_of(r))
    assert_look(r, "spring")


def test_seasons_off_is_summer(screen):
    r = make(WINTER + 1)
    assert_look(r, "summer")
    assert r.palette is P.WORLD


def test_season_argument():
    import main
    assert main.parse_args([]).season is None
    assert main.parse_args(["--season", "winter"]).season == "winter"
    with pytest.raises(SystemExit):
        main.parse_args(["--season", "monsoon"])


# Spring flowers

def test_same_seed_same_flowers_and_plants_unchanged():
    assert PL.flowers(42) == PL.flowers(42) != PL.flowers(43)
    fs = PL.flowers(42)
    assert len(fs) == round(C.GRID_W * C.FLOWERS_PER_400 / 400)
    for f in fs:
        assert C.PLANT_EDGE + 4 <= f["x"] < C.GRID_W - C.PLANT_EDGE - 4
        assert C.FLOWER_H[0] <= f["h"] <= C.FLOWER_H[1] and f["c"] in (0, 1)
    ps = PL.make(42)
    assert (len(ps), ps[0]["x"], ps[-1]["x"]) == (108, 32, 1056)
    before = PL.make(42), PL.shrubs(42)
    PL.flowers(42)
    assert (PL.make(42), PL.shrubs(42)) == before


def petal_colours(r):
    return {r._tone(c) for c in P.FLOWER["petal"]}


@pytest.mark.parametrize("season", NAMES)
def test_petals_only_in_spring(screen, season):
    r = make(season=season)
    assert bool(petal_colours(r) & colours(r.flora)) == (season == "spring")


def flower_in_view(r):
    """A shown flower inside the painted span, with its head pixel (layer coordinates)."""
    for f in r.flowers:
        bx = 2 * f["x"]
        if r.flora_span[0] + 8 < bx < r.flora_span[1] - 8 and PL.flower_shown(r.world, f):
            return f, bx, 2 * int(r.world.surface[f["x"]]) + 1 - r.flora_y0
    raise AssertionError("no flower in view")


def test_flower_goes_with_its_grass(screen):
    r = make(season="spring")
    v = view_of(r)
    r.draw(screen, v)
    f, bx, by = flower_in_view(r)
    assert tuple(r.flora.get_at((bx - 1, by - f["h"] - 1)))[:3] in petal_colours(r)
    x, y = f["x"], int(r.world.surface[f["x"]])
    builds = r.flora_builds
    r.world.cells[y, x] = W.SPOIL
    r.world.dirty.add((x, y))
    r.draw(screen, v)
    assert r.flora_builds == builds + 1
    assert tuple(r.flora.get_at((bx - 1, by - f["h"] - 1)))[:3] not in petal_colours(r)


def test_flower_foot_stands_still_in_a_sway_frame(screen):
    r = make(season="spring", wind=1.0)
    r.plants, r.shrubs, r.shrub_box = [], [], []
    r._paint_flora()
    r.sway_ws = 1.0
    f, bx, by = flower_in_view(r)
    r.flowers = [f]
    r._paint_flora()
    stalk = r._tone(r.palette["stalk"])
    moved = False
    for k in range(C.SWAY_FRAMES):
        fr = r._paint_flora(k)
        ox = r.flora_span[0]
        assert tuple(fr.get_at((bx - ox, by)))[:3] == stalk
        a = pygame.surfarray.array3d(fr)
        b = pygame.surfarray.array3d(r.flora)[ox:ox + fr.get_width()]
        moved = moved or bool((a != b).any())
    assert moved
