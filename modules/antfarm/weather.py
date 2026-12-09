"""Simulated weather: a day plan of states drawn from the seed and the local date, eased into
cover, gloom, rain, wind and soil wetness on the sky clock. Not saved."""
import datetime
import random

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


def _clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def _toward(v, target, step):
    if v < target:
        return min(target, v + step)
    return max(target, v - step)


class Weather:
    def __init__(self, seed, fixed=None):
        self.seed = seed
        self.fixed = fixed
        self.state = fixed or "clear"
        self.strength = 0.0
        self.src = "fixed" if fixed else "sim"
        self.cover = self.gloom = self.rain = self.wind = self.wet = 0.0
        self.last = None

    def targets(self, when):
        """(state, strength, cover, gloom, rain, wind) the weather moves toward at `when`."""
        if self.fixed:
            state = self.fixed
            strength = C.WEATHER_FIXED_STRENGTH.get(state, 0.0)
            nxt = None
            seg_end = None
        else:
            seg, nxt = segment_at(self.seed, when)
            state, strength, seg_end = seg[0], seg[3], seg[2]
        cover, gloom = C.WEATHER_LOOK[state]
        rain = strength if state == "rain" else 0.0
        wind = strength if state == "wind" else (0.15 * strength if state == "rain" else 0.0)
        if state == "cloudy" and nxt is not None and nxt[0] == "rain":
            start = datetime.datetime.combine(when.date(), datetime.time(), when.tzinfo) \
                + datetime.timedelta(hours=seg_end)
            left = (start - when).total_seconds()
            if 0 <= left < C.PRE_RAIN_S:
                k = 1 - left / C.PRE_RAIN_S
                rc, rg = C.WEATHER_LOOK["rain"]
                cover += (rc - cover) * k
                gloom += (rg - gloom) * k
        return state, strength, cover, gloom, rain, wind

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
        self.last = when
        return old != (self.state, self.strength, self.cover, self.gloom, self.rain,
                       self.wind, self.wet)

    def stats(self):
        return {"weather": self.state, "weather_src": self.src, "rain": round(self.rain, 2),
                "wind": round(self.wind, 2), "cover": round(self.cover, 2),
                "wet": round(self.wet, 2)}
