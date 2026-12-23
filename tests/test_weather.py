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


# Live weather (phase 7 block 4)
from runner.openmeteo import Sample  # noqa: E402

T0 = dt.datetime(2026, 6, 21, 12, 0, tzinfo=dt.timezone.utc)


def S(code=0, cloud=20, precip=0.0, wind=5.0, gust=10.0, t=None, rain_at=None):
    return Sample(T0.timestamp() if t is None else t, code, cloud, precip, wind, gust, rain_at)


class FakeLive:
    def __init__(self, sample=None):
        self.sample = sample
        self.ok, self.fail = 3, 1

    def latest(self):
        return self.sample


def test_live_mapping():
    m = WX.live_state
    assert m(S(0, cloud=20)) == ("clear", 0.0)
    assert m(S(3, cloud=10)) == ("cloudy", 0.0)
    assert m(S(1, cloud=70)) == ("cloudy", 0.0)
    assert m(S(45)) == ("cloudy", 0.0)
    assert m(S(73)) == ("cloudy", 0.0)
    assert m(S(53)) == ("rain", 0.3)
    assert m(S(63, precip=2.0)) == ("rain", 0.8)
    assert m(S(65, precip=9.0)) == ("rain", 1.0)
    assert m(S(95)) == ("rain", 1.0)
    assert m(S(0, wind=35.0)) == ("wind", 0.5)
    assert m(S(0, gust=50.0)) == ("wind", 0.5)
    assert m(S(0, wind=60.0)) == ("wind", 1.0)
    assert m(S(61, precip=0.0, wind=60.0, gust=90.0))[0] == "rain"


def test_live_used_then_stale_then_back():
    live = FakeLive(S(95, cloud=100))
    w = WX.Weather(1, live=live)
    w.update(T0 + dt.timedelta(seconds=60))
    assert w.src == "live" and w.state == "rain" and w.strength == 1.0
    assert w.stats()["wx_age"] == 60
    late = T0 + dt.timedelta(seconds=C.LIVE_STALE_S + 1)
    seg, _ = WX.segment_at(1, late)
    w.update(late)
    assert w.src == "sim" and w.state == seg[0]
    rain = w.rain
    live.sample = S(0, cloud=0, t=late.timestamp())
    w.update(late + dt.timedelta(seconds=60))
    assert w.src == "live" and w.state == "clear"
    assert w.rain >= rain - 60 / C.WEATHER_EASE_S - 1e-9   # eased, no jump


def test_future_sample_skew():
    w = WX.Weather(1, live=FakeLive(S(3, t=T0.timestamp() + 600)))
    w.targets(T0)
    assert w.src == "live"
    w = WX.Weather(1, live=FakeLive(S(3, t=T0.timestamp() + 1000)))
    w.targets(T0)
    assert w.src == "sim"


def test_fixed_wins_over_live():
    w = WX.Weather(1, "wind", live=FakeLive(S(95)))
    w.update(T0)
    assert w.src == "fixed" and w.state == "wind"


def test_live_build_up_from_rain_at():
    w = WX.Weather(1, live=FakeLive(S(3, rain_at=T0.timestamp() + 300)))
    near = w.targets(T0)
    w2 = WX.Weather(1, live=FakeLive(S(3, rain_at=T0.timestamp() + 3000)))
    far = w2.targets(T0)
    assert far[2] == C.WEATHER_LOOK["cloudy"][0]
    assert near[2] > far[2] and near[3] > far[3] and near[4] == 0.0


def test_live_stats_keys():
    s = WX.Weather(1).stats()
    assert (s["wx_ok"], s["wx_fail"], s["wx_age"]) == (0, 0, -1)
    w = WX.Weather(1, live=FakeLive(None))
    w.update(T0)
    s = w.stats()
    assert (s["wx_ok"], s["wx_fail"], s["wx_age"], s["weather_src"]) == (3, 1, -1, "sim")


def test_sim_temp_deterministic_and_day_curve():
    d = dt.date(2026, 7, 10)
    at = lambda h: dt.datetime.combine(d, dt.time(h))
    assert WX.sim_temp(5, at(15), 50.0) == WX.sim_temp(5, at(15), 50.0)
    assert WX.sim_temp(5, at(5), 50.0) < WX.sim_temp(5, at(15), 50.0) - 5
    assert WX.sim_temp(5, at(15), 50.0) > WX.sim_temp(5, at(23), 50.0)


def test_sim_temp_season_by_latitude():
    jan = dt.datetime(2026, 1, 15, 12)
    jul = dt.datetime(2026, 7, 15, 12)
    n = sum(WX.sim_temp(s, jul, 50.0) - WX.sim_temp(s, jan, 50.0) for s in range(20))
    s_ = sum(WX.sim_temp(s, jul, -35.0) - WX.sim_temp(s, jan, -35.0) for s in range(20))
    assert n > 0 > s_
    assert WX.sim_temp(1, jul, None) == WX.sim_temp(1, jul, 50.0)


def test_sim_temp_rain_drop():
    t = dt.datetime(2026, 5, 1, 12)
    assert WX.sim_temp(1, t, 50.0, rain=1.0) == WX.sim_temp(1, t, 50.0) - C.TEMP_RAIN_DROP


def test_weather_temp_live_wins():
    live = FakeLive(S(3, t=T0.timestamp())._replace(temp=22.5))
    w = WX.Weather(1, live=live)
    w.update(T0)
    assert w.temp == 22.5 and w.temp_src == "live"
    assert w.stats()["temp_c"] == 22.5
    w2 = WX.Weather(1)
    w2.update(T0)
    assert w2.temp_src == "sim"


def test_warm_hysteresis():
    from modules.antfarm.colony import Colony
    col = Colony.__new__(Colony)
    col.warm = False
    col.wx = {}
    for temp, sun, want in ((25, 1.0, True), (17, 1.0, True), (14, 1.0, False),
                            (17, 1.0, False), (21, 0.4, False), (22, 0.8, True),
                            (22, 0.1, False), (None, 1.0, False)):
        col.set_weather("clear", 0.0, 0.0, 0.0, temp, sun)
        assert col.warm is want, (temp, sun)
