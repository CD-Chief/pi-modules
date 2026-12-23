"""Open-Meteo client: current weather for rounded coordinates, fetched in a daemon thread.
No key. Coordinates are rounded to 1 decimal before the request and never logged."""
import collections
import json
import threading
import time
import urllib.request

BASE = "https://api.open-meteo.com/v1/forecast"
MAX_BYTES = 64 * 1024

# WMO weather codes that mean rain: drizzle, rain, showers, thunder.
RAIN_CODES = frozenset((51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99))

Sample = collections.namedtuple("Sample", "t code cloud precip wind gust rain_at temp",
                            defaults=(None,))


def round_coord(v):
    return round(v, 1)


def url(lat, lon):
    return (f"{BASE}?latitude={round_coord(lat)}&longitude={round_coord(lon)}"
            "&current=weather_code,cloud_cover,precipitation,wind_speed_10m,wind_gusts_10m,"
            "temperature_2m"
            "&hourly=weather_code,precipitation&forecast_hours=3&timeformat=unixtime"
            "&wind_speed_unit=kmh")


def _num(d, key, kind=(int, float)):
    if not isinstance(d, dict):
        raise ValueError("not an object")
    v = d.get(key)
    if v is None or isinstance(v, bool) or not isinstance(v, kind):
        raise ValueError(f"bad or missing {key}")
    return v


def parse(data):
    """A Sample from a decoded reply; ValueError on any missing or wrong-typed key."""
    if not isinstance(data, dict):
        raise ValueError("not an object")
    cur = data.get("current")
    t = _num(cur, "time")
    code = _num(cur, "weather_code")
    if code != int(code):
        raise ValueError("bad weather_code")
    cloud = _num(cur, "cloud_cover")
    precip = _num(cur, "precipitation")
    wind = _num(cur, "wind_speed_10m")
    gust = _num(cur, "wind_gusts_10m")
    temp = cur.get("temperature_2m")
    if isinstance(temp, bool) or not isinstance(temp, (int, float)) or not -90 <= temp <= 60:
        temp = None
    rain_at = None
    hourly = data.get("hourly")
    if isinstance(hourly, dict):
        times, codes = hourly.get("time"), hourly.get("weather_code")
        if isinstance(times, list) and isinstance(codes, list):
            for ht, hc in zip(times, codes):
                if isinstance(ht, (int, float)) and hc in RAIN_CODES and ht >= t:
                    rain_at = float(ht)
                    break
    return Sample(float(t), int(code), float(cloud), float(precip), float(wind),
                  float(gust), rain_at, None if temp is None else float(temp))


def _urlopen(u, timeout):
    req = urllib.request.Request(u, headers={"User-Agent": "pi-modules"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(MAX_BYTES)


class Fetcher:
    def __init__(self, lat, lon, opener=None, wall=time.time, fetch_s=900, retry_s=300,
                 timeout=10):
        self._url = url(lat, lon)
        self.opener = opener or _urlopen
        self.wall = wall
        self.fetch_s = fetch_s
        self.retry_s = retry_s
        self.timeout = timeout
        self.sample = None
        self.ok = 0
        self.fail = 0
        self.error = None
        self._stop = threading.Event()
        self._thread = None

    def fetch_once(self):
        """One fetch and parse. Never raises; True on a good sample."""
        try:
            raw = self.opener(self._url, self.timeout)
            sample = parse(json.loads(raw))
        except Exception as exc:
            self.fail += 1
            self.error = type(exc).__name__
            return False
        self.sample = sample
        self.ok += 1
        self.error = None
        return True

    def _run(self):
        while not self._stop.is_set():
            good = self.fetch_once()
            self._stop.wait(self.fetch_s if good else self.retry_s)

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="openmeteo", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(1.0)

    def alive(self):
        return self._thread is not None and self._thread.is_alive()

    def latest(self):
        return self.sample
