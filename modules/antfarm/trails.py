"""Trail pheromone: a grid that foragers lay on the way home, that fades and spreads.

No pygame here. Only the band above ground is stepped (trail is laid above ground only),
and within it only a box around the cells that hold trail (plus one cell for the spread).
"""
import math
import time

import numpy as np

from . import config as C


def line(x0, y0, x1, y1):
    """Cells of the line from (x0, y0) to (x1, y1), both ends included (Bresenham)."""
    out = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        out.append((x, y))
        if x == x1 and y == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def follow_p(c, hunger, liberty):
    """Chance to follow a trail of strength c (Deneubourg), raised by hunger, lowered by
    liberty."""
    cn = c ** C.PHER_N
    base = cn / (cn + C.PHER_K ** C.PHER_N) if cn > 0 else 0.0
    return base * (C.PHER_HUNGER_MIN + (1 - C.PHER_HUNGER_MIN) * hunger) * (1 - liberty)


class Trails:
    def __init__(self, world):
        self.world = world
        self.grid = np.zeros((C.GRID_H, C.GRID_W), np.float32)
        self.acc = 0.0
        self.empty = True
        self.ms = 0.0
        self.steps = 0          # bumped on every grid step (the overlay rebuilds on it)
        self.band = 0
        self.rain = 0.0         # eased rain of the last step (washes the trail faster)
        self.box = None         # (x0, y0, x1, y1), end exclusive: every cell with trail is in it
        self._mask()

    def _mask(self):
        """Band and above-ground mask from the world's surface; cells left outside the new
        band are zeroed so nothing lies outside the stepped rows."""
        w = self.world
        self.rev = getattr(w, "surface_rev", 0)
        band = min(C.GRID_H, max(w.surface) + 1)
        if band < self.band:
            self.grid[band:self.band] = 0.0
        rows = np.arange(band).reshape(band, 1)
        self.band = band
        self.above = (rows < np.asarray(w.surface).reshape(1, C.GRID_W)).astype(np.uint8)

    def lay(self, x, y, amount):
        if amount <= 0 or not (0 <= x < C.GRID_W and 0 <= y < C.GRID_H):
            return
        self.grid[y, x] = min(C.PHER_MAX, float(self.grid[y, x]) + amount)
        self.empty = False
        b = self.box
        self.box = (x, y, x + 1, y + 1) if b is None else (
            min(b[0], x), min(b[1], y), max(b[2], x + 1), max(b[3], y + 1))

    def at(self, x, y):
        if 0 <= x < C.GRID_W and 0 <= y < C.GRID_H:
            return float(self.grid[y, x])
        return 0.0

    def step(self, dt, rain=0.0):
        """Fade and spread; rain (eased, 0 to 1) washes the trail away faster."""
        self.rain = rain
        if getattr(self.world, "surface_rev", 0) != self.rev:
            self._mask()
        self.acc += dt
        if self.empty:
            self.acc = min(self.acc, C.PHER_STEP_S)
            return
        t0 = time.perf_counter()
        while self.acc >= C.PHER_STEP_S and not self.empty:
            self.acc -= C.PHER_STEP_S
            self._step()
        self.ms += (time.perf_counter() - t0) * 1000.0

    def _step(self):
        """One fade and spread step over the box grown by one cell (spread reaches one cell
        per step), clipped to the band and the grid; the box then shrinks to the cells that
        still hold trail."""
        band = self.band
        b = self.box
        if b is None:
            self.empty = True
            return
        x0, y0 = max(0, b[0] - 1), max(0, b[1] - 1)
        x1, y1 = min(C.GRID_W, b[2] + 1), min(band, b[3] + 1)
        if y1 <= y0:
            self.box = None
            self.empty = True
            return
        g = self.grid[y0:y1, x0:x1]
        half = C.PHER_HALF_S / (1.0 + C.PHER_RAIN_WASH * self.rain)
        g *= np.float32(0.5 ** (C.PHER_STEP_S / half))
        s = C.PHER_SPREAD
        if s:
            nb = np.zeros_like(g)
            nb[1:, :] += g[:-1, :]
            nb[:-1, :] += g[1:, :]
            nb[:, 1:] += g[:, :-1]
            nb[:, :-1] += g[:, 1:]
            g *= np.float32(1 - s)
            g += np.float32(s * 0.25) * nb
        walk = np.frombuffer(self.world.walk, np.uint8).reshape(C.GRID_H, C.GRID_W)
        g *= walk[y0:y1, x0:x1] & self.above[y0:y1, x0:x1]
        g[g < C.PHER_FLOOR] = 0.0
        rows = np.flatnonzero(g.any(axis=1))
        if len(rows) == 0:
            self.box = None
            self.empty = True
        else:
            cols = np.flatnonzero(g.any(axis=0))
            self.box = (x0 + int(cols[0]), y0 + int(rows[0]),
                        x0 + int(cols[-1]) + 1, y0 + int(rows[-1]) + 1)
            self.empty = False
        self.steps += 1

    @staticmethod
    def fade_s():
        """Sim s for PHER_MAX to decay below PHER_SENSE, plus one step."""
        return C.PHER_HALF_S * math.log2(C.PHER_MAX / C.PHER_SENSE) + C.PHER_STEP_S

    def stats(self):
        return {"trail_max": round(float(self.grid.max()), 2),
                "trail_cells": int((self.grid >= C.PHER_SENSE).sum()),
                "trail_ms": round(self.ms, 1)}
