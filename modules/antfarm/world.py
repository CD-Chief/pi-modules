"""World grid: terrain materials, shading and dig."""
import math
import random

import numpy as np

from . import config as C

AIR, GRASS, TOPSOIL, DIRT, CLAY, STONE, TUNNEL = range(7)

# Number of colour variants per material (shade values stay below this).
VARIANTS = {AIR: 1, GRASS: 2, TOPSOIL: 2, DIRT: 3, CLAY: 2, STONE: 2, TUNNEL: 1}


class World:
    def __init__(self, seed):
        self.seed = seed
        rng = random.Random(seed)
        self.dirty = set()
        self.surface = self._make_surface(rng)
        self.cells = self._make_cells(rng)
        self._place_stones(rng)
        self.shade = self._make_shade(rng)
        self.open = bytearray(C.GRID_W * C.GRID_H)
        flat = ((self.cells == AIR) | (self.cells == TUNNEL)).astype(np.uint8).ravel()
        self.open[:] = flat.tobytes()

    # Construction

    def _make_surface(self, rng):
        w, h = C.GRID_W, C.GRID_H
        phases = [rng.random() * 6 for _ in range(3)]
        top = C.SURFACE_MID * h
        lo = int(math.ceil(C.SURFACE_MIN * h))
        hi = int(math.floor(C.SURFACE_MAX * h))
        raw = []
        for x in range(w):
            f = x / w
            v = top + h * (0.035 * math.sin(f * 6.3 + phases[0])
                           + 0.02 * math.sin(f * 17 + phases[1])
                           + 0.008 * math.sin(f * 41 + phases[2]))
            raw.append(min(hi, max(lo, int(round(v)))))
        s = raw[:]
        step = C.MAX_STEP
        for x in range(1, w):
            s[x] = min(max(s[x], s[x - 1] - step), s[x - 1] + step)
        for x in range(w - 2, -1, -1):
            s[x] = min(max(s[x], s[x + 1] - step), s[x + 1] + step)
        return s

    def _wave(self, rng, amp):
        w = C.GRID_W
        p1, p2 = rng.random() * 6, rng.random() * 6
        return [amp * (0.6 * math.sin(x / w * 9 + p1) + 0.4 * math.sin(x / w * 23 + p2))
                for x in range(w)]

    def _make_cells(self, rng):
        w, h = C.GRID_W, C.GRID_H
        cells = np.zeros((h, w), dtype=np.uint8)
        top_wave = self._wave(rng, C.TOPSOIL_WAVE)
        clay_wave = self._wave(rng, C.CLAY_WAVE)
        for x in range(w):
            s = self.surface[x]
            top_end = s + 1 + max(1, int(round(C.TOPSOIL_DEPTH + top_wave[x])))
            clay_from = max(top_end + 1, int(round(C.CLAY_START * h + clay_wave[x])))
            top_end = min(top_end, h)
            clay_from = min(clay_from, h)
            cells[s, x] = GRASS
            cells[s + 1:top_end, x] = TOPSOIL
            cells[top_end:clay_from, x] = DIRT
            cells[clay_from:, x] = CLAY
        return cells

    def _place_stones(self, rng):
        w, h = C.GRID_W, C.GRID_H
        lo, hi = C.STONE_RADIUS
        soil = (self.cells == DIRT) | (self.cells == CLAY)
        for _ in range(C.STONE_COUNT):
            cx = rng.randrange(w)
            cy = rng.randrange(h)
            r = rng.uniform(lo, hi)
            x0, x1 = max(0, int(cx - r) - 1), min(w, int(cx + r) + 2)
            y0, y1 = max(0, int(cy - r) - 1), min(h, int(cy + r) + 2)
            ys, xs = np.ogrid[y0:y1, x0:x1]
            blob = ((xs - cx) ** 2 + (ys - cy) ** 2 <= r * r) & soil[y0:y1, x0:x1]
            self.cells[y0:y1, x0:x1][blob] = STONE

    def _make_shade(self, rng):
        gen = np.random.default_rng(rng.getrandbits(64))
        shade = np.zeros(self.cells.shape, dtype=np.uint8)
        for mat, n in VARIANTS.items():
            if n <= 1:
                continue
            mask = self.cells == mat
            count = int(mask.sum())
            if mat == DIRT:
                vals = np.where(gen.random(count) < 0.82, 0, gen.integers(0, n, count))
            else:
                vals = gen.integers(0, n, count)
            shade[mask] = vals
        return shade

    # Access

    def in_bounds(self, x, y):
        return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H

    def material(self, x, y):
        return int(self.cells[y, x])

    def is_open(self, x, y):
        return self.in_bounds(x, y) and int(self.cells[y, x]) in (AIR, TUNNEL)

    def is_solid(self, x, y):
        return self.in_bounds(x, y) and not self.open[y * C.GRID_W + x]

    def dig(self, x, y):
        """Turn soil into TUNNEL. Returns the old material, or None if refused."""
        if not self.in_bounds(x, y):
            return None
        old = int(self.cells[y, x])
        if old not in (TOPSOIL, DIRT, CLAY):
            return None
        self.cells[y, x] = TUNNEL
        self.open[y * C.GRID_W + x] = 1
        self.shade[y, x] = 0
        self.dirty.add((x, y))
        return old
