"""Wind (phase 11 block 4): the sway maths for plants and the drift of leaves and seed fluff.
Drawing only: nothing here touches the colony or its random stream, nothing is saved. The
drift runs on real time with its own random stream, as the rain does."""
import math
import random
import time

import pygame

from . import camera
from . import config as C
from .palette import FALLEN, WIND

TAU = 2 * math.pi
LEAF_SIZE, SETTLED_SIZE = (7, 4), (7, 3)
FADE_ALPHA = (255, 191, 128, 64)
KEY = (255, 0, 255)


def wind_step(wind):
    """0.0 under SWAY_MIN, else the wind rounded to SWAY_WIND_STEP (at least SWAY_MIN)."""
    if wind < C.SWAY_MIN:
        return 0.0
    return max(C.SWAY_MIN, round(wind / C.SWAY_WIND_STEP) * C.SWAY_WIND_STEP)


def phase(x):
    """A fixed phase 0..2 pi from a plant's column (no random stream)."""
    return ((int(x) * 2654435761) % 1000) / 1000.0 * TAU


def bend(amp, ph, k):
    """Downwind lean of a point in sway frame k: always between 0.2 and 1.0 of amp."""
    return amp * (0.6 + 0.4 * math.sin(TAU * k / C.SWAY_FRAMES + ph))


def stem_dx(stem, h_px, ws, k):
    """Sideways offset in frame px of the point h_px (up, vertical) above the stem's foot in
    frame k, as the
    flora painter bends it. 0 at the foot and with no wind step."""
    if ws <= 0 or k is None:
        return 0.0
    shrub = stem["src"][0] == "shrub"
    top = float(stem["p"]["h"]) if shrub else max(1.0, -stem["pts"][-1][1])
    f = (max(0.0, min(top, h_px)) / top) ** 2
    if shrub:
        amp = C.SWAY_PX * C.SWAY_SHRUB_K * ws
        return bend(amp, phase(2 * stem["p"]["x"] + 1), k) * f
    return bend(C.SWAY_PX * ws, phase(2 * stem["x"] + stem["bx"]), k) * f


def _light_idx(light):
    return max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))


def _dim(c, light):
    return tuple(int(v * light) for v in c)


class Sprites:
    """Leaf, fluff and settled sprites per light level, built once."""

    def __init__(self):
        self.cache = {}

    def get(self, light, autumn=False):
        """(leaves, fluff, settled): settled holds one list of fade steps per leaf colour; in
        autumn a settled leaf keeps its own colour."""
        i = _light_idx(light)
        got = self.cache.get((i, autumn))
        if got is None:
            f = i / C.LIGHT_LEVELS
            leaves = []
            for c in FALLEN if autumn else WIND["leaf"]:
                s = pygame.Surface(LEAF_SIZE)
                s.fill(KEY)
                s.set_colorkey(KEY)
                pygame.draw.ellipse(s, _dim(c, f), (0, 0) + LEAF_SIZE)
                leaves.append(s)
            fl = pygame.Surface((5, 5))
            fl.fill(KEY)
            fl.set_colorkey(KEY)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                fl.set_at((2 + dx, 2 + dy), _dim(WIND["fluff"], f))
            fl.set_at((2, 2), _dim(WIND["fluff_hi"], f))
            settled = [self._faded(_dim(c, f)) for c in (FALLEN if autumn else (WIND["settled"],))]
            if not autumn:
                settled *= len(leaves)
            got = self.cache[(i, autumn)] = (leaves, fl, settled)
        return got

    def _faded(self, color):
        steps = []
        for a in FADE_ALPHA:
            s = pygame.Surface(SETTLED_SIZE)
            s.fill(KEY)
            s.set_colorkey(KEY)
            pygame.draw.ellipse(s, color, (0, 0) + SETTLED_SIZE)
            if a < 255:
                s.set_alpha(a)
            steps.append(s)
        return steps


