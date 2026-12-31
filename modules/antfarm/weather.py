"""Simulated weather: a day plan of states drawn from the seed and the local date, eased into
cover, gloom, rain, wind and soil wetness on the sky clock. Not saved."""
import datetime
import math
import random

from runner.openmeteo import RAIN_CODES

from . import config as C

_plans = {}


def _pick(rng, weights):
    r = rng.random() * sum(weights.values())
    for k, w in weights.items():
        r -= w
        if r < 0:
            return k
    return k


def day_plan(seed, day):
    """Segments (state, start_h, end_h, strength) covering 0 to 24 h of `day`."""
    key = (seed, day)
    plan = _plans.get(key)
    if plan is not None:
        return plan
    rng = random.Random(f"{seed}:{day.isoformat()}")
    state = _pick(rng, C.WEATHER_START)
    t = 0.0
    plan = []
    while t < 24.0:
        lo, hi = C.WEATHER_DUR_H[state]
        end = min(24.0, t + rng.uniform(lo, hi))
        s = C.WEATHER_STRENGTH.get(state)
        strength = round(rng.uniform(*s), 2) if s else 0.0
        plan.append((state, t, end, strength))
        t = end
        state = _pick(rng, C.WEATHER_NEXT[state])
    plan = tuple(plan)
    while len(_plans) >= 2:
        _plans.pop(next(iter(_plans)))
    _plans[key] = plan
    return plan


def segment_at(seed, when):
    """(segment, next_segment) for a local datetime; the next may be the next day's first."""
    day = when.date()
    h = when.hour + when.minute / 60 + (when.second + when.microsecond / 1e6) / 3600
    plan = day_plan(seed, day)
    for i, seg in enumerate(plan):
        if seg[1] <= h < seg[2]:
            break
    else:
        i = len(plan) - 1
    if i + 1 < len(plan):
        return plan[i], plan[i + 1]
    return plan[i], day_plan(seed, day + datetime.timedelta(days=1))[0]


