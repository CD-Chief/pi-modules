import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from datetime import datetime, timezone  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import config as C  # noqa: E402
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
    full_night = 1 - C.NIGHT_GROUND_DIM  # rounded to the nearest 1/LIGHT_LEVELS
    assert S.ground_light(-30) == round(full_night * C.LIGHT_LEVELS) / C.LIGHT_LEVELS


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


def test_cover_counts():
    s, _ = make(12)
    s.refresh()
    s.set_weather(0)
    assert s.visible_clouds() == []
    s.set_weather(1)
    assert len(s.visible_clouds()) == C.MAX_CLOUDS


def test_move_and_wrap():
    s, t = make(12)
    s.refresh()
    s.set_weather(1)
    before = [c.x for c in s.clouds]
    t[0] += 10
    assert s.move() is True
    for c, x0 in zip(s.clouds, before):
        expect = x0 + c.speed * 10
        if expect >= C.GRID_W:
            expect -= C.GRID_W + c.w
        assert c.x == pytest.approx(expect)
    t[0] += 10000
    s.move()
    assert all(-c.w <= c.x < C.GRID_W for c in s.clouds)


def test_clouds_darker_at_night():
    noon, _ = make(12)
    noon.refresh()
    night, _ = make(0, month=12)
    night.refresh()
    assert sum(night.cloud_color) < sum(noon.cloud_color)


def test_gloom_greys_day_top():
    s, _ = make(12)
    s.refresh()
    clear = s.top
    s.set_weather(0.4, 1.0)
    assert s.top != clear
    spread = lambda c: max(c) - min(c)  # noqa: E731
    assert spread(s.top) < spread(clear)


def test_weather_clamps():
    s, _ = make(12)
    s.set_weather(2, -1)
    assert len(s.visible_clouds()) == C.MAX_CLOUDS and s.gloom == 0.0


def test_cloud_style_b_shape():
    s, _ = make(12)
    s.refresh()
    c = max(s.clouds, key=lambda c: c.w)
    spr, w = c.sprite, c.w
    u = max(2, round(w / 8))
    key = spr.get_colorkey()[:3]
    for x, y in ((0, 0), (w - 1, 0), (0, 3 * u - 1), (w - 1, 3 * u - 1)):
        assert spr.get_at((x, y))[:3] == key
    assert tuple(spr.get_at((w // 2, 3 * u - 1))[:3]) == s.cloud_under
    assert s.cloud_under == S.mix(s.cloud_color, s.top, 0.35)
    assert tuple(spr.get_at((round(0.4 * w), 0))[:3]) == s.cloud_color


def test_cloud_sprites_not_rebuilt_when_colours_same():
    s, _ = make(12)
    s.refresh()
    sprites = [c.sprite for c in s.clouds]
    s._build(s.top, s.low, 0.0)
    assert [c.sprite for c in s.clouds] == sprites


def _fixed(state, hour=12):
    from modules.antfarm.weather import Weather
    t = [0.0]
    clock = SkyClock(at=datetime(2026, 6, 21, hour, 0, tzinfo=timezone.utc), speed=1e-9,
                     mono=lambda: t[0])
    s = S.Sky(1, GREENWICH, clock, mono=lambda: t[0], weather=Weather(1, state))
    s.refresh(force=True)
    return s, t


def test_rain_weather_full_dark_clouds():
    rain, _ = _fixed("rain")
    clear, _ = _fixed("clear")
    assert len(rain.visible_clouds()) == C.MAX_CLOUDS
    assert sum(rain.cloud_color) < sum(clear.cloud_color)


def test_wind_moves_clouds_four_times():
    calm, t1 = make(12)
    calm.set_weather(1, 0.0, 0.0)
    windy, t2 = make(12)
    windy.set_weather(1, 0.0, 1.0)
    x0 = [c.x for c in calm.clouds]
    t1[0] += 1
    t2[0] += 1
    calm.move()
    windy.move()
    c, w = calm.clouds[0], windy.clouds[0]
    assert (w.x - x0[0]) == pytest.approx(4 * (c.x - x0[0]))


def test_move_counts_only_clouds_in_the_range():
    sky, t = make(12)
    sky.set_weather(1, 0.0, 0.0)
    for c in sky.clouds:
        c.x, c.ix, c.speed = 100.0, 100, 2.0
    sky.move()                                   # reset the clock
    t[0] += 1.0
    assert sky.move((900, 1000)) is False         # they all moved, none near x 900 to 1000
    assert all(c.ix == 102 for c in sky.clouds)
    t[0] += 1.0
    assert sky.move((90, 110)) is True
    t[0] += 1.0
    assert sky.move() is True