class Drift:
    """Leaves and seed fluff blown east across the view. Items are [x, y, kind, colour,
    wobble phase, t] in frame px of the world; kind is leaf, fluff or settled (t is then the
    time it settled)."""

    def __init__(self, seed, mono=time.monotonic):
        self.rng = random.Random(seed ^ 0xD71F)
        self.mono = mono
        self.items = []
        self.last = None
        self.next_at = None
        self.fade = {}
        self.sprites = Sprites()
        self.season = "summer"
        self.spots = []          # autumn: frame points of shrub leaves a leaf can fall from
        self.inview = (None, None, [])

    def set_season(self, name):
        """Clear the drift when winter comes or autumn ends."""
        if name != self.season and (name == "winter" or self.season == "autumn"):
            self.items = []
            self.fade = {}
            self.next_at = None
        self.season = name
        if name != "autumn":
            self.spots = []

    def _spots_in(self, view):
        if self.inview[0] is not self.spots or self.inview[1] != view:
            vx, vy, vw, vh = view
            got = [p for p in self.spots if vx <= p[0] < vx + vw and vy <= p[1] < vy + vh]
            self.inview = (self.spots, view, got)
        return self.inview[2]

    def air(self):
        return sum(1 for it in self.items if it[2] != "settled")

    def settled(self):
        return [it for it in self.items if it[2] == "settled"]

    def _fade_step(self, it, now):
        age = now - it[5] - C.LEAF_STAY_S
        if age <= 0:
            return 0
        return min(len(FADE_ALPHA) - 1, 1 + int(age / C.LEAF_FADE_S * (len(FADE_ALPHA) - 1)))

    def step(self, world, wind, view):
        """Move, spawn and settle. True when anything in the air moved or a fade step
        changed in the view, so the frame must be drawn."""
        vx, vy, vw, vh = view
        now = self.mono()
        move = self.last is None or now - self.last >= C.DRIFT_STEP_S - 1e-6
        dt = 0.0 if self.last is None else max(0.0, min(0.4, now - self.last))
        if move:
            self.last = now
        surf = world.surface
        S = C.SCALE
        edge = len(surf) * S
        redraw = False
        keep = []
        for it in self.items:
            kind = it[2]
            if kind == "settled":
                if now - it[5] > C.LEAF_STAY_S + C.LEAF_FADE_S:
                    continue
                st = self._fade_step(it, now)
                if self.fade.get(id(it)) != st:
                    self.fade[id(it)] = st
                    if vx - 8 <= it[0] <= vx + vw and vy - 8 <= it[1] <= vy + vh:
                        redraw = True
                keep.append(it)
                continue
            if not move:
                keep.append(it)
                continue
            if vx - 8 <= it[0] <= vx + vw and vy - 8 <= it[1] <= vy + vh:
                redraw = True                  # it was on screen: its old pixels need clearing
            ex, dn = C.LEAF_PX_S if kind == "leaf" else C.FLUFF_PX_S
            it[0] += ex * max(wind, 0.2) * dt
            it[1] += dn * dt
            it[4] += dt * 2.0
            it[1] += math.sin(it[4]) * 0.4 * min(dt, 0.2) / 0.2
            if it[0] >= edge or it[0] > vx + vw + camera.SCREEN_W:
                continue
            if kind == "leaf":
                x = int(it[0]) // S
                gy = S * int(surf[max(0, min(len(surf) - 1, x))])
                if it[1] >= gy - 2:
                    it[1], it[2], it[5] = gy - 1, "settled", now
                    self.fade[id(it)] = 0
            if vx - 8 <= it[0] <= vx + vw and vy - 8 <= it[1] <= vy + vh:
                redraw = True
            keep.append(it)
        self.items = keep
        # settled cap: oldest dropped
        sett = [it for it in self.items if it[2] == "settled"]
        if len(sett) > C.SETTLED_MAX:
            sett.sort(key=lambda it: it[5])
            drop = {id(it) for it in sett[:len(sett) - C.SETTLED_MAX]}
            self.items = [it for it in self.items if id(it) not in drop]
            redraw = True
        spots = self._spots_in(view) if self.season == "autumn" else []
        if self.season != "winter" and (spots or wind >= C.DRIFT_MIN):
            if self.next_at is None:
                self.next_at = now + self._next_gap(wind, spots)
            if now >= self.next_at and self.air() < C.DRIFT_MAX:
                if spots:
                    self._fall(spots)
                else:
                    self._spawn(world, view)
                self.next_at = now + self._next_gap(wind, spots)
        else:
            self.next_at = None
        self.fade = {k: v for k, v in self.fade.items() if any(id(it) == k for it in self.items)}
        return redraw

    def _gap(self, wind):
        return C.DRIFT_GAP_S * self.rng.uniform(0.5, 1.5) / max(wind, 0.1)

    def _next_gap(self, wind, spots):
        if spots:
            return C.LEAF_FALL_GAP_S * self.rng.uniform(0.5, 1.5) / (1 + 2 * wind)
        return self._gap(wind)

    def _fall(self, spots):
        x, y = self.rng.choice(spots)
        self.items.append([float(x), float(y), "leaf", self.rng.randrange(len(FALLEN)),
                           self.rng.uniform(0, TAU), 0.0])

    def _spawn(self, world, view):
        vx, vy, vw, vh = view
        S = C.SCALE
        surf = world.surface
        x0, x1 = max(0, vx // S), min(len(surf) - 1, (vx + vw) // S)
        rows = [S * int(surf[x]) for x in range(x0, x1 + 1)]
        top = min(rows)
        if not (vy <= top <= vy + vh):
            return
        lo, hi = max(vy, top - 150), max(vy, top - 20)
        y = self.rng.uniform(min(lo, hi), hi)
        if self.season == "autumn":
            kind, colors = "leaf", len(FALLEN)
        else:
            kind, colors = "fluff" if self.rng.random() < C.FLUFF_SHARE else "leaf", 3
        self.items.append([vx - 6.0, y, kind, self.rng.randrange(colors),
                           self.rng.uniform(0, TAU), 0.0])

    def draw(self, target, view, light):
        vx, vy, vw, vh = view
        now = self.mono()
        leaves, fluff, settled = self.sprites.get(light, self.season == "autumn")
        out = []
        for x, y, kind, ci, _, t in self.items:
            if not (vx - 8 <= x <= vx + vw and vy - 8 <= y <= vy + vh):
                continue
            if kind == "leaf":
                s = leaves[ci]
            elif kind == "fluff":
                s = fluff
            else:
                s = settled[ci][self._fade_step([0, 0, 0, 0, 0, t], now)]
            out.append((s, (int(x) - vx - s.get_width() // 2, int(y) - vy - s.get_height() // 2)))
        if out:
            target.blits(out, False)
