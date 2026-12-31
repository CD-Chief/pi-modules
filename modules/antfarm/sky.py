"""Sky: gradient from the sun's elevation, stars, clouds and a weather hook."""
import random
import time

import pygame

from runner import sun

from . import config as C
from .palette import SEASON_DAY, SKY


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def sky_colors(elev, morning, day=None):
    """(top, low) colours for a sun elevation in degrees; day replaces the full-day colours."""
    keys = [(-18, SKY["night"]), (-6, SKY["twilight"]),
            (0, SKY["sunrise"] if morning else SKY["sunset"]), (8, SKY["day"] if day is None else day)]
    if elev <= keys[0][0]:
        return keys[0][1]
    if elev >= keys[-1][0]:
        return keys[-1][1]
    for (e0, c0), (e1, c1) in zip(keys, keys[1:]):
        if e0 <= elev <= e1:
            t = (elev - e0) / (e1 - e0)
            return mix(c0[0], c1[0], t), mix(c0[1], c1[1], t)


def daylight(elev):
    return _clamp((elev + 6) / 14, 0.0, 1.0)


def star_amount(elev):
    return _clamp((-4 - elev) / 8, 0.0, 1.0)


def ground_light(elev):
    light = 1 - C.NIGHT_GROUND_DIM * (1 - daylight(elev))
    return round(light * C.LIGHT_LEVELS) / C.LIGHT_LEVELS


CLOUDKEY = (255, 0, 255)


class Cloud:
    def __init__(self, rng):
        self.w = int(rng.randint(*C.CLOUD_W))
        self.y = rng.randint(*C.CLOUD_Y)
        self.speed = rng.uniform(*C.CLOUD_SPEED)
        self.x = rng.uniform(-self.w, C.GRID_W)
        self.ix = int(self.x)
        self.sprite = None

    def build(self, color, under):
        """Style B: rounded body with two top puffs and a shaded underside
        line in `under`, opaque on a colorkey."""
        w = self.w
        u = max(2, round(w / 8))
        spr = pygame.Surface((w, u * 3))
        spr.fill(CLOUDKEY)
        spr.set_colorkey(CLOUDKEY)
        spr.fill(color, (2, u, w - 4, 2 * u))
        spr.fill(color, (0, u + 1, w, 2 * u - 2))
        spr.fill(color, (round(0.15 * w), 1, round(0.3 * w), u))
        spr.fill(color, (round(0.4 * w), 0, round(0.3 * w), u + 1))
        spr.fill(under, (2, 3 * u - 1, w - 4, 1))
        self.sprite = spr


