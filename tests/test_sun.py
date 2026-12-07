from datetime import date, datetime, timedelta, timezone

from runner import sun

UTC = timezone.utc
LAT, LON = 51.48, 0.0


def minutes(dt, h, m):
    return abs((dt - dt.replace(hour=h, minute=m, second=0, microsecond=0)).total_seconds()) / 60


def test_greenwich_june():
    rise, sset = sun.sun_times(date(2026, 6, 21), LAT, LON, UTC)
    assert minutes(rise, 3, 43) < 4
    assert minutes(sset, 20, 21) < 4


def test_greenwich_december():
    rise, sset = sun.sun_times(date(2026, 12, 21), LAT, LON, UTC)
    assert minutes(rise, 8, 4) < 4
    assert minutes(sset, 15, 54) < 4


def test_noon_elevation():
    e = sun.solar_elevation(datetime(2026, 6, 21, 12, 0, tzinfo=UTC), LAT, LON)
    assert 61 < e < 63


def test_midnight_winter():
    assert sun.solar_elevation(datetime(2026, 12, 21, 0, 0, tzinfo=UTC), LAT, LON) < -30


def test_equator_equinox():
    assert sun.solar_elevation(datetime(2026, 3, 20, 12, 7, tzinfo=UTC), 0, 0) > 88


def test_polar_night():
    assert sun.sun_times(date(2026, 12, 21), 78.2, 15.6, UTC) == (None, None)


def test_is_morning():
    assert sun.is_morning(datetime(2026, 6, 21, 9, 0, tzinfo=UTC), 0.0)
    assert not sun.is_morning(datetime(2026, 6, 21, 15, 0, tzinfo=UTC), 0.0)


def test_default_location():
    assert sun.default_location(2) == (0.0, 30.0)


def test_skyclock_speed():
    t = [100.0]
    c = sun.SkyClock(at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC), speed=60, mono=lambda: t[0])
    a = c.now()
    t[0] += 10
    assert (c.now() - a).total_seconds() == 600


def test_skyclock_naive_is_local():
    c = sun.SkyClock(at="2026-12-07T12:00")
    n = c.now()
    assert (n.hour, n.minute) == (12, 0)
    assert n.tzinfo is not None


def test_skyclock_live_follows_wall():
    walls = iter([datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, 0, 5, tzinfo=UTC),
                  datetime(2026, 1, 1, 0, 9, tzinfo=UTC)])
    c = sun.SkyClock(wall=lambda: next(walls))
    assert c.now().minute == 5
    assert c.now().minute == 9
