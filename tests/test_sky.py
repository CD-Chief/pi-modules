import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from datetime import datetime, timezone  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import sky as S  # noqa: E402
from modules.antfarm.palette import SKY  # noqa: E402
from runner.sun import SkyClock  # noqa: E402

GREENWICH = (51.48, 0.0)


@pytest.fixture(autouse=True)
def pg():
    pygame.init()
    yield
    pygame.quit()


def make(hour, seed=1, t=None, month=6):
    t = t if t is not None else [0.0]
    clock = SkyClock(at=datetime(2026, month, 21, hour, 0, tzinfo=timezone.utc), speed=1e-9,
                     mono=lambda: t[0])
    return S.Sky(seed, GREENWICH, clock, mono=lambda: t[0]), t


def test_keyframes():
    assert S.sky_colors(-18, True) == SKY["night"]
    assert S.sky_colors(-6, True) == SKY["twilight"]
    assert S.sky_colors(0, True) == SKY["sunrise"]
    assert S.sky_colors(0, False) == SKY["sunset"]
    assert S.sky_colors(8, True) == SKY["day"]
    assert S.sky_colors(40, True) == SKY["day"]
    assert S.sky_colors(-40, True) == SKY["night"]


def test_between_keyframes():
    top, low = S.sky_colors(-12, True)
    for i in range(3):
        a, b = sorted((SKY["night"][0][i], SKY["twilight"][0][i]))
        assert a <= top[i] <= b


def test_amounts():
    assert S.star_amount(-4) == 0 and S.star_amount(-12) == 1
    assert S.ground_light(30) == 1.0
    assert S.ground_light(-30) == 0.75  # 0.8 rounded to the nearest 1/8


def test_stars_at_night_not_noon():
    night, _ = make(0, month=12)
    assert night.refresh()
    bright = 0
    for x, y, b in night.stars:
        px = night.surface.get_at((x, y))[:3]
        row = night.surface.get_at((0, y))[:3]
        if sum(px) > sum(row):
            bright += 1
    assert bright > 0
    noon, _ = make(12)
    noon.refresh()
    for x, y, b in noon.stars:
        assert noon.surface.get_at((x, y))[:3] == noon.surface.get_at((0, y))[:3]


def test_refresh_throttled():
    s, t = make(12)
    assert s.refresh()
    t[0] += 0.5
    assert s.refresh() is False
    t[0] += 1.0
    assert s.refresh() is False  # nothing changed, so no rebuild


def test_same_seed_same_stars():
    assert make(0, seed=3)[0].stars == make(0, seed=3)[0].stars
    assert make(0, seed=3)[0].stars != make(0, seed=4)[0].stars