class Sky:
    def __init__(self, seed, location, clock, mono=time.monotonic, weather=None, water=False):
        self.weather = weather
        self.water = water           # --water: hold the dew at 1.0
        self.dew = 0.0               # 0 to 1, forms before a calm dry sunrise
        self._dew_when = None
        self.wind = 0.0
        self.season = "summer"
        self.lat, self.lon = location
        self.clock = clock
        self.mono = mono
        rng = random.Random(seed)
        self.stars = [(rng.randrange(C.GRID_W), rng.randrange(C.SKY_H - 6),
                       1.0 if rng.random() < 0.3 else 0.6) for _ in range(C.STAR_COUNT)]
        self.clouds = [Cloud(rng) for _ in range(C.MAX_CLOUDS)]
        self.cloud_count = round(C.DEFAULT_CLOUD_COVER * C.MAX_CLOUDS)
        self.cloud_color = None
        self.cloud_under = None
        self._last_move = mono()
        self.surface = pygame.Surface((C.GRID_W, C.SKY_H))
        self.elev = 0.0
        self.morning = True
        self.light = 1.0
        self.gloom = 0.0
        self._key = None
        self._next = None

    def set_season(self, name):
        """The season's day colours; the next refresh recomputes."""
        if name != self.season:
            self.season = name
            self._next = None

    def refresh(self, force=False):
        now = self.mono()
        if not force and self._next is not None and now < self._next:
            return False
        self._next = now + C.SKY_UPDATE_S
        when = self.clock.now()
        self.elev = sun.solar_elevation(when, self.lat, self.lon)
        self.morning = sun.is_morning(when, self.lon)
        self.light = ground_light(self.elev)
        if self.weather is not None:
            self.weather.update(when)
            w = self.weather
            self._apply(w.cover, round(w.gloom / C.GLOOM_STEP) * C.GLOOM_STEP, w.wind)
            self._step_dew(when)
        if self.water:
            self.dew = 1.0
        top, low = sky_colors(self.elev, self.morning, SEASON_DAY.get(self.season))
        stars = round(star_amount(self.elev), 3)
        key = (top, low, stars, self.gloom, self.cloud_count)
        if key == self._key:
            return False
        self._key = key
        self._build(top, low, stars)
        return True

    def _step_dew(self, when):
        """Move the dew toward its target on the sky clock; the first step jumps there."""
        w = self.weather
        target = 1.0 if (self.morning and self.elev < C.DEW_DRY_ELEV and w.cover <= C.DEW_COVER
                         and w.rain <= 0.05 and w.wind < C.SWAY_MIN) else 0.0
        if self._dew_when is None:
            self.dew = target
        else:
            dt = _clamp((when - self._dew_when).total_seconds(), 0.0, 3600.0)
            if target > self.dew:
                self.dew = min(target, self.dew + dt / C.DEW_FORM_S)
            else:
                self.dew = max(target, self.dew - dt / C.DEW_DRY_S)
        self._dew_when = when
        if w.wind >= C.SWAY_MIN:
            self.dew = 0.0

    def _build(self, top, low, stars):
        if self.gloom:
            g = 0.6 * self.gloom
            top, low = mix(top, SKY["gloom"], g), mix(low, SKY["gloom"], g)
        self.top, self.low = top, low
        color = mix(low, SKY["cloud"], 0.35 + 0.5 * daylight(self.elev))
        if self.gloom:
            color = mix(color, SKY["rain_cloud"], 0.8 * self.gloom)
        under = mix(color, top, 0.35)
        if (color, under) != (self.cloud_color, self.cloud_under):
            self.cloud_color, self.cloud_under = color, under
            for c in self.clouds:
                c.build(color, under)
        surf = self.surface
        rows = []
        for y in range(C.SKY_H):
            col = mix(top, low, y / C.SKY_H)
            rows.append(col)
            surf.fill(col, (0, y, C.GRID_W, 1))
        if stars > 0:
            for x, y, b in self.stars:
                surf.set_at((x, y), mix(rows[y], SKY["star"], stars * b))

    def _apply(self, cover, gloom, wind=0.0):
        """Set cloud count, gloom and wind (all 0..1) without a refresh."""
        self.cloud_count = round(_clamp(cover, 0.0, 1.0) * C.MAX_CLOUDS)
        self.gloom = round(_clamp(gloom, 0.0, 1.0), 4)
        self.wind = _clamp(wind, 0.0, 1.0)

    def set_weather(self, cover=C.DEFAULT_CLOUD_COVER, gloom=0.0, wind=0.0):
        """Weather hook: cloud cover, gloom and wind, all 0..1."""
        old = self.gloom
        self._apply(cover, gloom, wind)
        if self.gloom != old:
            self._key = None
            self.refresh(force=True)

    def visible_clouds(self):
        return self.clouds[:self.cloud_count]

    def move(self, x_range=None):
        """Drift clouds by real time. True when a visible cloud changed cell; with x_range
        (x0, x1) in cells, only a cloud that touches that range before or after counts."""
        now = self.mono()
        dt = now - self._last_move
        self._last_move = now
        for c in self.clouds:
            c.x += c.speed * dt * (1 + C.WIND_CLOUD_K * self.wind)
            if c.x >= C.GRID_W:
                c.x = -c.w + (c.x - C.GRID_W) % (C.GRID_W + c.w)
        changed = False
        for i, c in enumerate(self.clouds):
            ix = int(c.x)
            if ix != c.ix:
                seen = i < self.cloud_count and (
                    x_range is None or (c.ix < x_range[1] and c.ix + c.w > x_range[0])
                    or (ix < x_range[1] and ix + c.w > x_range[0]))
                c.ix = ix
                changed = changed or seen
        return changed
