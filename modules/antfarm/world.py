"""World grid: terrain materials, shading and dig."""
import base64
import math
import random
import zlib
from array import array

import numpy as np

from . import config as C

AIR, GRASS, TOPSOIL, DIRT, CLAY, STONE, TUNNEL, SPOIL = range(8)
HOLLOW = 9                # a sealed hollow (phase 18); 8 is edges.LINE

# Number of colour variants per material (shade values stay below this).
VARIANTS = {AIR: 1, GRASS: 2, TOPSOIL: 2, DIRT: 3, CLAY: 2, STONE: 2, TUNNEL: 1, SPOIL: 3}

# Spoil keeps the shade of the layer it came from.
SPOIL_SHADE = {GRASS: 0, TOPSOIL: 0, DIRT: 1, CLAY: 2}
SPOIL_DIG = 100           # dig() returns SPOIL_DIG + shade for spoil
UNKNOWN = array("h", [-1] * 5)     # see World.move_mask
DIGGABLE = (GRASS, TOPSOIL, DIRT, CLAY, SPOIL, HOLLOW)


class World:
    def __init__(self, seed, pin=None, origin=0):
        """pin=(x0, values[, ends]): the surface columns x0 ... are set to values (see
        _make_surface); used when an older, smaller world is carried into this one.
        origin: the column where the hill and layer curves start (a carried world's x0, so
        the land around it continues the old world's own curves)."""
        self.seed = seed
        self.origin = origin
        rng = random.Random(seed)
        self.dirty = set()
        self.surface = self._make_surface(rng, pin)
        self.cells = self._make_cells(rng)
        self._place_stones(rng)
        self.shade = self._make_shade(rng)
        self.version = 0
        self.surface_rev = 0
        self.hollows = []         # old hollows (hollows.py) and worm tunnels (earthworm.py)
        self.worms = False        # earthworms may come
        self._make_hard()
        self._derive()

    def _make_hard(self):
        """Hard bands over rows and a column wobble, from their own stream of the seed
        (the terrain draws stay as they are). Not saved."""
        from .rooms import clay_row
        rng = random.Random(self.seed * 7919 + 17)
        h = C.GRID_H
        rows = [0.0] * h
        top = C.TOPSOIL_DEPTH + max(self.surface) + 2
        lo, hi = top, max(top + 2, clay_row())
        for _ in range(rng.randint(*C.HARD_BANDS)):
            th = rng.randint(*C.HARD_BAND_H)
            y0 = rng.randint(lo, max(lo, hi - th))
            lvl = rng.uniform(*C.HARD_LEVEL)
            for y in range(y0 - 1, y0 + th + 1):
                if 0 <= y < h:
                    k = 0.5 if y < y0 or y >= y0 + th else 1.0
                    rows[y] = max(rows[y], lvl * k)
        p1, p2 = rng.random() * 6, rng.random() * 6
        o = self.origin
        self.hard_rows = rows
        self.hard_wob = [int(round(C.HARD_WAVE * (0.6 * math.sin((x - o) / C.GROUND_W * 9 + p1)
                                                  + 0.4 * math.sin((x - o) / C.GROUND_W * 23 + p2))))
                         for x in range(C.GRID_W)]

    def hard(self, x, y):
        """Soil hardness 0.0 to 1.0 at a cell (asked for soil only)."""
        y += self.hard_wob[x]
        rows = self.hard_rows
        return rows[0 if y < 0 else len(rows) - 1 if y >= len(rows) else y]

    def dig_mult(self, x, y):
        """Dig time factor of the cell: 1 for spoil and air, more in hard soil."""
        if self.cells[y, x] == SPOIL:
            return 1.0
        return 1.0 + C.HARD_DIG * self.hard(x, y)

    def _derive(self):
        """Build open and walk from cells."""
        self.open = bytearray(C.GRID_W * C.GRID_H)
        flat = ((self.cells == AIR) | (self.cells == TUNNEL)).astype(np.uint8).ravel()
        self.open[:] = flat.tobytes()
        self.walk = bytearray(C.GRID_W * C.GRID_H)
        self._build_walk()
        self.dirty = set()
        self.hollow_open = {c for h in self.hollows if h["open"] for c in h["cells"]}
        self.breaches = []        # indices of hollows broken into, for hollows.step

    def to_state(self):
        kept = self.__dict__.setdefault("_packed", {})  # {name: (bytes, text)} of the last save

        def pack(name, a):
            raw = a.tobytes()
            if name not in kept or kept[name][0] != raw:
                kept[name] = (raw, base64.b64encode(zlib.compress(raw, 6)).decode("ascii"))
            return kept[name][1]
        return {"w": C.GRID_W, "h": C.GRID_H, "seed": self.seed,
                "surface": list(self.surface), "cells": pack("cells", self.cells),
                "shade": pack("shade", self.shade), "version": self.version,
                "hollows": [_hollow_to_dict(h) for h in self.hollows],
                "worms": self.worms}

    @classmethod
    def from_state(cls, d):
        if d["w"] != C.GRID_W or d["h"] != C.GRID_H:
            raise ValueError("world size mismatch")
        size = C.GRID_W * C.GRID_H

        def unpack(s):
            try:
                raw = zlib.decompress(base64.b64decode(s))
            except (zlib.error, ValueError) as e:
                raise ValueError("bad world array") from e
            if len(raw) != size:
                raise ValueError("world array size")
            return np.frombuffer(raw, dtype=np.uint8).reshape(C.GRID_H, C.GRID_W).copy()

        surface = d["surface"]
        if len(surface) != C.GRID_W or not all(isinstance(v, int) for v in surface):
            raise ValueError("bad surface")
        w = object.__new__(cls)
        w.seed = d["seed"]
        w.surface = list(surface)
        w.cells = unpack(d["cells"])
        w.shade = unpack(d["shade"])
        w.version = d["version"]
        w.surface_rev = 0
        w.origin = 0
        w.hollows = [_hollow_from_dict(h) for h in d.get("hollows", [])]
        w.worms = d.get("worms", False)
        w._make_hard()
        w._derive()
        return w

    @classmethod
    def carried(cls, d, ox, oy):
        """A world of the current size holding the saved world d (a smaller one, same seed)
        with its top left corner at cell (ox, oy). The seed builds the land around it with
        the surface pinned to d's so the sides meet it in steps of at most MAX_STEP."""
        ow, oh = d["w"], d["h"]

        def unpack(s):
            try:
                raw = zlib.decompress(base64.b64decode(s))
            except (zlib.error, ValueError) as e:
                raise ValueError("bad world array") from e
            if len(raw) != ow * oh:
                raise ValueError("world array size")
            return np.frombuffer(raw, dtype=np.uint8).reshape(oh, ow)

        cells = unpack(d["cells"])

        def ground(col):
            """First row of natural ground in an old edge column (spoil heaped against the
            old edge does not count), as a new row."""
            for y in range(oh):
                if int(cells[y, col]) in (GRASS, TOPSOIL, DIRT, CLAY, STONE):
                    return y + oy
            return int(d["surface"][col]) + oy

        vals = [int(v) + oy for v in d["surface"]]
        w = cls(d["seed"], pin=(ox, vals, (ground(0), ground(ow - 1))), origin=ox)
        w.cells[oy:oy + oh, ox:ox + ow] = cells
        w.shade[oy:oy + oh, ox:ox + ow] = unpack(d["shade"])
        w.version = d["version"]
        w._derive()
        return w

    def _build_walk(self):
        op = np.frombuffer(bytes(self.open), dtype=np.uint8).reshape(C.GRID_H, C.GRID_W) == 1
        solid = ~op
        below = np.zeros_like(op)
        below[:-1] = solid[1:]
        left = np.zeros_like(op)
        left[:, 1:] = solid[:, :-1]
        right = np.zeros_like(op)
        right[:, :-1] = solid[:, 1:]
        above = np.zeros_like(op)
        above[1:] = solid[:-1]
        tunnel = self.cells == TUNNEL
        walk = op & (below | left | right | above) | tunnel
        self.walk[:] = walk.astype(np.uint8).tobytes()
        self.move_mask = array("h", [-1]) * (C.GRID_W * C.GRID_H)     # for ants.moves; -1 unknown

    # Construction

    def _make_surface(self, rng, pin=None):
        """Surface rows per column. The curve repeats over GROUND_W columns (hills keep
        their size in a wider world) and starts at self.origin. With pin=(x0, values[,
        ends]) the columns x0 ... x0 + len - 1 are exactly values. ends: the natural ground
        row at the block's two edge columns (default the edge values); the land on each side
        eases toward it over SEAM_BLEND columns, then the step passes run outward from it,
        so it meets the block's ground with steps of at most MAX_STEP (a spoil heap on the
        edge keeps its own outer face)."""
        w, gh = C.GRID_W, C.GROUND_H
        phases = [rng.random() * 6 for _ in range(3)]
        top = C.SKY_TOP + C.SURFACE_MID * gh
        lo = int(math.ceil(C.SKY_TOP + C.SURFACE_MIN * gh))
        hi = int(math.floor(C.SKY_TOP + C.SURFACE_MAX * gh))
        raw = []
        for x in range(w):
            f = (x - self.origin) / C.GROUND_W
            v = top + gh * (0.035 * math.sin(f * 6.3 + phases[0])
                            + 0.02 * math.sin(f * 17 + phases[1])
                            + 0.008 * math.sin(f * 41 + phases[2]))
            raw.append(min(hi, max(lo, int(round(v)))))
        s = raw[:]
        step = C.MAX_STEP
        if pin is None:
            for x in range(1, w):
                s[x] = min(max(s[x], s[x - 1] - step), s[x - 1] + step)
            for x in range(w - 2, -1, -1):
                s[x] = min(max(s[x], s[x + 1] - step), s[x + 1] + step)
            return s
        x0, vals = pin[0], pin[1]
        end = x0 + len(vals)
        e0, e1 = pin[2] if len(pin) > 2 else (vals[0], vals[-1])
        b = C.SEAM_BLEND
        for side, edge, off in ((-1, x0, e0 - raw[x0]), (1, end - 1, e1 - raw[end - 1])):
            for d in range(1, b):
                x = edge + side * d
                if 0 <= x < w:
                    t = 1.0 - d / b
                    s[x] = raw[x] + int(round(off * t * t * (3 - 2 * t)))
        s[x0:end] = vals
        prev = e0
        for x in range(x0 - 1, -1, -1):
            s[x] = prev = min(max(s[x], prev - step), prev + step)
        prev = e1
        for x in range(end, w):
            s[x] = prev = min(max(s[x], prev - step), prev + step)
        return s

    def _wave(self, rng, amp):
        p1, p2 = rng.random() * 6, rng.random() * 6
        o = self.origin
        return [amp * (0.6 * math.sin((x - o) / C.GROUND_W * 9 + p1)
                       + 0.4 * math.sin((x - o) / C.GROUND_W * 23 + p2))
                for x in range(C.GRID_W)]

    def _make_cells(self, rng):
        w, h = C.GRID_W, C.GRID_H
        cells = np.zeros((h, w), dtype=np.uint8)
        top_wave = self._wave(rng, C.TOPSOIL_WAVE)
        clay_wave = self._wave(rng, C.CLAY_WAVE)
        for x in range(w):
            s = self.surface[x]
            top_end = s + 1 + max(1, int(round(C.TOPSOIL_DEPTH + top_wave[x])))
            clay_from = max(top_end + 1, int(round(C.CLAY_ROW + clay_wave[x])))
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
        return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and self.open[y * C.GRID_W + x] == 1

    def is_solid(self, x, y):
        return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and not self.open[y * C.GRID_W + x]

    def set_cell(self, x, y, mat, shade=0):
        w = C.GRID_W
        self.cells[y, x] = mat
        self.shade[y, x] = shade
        self.open[y * w + x] = 1 if mat in (AIR, TUNNEL) else 0
        for yy in range(max(0, y - 1), min(C.GRID_H, y + 2)):
            for xx in range(max(0, x - 1), min(w, x + 2)):
                self.walk[yy * w + xx] = 1 if (
                    int(self.cells[yy, xx]) == TUNNEL
                    or (self.open[yy * w + xx]
                        and (self._solid_at(xx, yy + 1) or self._solid_at(xx - 1, yy)
                             or self._solid_at(xx + 1, yy) or self._solid_at(xx, yy - 1)))) else 0
        x0, x1 = max(0, x - 2), min(w, x + 3)
        for yy in range(max(0, y - 2), min(C.GRID_H, y + 3)):
            self.move_mask[yy * w + x0:yy * w + x1] = UNKNOWN[:x1 - x0]
        self.dirty.add((x, y))
        self.version += 1

    def swap(self, x, y, mat, shade=0):
        """One solid material for another (no change to open, walk or version, so no new
        nav fields)."""
        assert not self.open[y * C.GRID_W + x] and mat not in (AIR, TUNNEL)
        self.cells[y, x] = mat
        self.shade[y, x] = shade
        self.dirty.add((x, y))

    def fill_shade(self, x, y):
        """Spoil shade for packing cell (x, y): that of the commonest natural soil among
        its 8 neighbours (ties to the deeper layer), DIRT's when there is none."""
        cnt = {TOPSOIL: 0, DIRT: 0, CLAY: 0}
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dx or dy) and self.in_bounds(x + dx, y + dy):
                    m = int(self.cells[y + dy, x + dx])
                    if m in cnt:
                        cnt[m] += 1
        best = max(cnt.values())
        if best == 0:
            return SPOIL_SHADE[DIRT]
        for m in (CLAY, DIRT, TOPSOIL):
            if cnt[m] == best:
                return SPOIL_SHADE[m]

    def _solid_at(self, x, y):
        return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and not self.open[y * C.GRID_W + x]

    def dig(self, x, y):
        """Turn soil or spoil into TUNNEL. Returns the old material (SPOIL_DIG + shade
        for spoil), or None if refused. A sealed hollow dug at, or dug beside, opens whole
        (digging its own cell returns None)."""
        if not self.in_bounds(x, y):
            return None
        old = int(self.cells[y, x])
        if old not in DIGGABLE:
            return None
        if old == HOLLOW:
            self._open_hollow((x, y), (x, y))
            return None
        shade = int(self.shade[y, x])
        self.set_cell(x, y, TUNNEL)
        for c in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if self.in_bounds(*c) and self.cells[c[1], c[0]] == HOLLOW:
                self._open_hollow(c, (x, y))
        return SPOIL_DIG + shade if old == SPOIL else old

    def _open_hollow(self, cell, by):
        """The sealed hollow holding cell opens whole, broken into from by."""
        for i, h in enumerate(self.hollows):
            if not h["open"] and cell in h["cells"]:
                for c in h["cells"]:
                    self.set_cell(*c, TUNNEL)
                self.hollow_open.update(h["cells"])
                h["open"], h["by"] = True, by
                self.breaches.append(i)
                return


def _hollow_to_dict(h):
    return dict(h, cells=[list(c) for c in h["cells"]], seeds=[list(c) for c in h["seeds"]],
                husk=None if h["husk"] is None else list(h["husk"]),
                by=None if h["by"] is None else list(h["by"]))


def _hollow_from_dict(h):
    return dict(h, cells=[tuple(c) for c in h["cells"]], seeds=[tuple(c) for c in h["seeds"]],
                husk=None if h["husk"] is None else tuple(h["husk"]),
                by=None if h["by"] is None else tuple(h["by"]))


def spoil_shade(old):
    """Spoil shade for a value returned by World.dig."""
    if old >= SPOIL_DIG:
        return old - SPOIL_DIG
    return SPOIL_SHADE.get(old, 0)
