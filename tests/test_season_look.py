"""The season palettes, flowers and --season (phase 14 block 2)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from datetime import datetime, timezone  # noqa: E402

import pytest  # noqa: E402

from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm.sky import Sky  # noqa: E402
from runner.sun import SkyClock  # noqa: E402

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
