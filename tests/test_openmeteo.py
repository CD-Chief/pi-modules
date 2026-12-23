import json
import threading
import time
import urllib.error

import pytest

from runner import openmeteo as om


def reply(code=3, cloud=80, precip=0.0, wind=10.0, gust=20.0, hourly=None):
    d = {"current": {"time": 1000, "weather_code": code, "cloud_cover": cloud,
                     "precipitation": precip, "wind_speed_10m": wind,
                     "wind_gusts_10m": gust}}
    d["hourly"] = hourly or {"time": [1000, 4600, 8200], "weather_code": [3, 3, 3],
                             "precipitation": [0, 0, 0]}
    return d


def test_url_rounds():
    u = om.url(51.4789, -0.0123)
    assert "latitude=51.5&" in u
    assert "longitude=-0.0&" in u or "longitude=0.0&" in u
    assert "51.47" not in u and "0123" not in u
    assert u.startswith("https://api.open-meteo.com/v1/forecast?")


def test_parse():
    s = om.parse(reply())
    assert s == om.Sample(1000.0, 3, 80.0, 0.0, 10.0, 20.0, None)


def test_rain_at_first_rain_hour():
    s = om.parse(reply(hourly={"time": [1000, 4600, 8200], "weather_code": [3, 61, 95],
                               "precipitation": [0, 1, 2]}))
    assert s.rain_at == 4600.0


@pytest.mark.parametrize("bad", [
    {},
    {"current": None},
    reply(code=None),
    reply(code="3"),
    reply(cloud=None),
    [1, 2],
])
def test_parse_bad(bad):
    with pytest.raises(ValueError):
        om.parse(bad)


def test_fetch_once_errors_keep_sample():
    good = json.dumps(reply()).encode()
    plan = [good, urllib.error.URLError("x"), TimeoutError(), OSError(), b"not json",
            json.dumps({"current": {}}).encode()]

    def opener(u, timeout):
        r = plan.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    f = om.Fetcher(1, 2, opener=opener)
    assert f.fetch_once() is True and f.error is None
    first = f.latest()
    names = []
    for _ in range(5):
        assert f.fetch_once() is False
        names.append(f.error)
        assert f.latest() is first
    assert f.ok == 1 and f.fail == 5
    assert names == ["URLError", "TimeoutError", "OSError", "JSONDecodeError", "ValueError"]


def test_thread_start_stop():
    hit = threading.Event()

    def opener(u, timeout):
        hit.set()
        return json.dumps(reply()).encode()

    f = om.Fetcher(1, 2, opener=opener)
    f.start()
    assert hit.wait(2)
    t0 = time.monotonic()
    f.stop()
    assert time.monotonic() - t0 < 2
    assert not f.alive()


def test_thread_refetches():
    f = om.Fetcher(1, 2, opener=lambda u, t: json.dumps(reply()).encode(), fetch_s=0.01)
    f.start()
    deadline = time.monotonic() + 2
    while f.ok < 2 and time.monotonic() < deadline:
        time.sleep(0.01)
    f.stop()
    assert f.ok >= 2


def test_parse_temp():
    d = reply()
    assert om.parse(d).temp is None
    d["current"]["temperature_2m"] = 18.5
    assert om.parse(d).temp == 18.5
    d["current"]["temperature_2m"] = "warm"
    assert om.parse(d).temp is None
    d["current"]["temperature_2m"] = True
    assert om.parse(d).temp is None
    assert "temperature_2m" in om.url(50.0, 8.0)
