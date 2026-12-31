"""Phase 17 block 1: dew, puddles and drinking."""
import datetime

import pytest

from modules.antfarm import config as C
from modules.antfarm import sky as SK
from modules.antfarm.weather import Weather

LOC = (51.5, 0.0)
DAWN = datetime.datetime(2026, 6, 21, 5, 0, tzinfo=datetime.timezone.utc)
NOON = DAWN.replace(hour=15)


class Clock:
    def __init__(self, when):
        self.when = when

    def now(self):
        return self.when


class Wx:
    def __init__(self, cover=0.1, rain=0.0, wind=0.0):
        self.cover, self.rain, self.wind, self.gloom = cover, rain, wind, 0.0

    def update(self, when):
        pass


def make_sky(when, weather, **kw):
    clock = Clock(when)
    sky = SK.Sky(1, LOC, clock, weather=weather, **kw)
    sky.refresh(force=True)
    return sky, clock


def later(sky, clock, seconds):
    clock.when += datetime.timedelta(seconds=seconds)
    sky.refresh(force=True)


def test_dew_first_refresh_jumps():
    assert make_sky(DAWN, Wx())[0].dew == 1.0


@pytest.mark.parametrize("wx", [Wx(cover=0.9), Wx(rain=0.5), Wx(wind=0.8)])
def test_no_dew_in_cloud_rain_or_wind(wx):
    assert make_sky(DAWN, wx)[0].dew == 0.0


def test_no_dew_in_the_afternoon_or_without_weather():
    assert make_sky(NOON, Wx())[0].dew == 0.0
    assert make_sky(DAWN, None)[0].dew == 0.0


def test_dew_forms_and_dries():
    wx = Wx(cover=0.9)
    sky, clock = make_sky(DAWN.replace(hour=2), wx)
    wx.cover = 0.1
    later(sky, clock, C.DEW_FORM_S / 2)
    assert sky.dew == pytest.approx(0.5)
    later(sky, clock, C.DEW_FORM_S / 2)
    assert sky.dew == 1.0
    wx.rain = 0.5
    later(sky, clock, C.DEW_DRY_S / 4)
    assert sky.dew == pytest.approx(0.75)


def test_wind_takes_the_dew_at_once():
    wx = Wx()
    sky, clock = make_sky(DAWN, wx)
    wx.wind = 0.6
    later(sky, clock, 1.0)
    assert sky.dew == 0.0


def test_water_holds_dew_and_wet():
    sky, clock = make_sky(NOON, Wx(), water=True)
    assert sky.dew == 1.0
    w = Weather(1, "clear", water=True)
    w.update(NOON)
    w.update(NOON + datetime.timedelta(hours=5))
    assert w.wet == 1.0 and w.rain == 0.0
