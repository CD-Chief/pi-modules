"""Phase 17 block 1: dew, puddles and drinking."""
import datetime
import random

import pytest

from modules.antfarm import alarm as AL
from modules.antfarm import captions, state
from modules.antfarm import shelter as SH
from modules.antfarm import config as C
from modules.antfarm import sky as SK
from modules.antfarm import water as WA
from modules.antfarm import workers as WK
from modules.antfarm.ants import Ant
from modules.antfarm.colony import Colony
from modules.antfarm.nest import plan_nest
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


# Drinking

def thirsty_ant(seed=42):
    """A forager standing on the ground at the water, searching."""
    w = World(seed)
    col = Colony(w, random.Random(1))
    look(col, wet=1.0)
    x = col.puddles[0][0]
    a = Ant("worker", x, int(w.surface[x]) - 1, 0, C.WORKER_SPEED, random.Random(2), w)
    a.role, a.task, a.normal, a.thirst = "forage", "search", (0, -1), 0.8
    col.workers.append(a)
    return col, a


def test_drink_starts_and_resets_thirst():
    col, a = thirsty_ant()
    state = col.rng.getstate()
    assert WA.drink(a, col)
    assert a.sip == pytest.approx(C.SIP_S[0] + (C.SIP_S[1] - C.SIP_S[0]) * 0.8)
    assert a.thirst == 0.0 and col.sips == 1
    assert col.rng.getstate() == state
    assert [e["kind"] for e in col.events.items] == ["drink"]


@pytest.mark.parametrize("attr,value", [("carrying", "seed"), ("thirst", 0.1), ("x", 0),
                                        ("normal", (1, 0))])
def test_no_drink(attr, value):
    col, a = thirsty_ant()
    setattr(a, attr, value)
    assert not WA.drink(a, col)


def test_crowd_rule():
    col, a = thirsty_ant()
    b = Ant("worker", a.x + C.SIP_GAP, a.y, 0, C.WORKER_SPEED, random.Random(3), col.world)
    b.sip = 3.0
    col.workers.append(b)
    assert not WA.drink(a, col)
    b.x = a.x + C.SIP_GAP + 1
    b.y = int(col.world.surface[b.x]) - 1
    assert WA.drink(a, col)


def test_drinking_stands_still_and_the_trip_goes_on():
    col, a = thirsty_ant()
    col.nest = object()
    a.timer, a.role_t = 100.0, 100.0
    WA.drink(a, col)
    pos, left = (a.x, a.y), a.sip
    WK.update(a, 1.0, col)
    assert (a.x, a.y) == pos and a.sip == pytest.approx(left - 1.0)
    assert a.timer == 100.0 and a.task == "search" and a.carrying is None
    for _ in range(12):
        if a.sip > 0:
            WK.update(a, 1.0, col)
    assert a.sip == 0.0


def test_climber_drinks_dew():
    col, a = thirsty_ant()
    look(col, dew=1.0)
    col.nest = object()
    i = next(i for i in range(len(col.stems)) if col.stem_cluster.get(i) is None)
    a.task, a.perch, a.climb, a.climb_to = "climb", i, 0.0, 1.0
    WK._run_climb(a, 10.0, col)
    assert a.sip > 0 and a.thirst == 0.0


def test_alarm_and_home_end_a_drink(monkeypatch):
    col, a = thirsty_ant()
    WA.drink(a, col)
    AL._react(col, a, 1.0)
    assert a.sip == 0.0
    a.sip = 3.0
    monkeypatch.setattr(WK, "pick_room", lambda *_: None)
    WK.go_home(a, col)
    assert a.sip == 0.0


def test_save_keeps_thirst_and_sip():
    col, a = thirsty_ant()
    a.sip = 3.5
    d = state.ant_to_dict(a)
    b = state.ant_from_dict(d)
    assert (b.thirst, b.sip) == (0.8, 3.5)
    del d["thirst"], d["sip"]
    b = state.ant_from_dict(d)
    assert (b.thirst, b.sip) == (0.0, 0.0)


def test_caption():
    col, a = thirsty_ant()
    WA.drink(a, col)
    assert captions.caption(a, col) == ("Forager", "drinking")


def test_thirst_harms_nobody():
    col, a = thirsty_ant()
    col.nest, col.water_at = object(), set()
    a.task, a.share_t = "search", 1e9          # stands still: only the needs move
    a.thirst, a.hunger = 1.0, 0.0
    for _ in range(3000):
        WK.update(a, 1.0, col)
    assert a.thirst == 1.0 and a in col.workers
    assert a.hunger == pytest.approx(3000 / (C.STARVE_D * C.LIFE_DAY_BASE))


def test_a_trip_with_a_drink_ends_as_one_without():
    def trip(thirsty):
        col, a = thirsty_ant()
        x = (a.x + C.GRID_W // 2) % C.GRID_W
        col.nest = plan_nest(col.world, (x, int(col.world.surface[x]) - 1), random.Random(1))
        col.water_at = set(col.water_at) if thirsty else set()
        a.role_t, a.timer = 1e9, 100.0
        walked = 0
        for _ in range(600):
            drinking = a.sip > 0
            WK.update(a, 0.5, col)
            walked += not drinking and a.sip == 0
            if a.task != "search":
                break
        return walked, (a.task, a.carrying, a.role), col

    wet_n, wet_end, wcol = trip(True)
    dry_n, dry_end, dcol = trip(False)
    assert wcol.sips >= 1 and dcol.sips == 0
    assert wet_end == dry_end and wet_end[0] != "search"
    assert abs(wet_n - dry_n) <= 2          # the drink itself is all the trip lost


def test_recruit_for_the_plug_ends_a_drink():
    col, a = thirsty_ant()
    col.nest = None
    a.sip = 3.0
    SH._recruit(col, "plug")
    assert a.task == "plug" and a.sip == 0.0