def sim_temp(seed, when, lat=None, rain=0.0):
    """Simulated air temperature (C) at a local datetime: a month table (shifted half a year
    south of the equator), a day curve (low 05:00, high 15:00), a seeded offset per day, and
    a drop in rain. Deterministic."""
    lat = C.TEMP_LAT if lat is None else lat
    day = when.date()
    m = C.TEMP_MONTH_C
    pos = (day.month - 1) + (day.day - 1) / 30.0 - 0.5      # month centres at .5
    if lat < 0:
        pos += 6.0
    i = int(pos // 1)
    f = pos - i
    base = m[i % 12] * (1 - f) + m[(i + 1) % 12] * f
    h = when.hour + when.minute / 60 + when.second / 3600
    if h < 5.0:
        h += 24.0
    if h <= 15.0:
        curve = -math.cos(math.pi * (h - 5.0) / 10.0)
    else:
        curve = math.cos(math.pi * (h - 15.0) / 14.0)
    jit = random.Random(f"{seed}:t:{day.isoformat()}").uniform(*C.TEMP_DAY_JITTER)
    return base + C.TEMP_DAY_AMP * curve + jit - C.TEMP_RAIN_DROP * rain


def _clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def _toward(v, target, step):
    if v < target:
        return min(target, v + step)
    return max(target, v - step)


def live_state(sample):
    """(state, strength) for an Open-Meteo sample."""
    if sample.code in RAIN_CODES:
        if sample.code in C.LIVE_THUNDER:
            strength = 1.0
        elif sample.code in C.LIVE_DRIZZLE:
            strength = 0.3
        else:
            strength = _clamp(0.3 + sample.precip / 4, 0.3, 1.0)
        return "rain", round(strength, 2)
    if sample.wind >= C.LIVE_WIND_KMH or sample.gust >= C.LIVE_GUST_KMH:
        k = max((sample.wind - 20) / 30, (sample.gust - 30) / 40)
        return "wind", round(_clamp(k, 0.5, 1.0), 2)
    if sample.code in C.LIVE_CLOUDY_CODES or sample.cloud >= C.LIVE_CLOUDY_PCT:
        return "cloudy", 0.0
    return "clear", 0.0


def _look(state, strength, rain_left):
    """(cover, gloom, rain, wind) for a state; clouds build up when rain is rain_left s away."""
    cover, gloom = C.WEATHER_LOOK[state]
    rain = strength if state == "rain" else 0.0
    wind = strength if state == "wind" else (0.15 * strength if state == "rain" else 0.0)
    if state == "cloudy" and rain_left is not None and 0 <= rain_left < C.PRE_RAIN_S:
        k = 1 - rain_left / C.PRE_RAIN_S
        rc, rg = C.WEATHER_LOOK["rain"]
        cover += (rc - cover) * k
        gloom += (rg - gloom) * k
    return cover, gloom, rain, wind


class Weather:
    def __init__(self, seed, fixed=None, live=None, lat=None, water=False):
        self.seed = seed
        self.water = water       # --water: hold the soil wet
        self.lat = lat
        self.temp = None
        self.temp_src = "sim"
        self.fixed = fixed
        self.live = live
        self.age = None          # s since the live sample at the last targets(), or None
        self.state = fixed or "clear"
        self.strength = 0.0
        self.src = "fixed" if fixed else "sim"
        self.cover = self.gloom = self.rain = self.wind = self.wet = 0.0
        self.last = None

    def _live_sample(self, when):
        if self.fixed or self.live is None:
            return None
        sample = self.live.latest()
        if sample is None:
            self.age = None
            return None
        age = when.timestamp() - sample.t
        self.age = age
        if -C.LIVE_SKEW_S < age < C.LIVE_STALE_S:
            return sample
        return None

    def targets(self, when):
        """(state, strength, cover, gloom, rain, wind) the weather moves toward at `when`."""
        sample = self._live_sample(when)
        rain_left = None
        if self.fixed:
            state = self.fixed
            strength = C.WEATHER_FIXED_STRENGTH.get(state, 0.0)
            self.src = "fixed"
        elif sample is not None:
            state, strength = live_state(sample)
            if sample.rain_at is not None:
                rain_left = sample.rain_at - when.timestamp()
            self.src = "live"
        else:
            seg, nxt = segment_at(self.seed, when)
            state, strength = seg[0], seg[3]
            if nxt[0] == "rain":
                start = datetime.datetime.combine(when.date(), datetime.time(), when.tzinfo) \
                    + datetime.timedelta(hours=seg[2])
                rain_left = (start - when).total_seconds()
            self.src = "sim"
        if sample is not None and sample.temp is not None:
            self.temp, self.temp_src = sample.temp, "live"
        else:
            self.temp, self.temp_src = sim_temp(self.seed, when, self.lat, self.rain), "sim"
        return (state, strength) + _look(state, strength, rain_left)

    def update(self, when):
        """Move toward the targets at `when`. True when any value changed."""
        state, strength, cover, gloom, rain, wind = self.targets(when)
        old = (self.state, self.strength, self.cover, self.gloom, self.rain, self.wind, self.wet)
        self.state, self.strength = state, strength
        if self.last is None or self.fixed:
            self.cover, self.gloom, self.rain, self.wind = cover, gloom, rain, wind
            self.wet = 1.0 if rain > 0 else 0.0
        else:
            dt = _clamp((when - self.last).total_seconds(), 0.0, 3600.0)
            step = dt / C.WEATHER_EASE_S
            self.cover = _toward(self.cover, cover, step)
            self.gloom = _toward(self.gloom, gloom, step)
            self.rain = _toward(self.rain, rain, step)
            self.wind = _toward(self.wind, wind, step)
            if self.rain > 0.05:
                self.wet = _clamp(self.wet + self.rain * dt / C.WET_UP_S)
            else:
                self.wet = _clamp(self.wet - dt / C.WET_DRY_S)
        if self.water:
            self.wet = 1.0
        self.last = when
        return old != (self.state, self.strength, self.cover, self.gloom, self.rain,
                       self.wind, self.wet)

    def stats(self):
        return {"weather": self.state, "weather_src": self.src, "rain": round(self.rain, 2),
                "wind": round(self.wind, 2), "cover": round(self.cover, 2),
                "wet": round(self.wet, 2),
                "temp_c": round(self.temp, 1) if self.temp is not None else 0.0,
                "wx_ok": getattr(self.live, "ok", 0) if self.live else 0,
                "wx_fail": getattr(self.live, "fail", 0) if self.live else 0,
                "wx_age": int(self.age) if (self.live and self.age is not None) else -1}
