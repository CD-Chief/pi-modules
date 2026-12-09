import json
import logging

import pytest

from modules import load_module
from runner.openmeteo import Sample

LOC = {"lat": 10.0, "lon": 20.0}     # made up; never from settings.local.json


class FakeFetcher:
    made = []

    def __init__(self, lat, lon):
        self.lat, self.lon = lat, lon
        self.started = self.stopped = False
        self.sample = None
        self.ok = self.fail = 0
        self.error = None
        FakeFetcher.made.append(self)

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def latest(self):
        return self.sample


@pytest.fixture(autouse=True)
def _clear():
    FakeFetcher.made.clear()


def _mod(**over):
    s = {"seed": 4, "weather_live": True, "location": LOC, "live_factory": FakeFetcher}
    s.update(over)
    return load_module("antfarm", s)


def test_start_builds_and_stop_stops():
    mod = _mod()
    mod.start()
    assert len(FakeFetcher.made) == 1
    f = FakeFetcher.made[0]
    assert f.started and (f.lat, f.lon) == (10.0, 20.0)
    assert mod.weather.live is f
    mod.new_world(5)
    assert len(FakeFetcher.made) == 1
    mod.stop()
    assert f.stopped


@pytest.mark.parametrize("over", [
    {"location": None},
    {"location": {"lat": 0.0, "lon": 0.0}},
    {"weather_live": False},
    {"sky_at": "2026-06-21T12:00"},
])
def test_no_fetcher(over):
    mod = _mod(**over)
    mod.start()
    assert FakeFetcher.made == [] and mod.fetcher is None
    mod.stop()


def test_stats_keys():
    mod = _mod()
    mod.start()
    s = mod.stats()
    assert {"wx_ok", "wx_fail", "wx_age"} <= set(s)
    mod.stop()


def test_source_change_logs(caplog):
    mod = _mod()
    mod.start()
    f = FakeFetcher.made[0]
    w = mod.weather
    caplog.set_level(logging.INFO, logger="farm")

    def feed(src):
        w.src = src
        mod._feed_weather()

    feed("sim")
    feed("live")
    feed("live")
    f.error = "URLError"
    feed("sim")
    feed("sim")
    feed("live")
    msgs = [r.getMessage() for r in caplog.records if r.name == "farm"]
    assert msgs == ["weather live", "weather offline (URLError)", "weather live"]
    mod.stop()


def test_live_sample_drives_weather():
    import datetime as dt
    mod = _mod()
    mod.start()
    now = dt.datetime.now().astimezone()
    FakeFetcher.made[0].sample = Sample(now.timestamp(), 95, 100, 5, 10, 20, None)
    mod.weather.update(now)
    assert mod.weather.src == "live" and mod.weather.state == "rain"
    mod.stop()


def test_parse_weather_sim():
    from main import parse_args
    assert parse_args(["--weather", "sim"]).weather == "sim"


def test_settings_weather(tmp_path, capsys):
    from runner.settings import load_settings
    assert load_settings(str(tmp_path / "none.json"))["weather"] == {"live": True}
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"weather": {"live": False}}))
    assert load_settings(str(p))["weather"]["live"] is False
    p.write_text(json.dumps({"weather": {"live": "no"}}))
    assert load_settings(str(p))["weather"]["live"] is True
    assert "weather.live" in capsys.readouterr().err
    p.write_text(json.dumps({"weather": 3}))
    assert load_settings(str(p))["weather"] == {"live": True}
