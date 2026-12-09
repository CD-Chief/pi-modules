import datetime as dt

from modules.antfarm import config as C
from modules.antfarm import weather as WX


def test_plan_deterministic():
    d = dt.date(2026, 6, 21)
    assert WX.day_plan(42, d) == WX.day_plan(42, d)
    WX._plans.clear()
    a = WX.day_plan(42, d)
    WX._plans.clear()
    assert a == WX.day_plan(42, d)
    assert a != WX.day_plan(43, d)


def test_plan_covers_day():
    for i in range(30):
        p = WX.day_plan(7, dt.date(2026, 1, 1) + dt.timedelta(days=i))
        assert p[0][1] == 0.0 and p[-1][2] == 24.0
        for a, b in zip(p, p[1:]):
            assert a[2] == b[1]


def test_rain_only_after_cloudy():
    for i in range(60):
        p = WX.day_plan(5, dt.date(2026, 1, 1) + dt.timedelta(days=i))
        assert p[0][0] != "rain"
        for a, b in zip(p, p[1:]):
            if b[0] == "rain":
                assert a[0] == "cloudy"


def test_rain_share():
    rain = 0.0
    for i in range(60):
        for s, a, b, _ in WX.day_plan(11, dt.date(2026, 3, 1) + dt.timedelta(days=i)):
            if s == "rain":
                rain += b - a
    assert 0.05 <= rain / (60 * 24) <= 0.25


def _cloudy_before_rain(seed=11):
    for i in range(60):
        day = dt.date(2026, 3, 1) + dt.timedelta(days=i)
        p = WX.day_plan(seed, day)
        for a, b in zip(p, p[1:]):
            if a[0] == "cloudy" and b[0] == "rain" and a[2] - a[1] > 0.5:
                return day, a
    raise AssertionError("no cloudy before rain")


def test_pre_rain_builds():
    day, seg = _cloudy_before_rain()
    w = WX.Weather(11)
    start = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=seg[2])
    early = w.targets(start - dt.timedelta(minutes=40))
    late = w.targets(start - dt.timedelta(minutes=5))
    assert early[2] == C.WEATHER_LOOK["cloudy"][0]
    assert late[2] > early[2] and late[3] > early[3]
    assert late[4] == 0.0


def test_easing_and_wet():
    w = WX.Weather(1)
    t = dt.datetime(2026, 6, 21, 12, 0)
    w.update(t)
    w.state = "x"
    w.cover, w.rain, w.wet = 0.0, 0.0, 0.0
    w.fixed = None
    w.targets = lambda when: ("rain", 1.0, 1.0, 0.7, 1.0, 0.15)
    w.update(t + dt.timedelta(seconds=60))
    assert abs(w.cover - 60 / C.WEATHER_EASE_S) < 1e-9
    assert abs(w.rain - 60 / C.WEATHER_EASE_S) < 1e-9
    for k in range(2, 40):
        w.update(t + dt.timedelta(seconds=60 * k))
    assert w.wet > 0.5
    wet = w.wet
    w.targets = lambda when: ("clear", 0.0, 0.2, 0.0, 0.0, 0.0)
    for k in range(40, 80):
        w.update(t + dt.timedelta(seconds=60 * k))
    assert w.wet < wet


def test_fixed_rain():
    w = WX.Weather(1, "rain")
    w.update(dt.datetime(2026, 6, 21, 12))
    s = w.stats()
    assert s["weather"] == "rain" and s["weather_src"] == "fixed"
    assert s["rain"] == 0.8 and s["wet"] == 1.0 and s["cover"] == 1.0


def test_time_jump_back():
    w = WX.Weather(1)
    t = dt.datetime(2026, 6, 21, 12)
    w.update(t)
    w.targets = lambda when: ("rain", 1.0, 1.0, 0.7, 1.0, 0.15)
    before = (w.cover, w.rain)
    w.update(t - dt.timedelta(hours=1))
    assert (w.cover, w.rain) == before
