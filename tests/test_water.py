"""Phase 17 block 1: dew, puddles and drinking."""
import datetime
import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import sky as SK
from modules.antfarm import water as WA
from modules.antfarm.colony import Colony
from modules.antfarm.world import World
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


# Where the water is

class Flat:
    def __init__(self, surface):
        self.surface = surface
        self.holes = set()

    def is_solid(self, x, y):
        return y >= self.surface[x] and (x, y) not in self.holes


class Keep:
    def __init__(self, a, b):
        self.keep = (a, b)

    def in_keep(self, x):
        return self.keep[0] <= x <= self.keep[1]


def ground(at, width):
    """Flat ground at row 100 with a one cell dip at columns at .. at + width - 1."""
    s = [100] * 80
    s[at:at + width] = [101] * width
    return s

def test_dips_need_width_and_higher_sides():
    def dips(surface):
        return WA.pools(Flat(surface), None, [])

    assert dips(ground(20, 3)) == []                       # too narrow
    assert dips(ground(20, 30)) == []                      # too wide
    assert dips(ground(20, 10)) == [(20, 29)]
    s = ground(20, 10)
    for x in range(30, len(s)):
        s[x] = 101                                          # open on one side
    assert dips(s) == []


def test_keep_waste_and_tunnel_keep_a_dip_dry():
    w = Flat(ground(20, 10))
    assert WA.pools(w, Keep(32, 40), []) == []             # within 3 columns
    assert WA.pools(w, Keep(33, 40), []) == [(20, 29)]
    items = [{"kind": "husk", "x": 22, "y": 100}] * C.PUDDLE_WASTE
    assert WA.pools(w, None, items) == []
    assert WA.pools(w, None, items[:-1]) == [(20, 29)]
    w.holes.add((25, 102))                                  # a tunnel right below
    assert WA.pools(w, None, []) == []


def test_six_seeds_have_dips():
    for seed in (1, 2, 3, 4, 5, 42):
        assert len(WA.pools(World(seed), None, [])) >= 5


def test_level_and_span():
    assert WA.level(C.PUDDLE_FROM) == 0 and WA.level(C.PUDDLE_FULL) == C.PUDDLE_STEPS
    assert WA.level(1.0) == C.PUDDLE_STEPS
    widths = []
    for step in range(1, C.PUDDLE_STEPS + 1):
        x0, x1 = WA.span((10, 29), step)
        assert 10 <= x0 <= x1 <= 29
        widths.append(x1 - x0 + 1)
    assert widths == sorted(widths) and widths[0] >= 2 and widths[-1] == 20


def test_dew_spots_are_stable():
    a = WA.dew_spots(42)
    assert a == WA.dew_spots(42) and any(d["low"] for d in a)
    assert all(C.DEW_LOW_PX[0] <= d["px"] <= C.DEW_LOW_PX[1] for d in a if d["low"])
    assert all(0 <= d["col"] < C.GRID_W for d in a)


def look(col, wet=0.0, dew=0.0):
    col.wx["wet"], col.wx["dew"] = wet, dew
    col.water_wait = 0.0
    WA.step(col, 1.0)


def test_water_follows_weather_surface_and_winter():
    w = World(42)
    col = Colony(w, random.Random(1))
    state = col.rng.getstate()
    look(col, wet=1.0, dew=1.0)
    assert col.puddles and col.water_at and col.dew_step == C.DEW_STEPS
    assert col.rng.getstate() == state
    a, b = col.puddles[0]
    assert a in col.water_at
    w.surface[a] -= 1
    w.surface_rev += 1
    look(col, wet=1.0)
    assert (a, b) not in col.puddles and a not in col.water_at
    col.winter = True
    look(col, wet=1.0, dew=1.0)
    assert not col.puddles and not col.water_at and col.dew_step == 0
