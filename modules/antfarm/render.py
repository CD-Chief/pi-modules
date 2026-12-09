"""Draws the world: a 400x240 sky scaled once per change, the ground from the 800x480 edge
layer on top, then fine ants at screen pixels."""
import math
import random
import time

import numpy as np
import pygame

from . import config as C
from .palette import SKY, UI
from . import world as W
from . import edges as E
from . import blend as BL
from .config import COLORKEY  # noqa: F401
from .brood import pile_layout
from .food import store_count, store_layout
from .sprites import SpriteBank, carry_pos, pellet_pos, place_fine


def paint(lut, m, s, fac):
    """Colours for edge layer pixels: the table colour times the per-pixel factor (percent)."""
    rgb = lut[m, s]
    if fac is None:
        return rgb
    out = (rgb.astype(np.uint16) * fac[..., None] + 50) // 100
    return np.minimum(out, 255).astype(np.uint8)


def build_lut(palette, light=1.0, wet=0.0):
    lut = np.zeros((9, 3, 3), dtype=np.uint8)
    lut[:] = COLORKEY
    for mat, key in ((W.GRASS, "grass"), (W.TOPSOIL, "topsoil"),
                     (W.DIRT, "dirt"), (W.CLAY, "clay"), (W.STONE, "stone"),
                     (W.SPOIL, "spoil")):
        colors = palette[key]
        for i in range(3):
            lut[mat, i] = colors[i % len(colors)]
        k = C.WET_DARK.get(key, 0.0) * wet
        if k:
            lut[mat] = np.rint(lut[mat] * (1 - k)).astype(np.uint8)
    lut[W.TUNNEL, :] = palette["tunnel"]
    lut[E.LINE, :] = palette["tunnel_edge"]
    if light != 1.0:
        keep = lut[W.AIR].copy()
        lut = np.rint(lut * light).astype(np.uint8)
        lut[W.AIR] = keep
    return lut


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


class Rain:
    """A fixed list of drops [x, y] in frame pixels, stepped by real time."""

    def __init__(self, seed, mono=time.monotonic):
        self.rng = random.Random(seed ^ 0x8A1)
        self.mono = mono
        w, h = C.GRID_W * C.SCALE, C.GRID_H * C.SCALE
        self.drops = [[self.rng.uniform(0, w), self.rng.uniform(-20, h)]
                      for _ in range(C.RAIN_DROPS_MAX)]
        self.active = 0
        self.last = None

    def step(self, world, rain, wind):
        now = self.mono()
        dt = 0.0 if self.last is None else max(0.0, min(0.2, now - self.last))
        self.last = now
        self.active = round(rain * C.RAIN_DROPS_MAX)
        fall = C.RAIN_FALL_PX_S * dt
        side = C.WIND_SLANT * wind * fall
        w = C.GRID_W * C.SCALE
        surf = world.surface
        for d in self.drops[:self.active]:
            d[0] = (d[0] + side) % w
            d[1] += fall
            if d[1] + C.RAIN_DROP[1] >= surf[int(d[0]) // C.SCALE] * C.SCALE:
                d[0] = self.rng.uniform(0, w)
                d[1] = self.rng.uniform(-20, 0)
        return self.active > 0

    def draw(self, target, color):
        dw, dh = C.RAIN_DROP
        for x, y in self.drops[:self.active]:
            target.fill(color, (int(x), int(y), dw, dh))


CAUSES = {"age": "died of old age", "alone": "died alone", "starved": "starved"}
CARD_W = 780              # layout B: a banner across the top, the nest left clear
CARD_X, CARD_Y = 10, 8
CARD_PAD = 16
CARD_COLS = 3
CARD_ROW_H = 18
PANEL_ALPHA = 215
BADGE_IN = 12             # the manual badge's margin from the top right


def build_badge(zoom):
    """Option B from the demo: a pill with the zoom step (accent) and "manual" (text)."""
    if not pygame.font.get_init():
        pygame.font.init()
    font = pygame.font.Font(None, 20)
    a = font.render(f"{zoom}x", True, UI["accent"])
    b = font.render("manual", True, UI["text"])
    gap, padx, h = 6, 9, max(a.get_height(), b.get_height()) + 8
    w = padx * 2 + a.get_width() + gap + b.get_width()
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, UI["panel"] + (PANEL_ALPHA,), s.get_rect(), border_radius=h // 2)
    s.blit(a, (padx, (h - a.get_height()) // 2))
    s.blit(b, (padx + a.get_width() + gap, (h - b.get_height()) // 2))
    return s


def end_minutes(left):
    return max(1, math.ceil(left / 60.0))


def card_lines(summary, minutes):
    """The end card's text: (title, cause line, [(label, value)], countdown)."""
    s = summary
    title = f"Colony {s['colony']} has ended"
    cause = (f"The queen {CAUSES.get(s['queen_cause'], 'died')} after {s['queen_life_y']:.1f} "
             f"colony years; the colony ran {s['screen_days']:.1f} days on screen.")
    rows = [("Workers raised", f"{s['born']:,}"), ("Most workers at once", f"{s['peak']:,}"),
            ("Eggs laid", f"{s['laid']:,}"), ("Chambers dug", f"{s['rooms']:,}"),
            ("Food brought in", f"{s['finds']:,} loads"),
            ("Died of old age", f"{s['deaths_age']:,}"),
            ("Died of hunger", f"{s['deaths_hunger']:,}"),
            ("Brood lost", f"{s.get('brood_lost', 0):,}")]
    unit = "minute" if minutes == 1 else "minutes"
    return title, cause, rows, f"New world in {minutes} {unit}"


def build_card(summary, minutes):
    """Layout B from the demo (owner's choice): a banner across the top. Title 32 with the
    countdown at its right (accent), the cause line 20 (dim), then the rows in three columns
    at 20 (label text, value accent). pygame's bundled font."""
    title, cause, rows, foot = card_lines(summary, minutes)
    big, small = (pygame.font.Font(None, n) for n in (32, 20))
    w, pad = CARD_W, CARD_PAD
    n_rows = -(-len(rows) // CARD_COLS)
    h = 62 + n_rows * CARD_ROW_H + 2
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill(UI["panel"] + (PANEL_ALPHA,))
    s.blit(big.render(title, True, UI["text"]), (pad, 10))
    f = small.render(foot, True, UI["accent"])
    s.blit(f, (w - pad - f.get_width(), 16))
    s.blit(small.render(cause, True, UI["dim"]), (pad, 38))
    col_w = (w - 2 * pad) // CARD_COLS
    for i, (label, value) in enumerate(rows):
        x, y = pad + (i % CARD_COLS) * col_w, 62 + (i // CARD_COLS) * CARD_ROW_H
        s.blit(small.render(label, True, UI["text"]), (x, y))
        v = small.render(value, True, UI["accent"])
        s.blit(v, (x + col_w - 20 - v.get_width(), y))
    return s


class Renderer:
    def __init__(self, world, palette, sky, colony=None, trails=False, mono=time.monotonic):
        self.world = world
        self.rain = Rain(getattr(world, "seed", 0) or 0, mono)
        self.show_trails = trails and colony is not None
        self.trail_surf = None           # the cached overlay (checks only, --trails)
        self.trail_key = None
        self.colony = colony
        self.bank = SpriteBank() if colony is not None else None
        self.drawn_version = None
        self.blit_list = []
        self.blits_light = None
        self.pile_key = None
        self.store_key = None
        self.store_blits = []
        self.drawn_store = None
        self.pile_blits = []
        self.scene = None
        self.scene_builds = 0
        self.palette = palette
        self.sky = sky
        sky.refresh(force=True)
        self.light = sky.light
        self.wet = self._wet_step()
        self.lut = build_lut(palette, self.light, self.wet)
        self.base = pygame.Surface((C.GRID_W * C.SCALE, C.GRID_H * C.SCALE))
        self.mat2 = self.shade2 = self.fac2 = None   # the cached edge layer (2 px per cell)
        self.fields = BL.make_fields(getattr(world, "seed", 0))   # fixed per world, not saved
        self.edge_builds = 0
        self.edge_ms = 0.0
        self.edge_tiles = 0
        self.frames = 0                  # frames drawn, for edge_ms per frame
        self.base.set_colorkey(COLORKEY)
        self.big = None              # the scene scaled to the screen, rebuilt only on change
        self.big_size = None
        self.card = None             # the end card surface while it shows
        self.card_key = None
        self.card_dirty = False
        self.card_builds = 0
        self.frame = None            # off-screen compose while zoomed
        self.zoomed = None           # the scaled view, rebuilt only when its size changes
        self.drawn_view = None
        self.drawn_badge = None
        self.zoom_ms = 0.0
        self.zoom_draws = 0
        self.full_redraw()

    def set_end(self, summary, left):
        """Show the end card for summary (None hides it); rebuilt when the minutes shown
        change."""
        if summary is None:
            if self.card is not None:
                self.card = self.card_key = None
                self.card_dirty = True
            return
        key = (id(summary), end_minutes(left))
        if key != self.card_key:
            if not pygame.font.get_init():
                pygame.font.init()
            self.card = build_card(summary, key[1])
            self.card_key = key
            self.card_dirty = True
            self.card_builds += 1

    def full_redraw(self):
        w = self.world
        out = None if self.mat2 is None else (self.mat2, self.shade2, self.fac2)
        self.mat2, self.shade2, self.fac2 = E.build_strips(w.cells, w.shade, self.fields,
                                                           out=out)
        self.edge_builds += 1
        self.recolour()
        w.dirty.clear()

    def recolour(self):
        """Colour the cached edge layer into base; no geometry rebuild."""
        rgb = paint(self.lut, self.mat2, self.shade2, self.fac2)      # (480, 800, 3)
        pygame.surfarray.blit_array(self.base, rgb.transpose(1, 0, 2))

    def _redraw_tiles(self):
        w = self.world
        t0 = time.perf_counter()
        tiles = E.tiles_for(w.dirty)
        if len(tiles) > C.EDGE_FULL:
            self.full_redraw()
        else:
            for tx, ty in tiles:
                x0, y0, x1, y1 = E.tile_box(tx, ty)
                m, s, f = E.build(w.cells, w.shade, x0, y0, x1, y1, fields=self.fields)
                sl = (slice(2 * y0, 2 * y1), slice(2 * x0, 2 * x1))
                self.mat2[sl] = m
                self.shade2[sl] = s
                self.fac2[sl] = f
                rect = (2 * x0, 2 * y0, 2 * (x1 - x0), 2 * (y1 - y0))
                pygame.surfarray.blit_array(self.base.subsurface(rect),
                                            paint(self.lut, m, s, f).transpose(1, 0, 2))
        self.edge_tiles += len(tiles)
        self.edge_ms += (time.perf_counter() - t0) * 1000
        w.dirty.clear()

    def _wet_step(self):
        w = self.sky.weather
        return 0.0 if w is None else round(w.wet * C.WET_STEPS) / C.WET_STEPS

    def set_tone(self, light, wet=0.0):
        """Rebuild the colour table when the ground light or wetness step changed."""
        if (light, wet) == (self.light, self.wet):
            return False
        self.light, self.wet = light, wet
        self.lut = build_lut(self.palette, light, wet)
        self.recolour()
        return True

    def draw(self, screen, view=None, badge=None):
        """view: (x, y, w, h, zoom) of the frame to show, or None for the whole frame; badge:
        a surface for the top right, or None. Returns False when nothing changed and the
        screen was left alone."""
        if view is not None and view[4] <= 1:
            view = None
        w = self.world
        changed = self.sky.refresh()
        if self.sky.move():
            changed = True
        if self.set_tone(self.sky.light, self._wet_step()):
            changed = True
        if w.dirty:
            self._redraw_tiles()
            changed = True
        size = screen.get_size()
        if (self.big is None or self.big_size != size
                or self.big.get_bitsize() != screen.get_bitsize()):
            self.big = pygame.Surface(size, 0, screen)
            self.scene = pygame.Surface((C.GRID_W, C.GRID_H), 0, screen)
            self.big_size = size
            changed = True
        col = self.colony
        ants_changed = col is not None and col.version != self.drawn_version
        if col is not None and store_count(col.food) != self.drawn_store:
            ants_changed = True
        if self.show_trails and self._trail_key() != self.trail_key:
            ants_changed = True
        wx = self.sky.weather
        raining = wx is not None and self.rain.step(w, wx.rain, wx.wind)
        if raining:
            ants_changed = True
        if self.card_dirty:
            self.card_dirty = False
            changed = True
        if view != self.drawn_view or badge is not self.drawn_badge:
            self.drawn_view = view
            self.drawn_badge = badge
            changed = True
        if not changed and not ants_changed:
            return False
        if changed:
            sc = self.scene
            sc.blit(self.sky.surface, (0, 0))
            for c in self.sky.visible_clouds():
                sc.blit(c.sprite, (c.ix, c.y))
            pygame.transform.scale(sc, size, self.big)
            self.big.blit(self.base, (0, 0))
            self.scene_builds += 1
        if col is not None and (ants_changed or not self.blit_list
                                or self.blits_light != self.light):
            self._build_blits()
        t0 = time.perf_counter() if view is not None else 0.0
        if view is None:
            target = screen
        else:
            if self.frame is None or self.frame.get_size() != size \
                    or self.frame.get_bitsize() != screen.get_bitsize():
                self.frame = pygame.Surface(size, 0, screen)
            target = self.frame
        target.blit(self.big, (0, 0))
        if raining:
            self.rain.draw(target, mix(self.sky.low, SKY["drop"], 0.7))
        if self.blit_list:
            target.blits(self.blit_list, False)
        if self.show_trails:
            self._draw_trails(target, size)
        if view is not None:
            x, y, vw, vh, z = view
            zsize = (vw * z, vh * z)
            if self.zoomed is None or self.zoomed.get_size() != zsize \
                    or self.zoomed.get_bitsize() != screen.get_bitsize():
                self.zoomed = pygame.Surface(zsize, 0, screen)
            pygame.transform.scale(self.frame.subsurface((x, y, vw, vh)), zsize, self.zoomed)
            screen.blit(self.zoomed, (0, 0))
            self.zoom_ms += (time.perf_counter() - t0) * 1000
            self.zoom_draws += 1
        if self.card is not None:
            screen.blit(self.card, (CARD_X, CARD_Y))
        elif badge is not None:
            screen.blit(badge, (size[0] - BADGE_IN - badge.get_width(), BADGE_IN))
        if col is not None:
            self.drawn_version = col.version
            self.drawn_store = store_count(col.food)
        self.frames += 1
        return True

    def _trail_key(self):
        tr = self.colony.trails
        return (id(tr), tr.steps, tr.empty)

    def _draw_trails(self, target, size):
        """Cells at or above PHER_SENSE in UI["trail"], alpha by strength (checks only)."""
        key = self._trail_key()
        cell = size[0] // C.GRID_W
        if key != self.trail_key or self.trail_surf is None \
                or self.trail_surf.get_size() != (C.GRID_W * cell, C.GRID_H * cell):
            self.trail_key = key
            if self.trail_surf is None \
                    or self.trail_surf.get_size() != (C.GRID_W * cell, C.GRID_H * cell):
                self.trail_surf = pygame.Surface((C.GRID_W * cell, C.GRID_H * cell),
                                                 pygame.SRCALPHA)
                self.trail_surf.fill(UI["trail"] + (0,))
            g = self.colony.trails.grid
            a = np.where(g >= C.PHER_SENSE,
                         np.minimum(200.0, 60.0 + 140.0 * g / C.PHER_MAX), 0.0).astype(np.uint8)
            a = np.repeat(np.repeat(a, cell, axis=0), cell, axis=1)
            px = pygame.surfarray.pixels_alpha(self.trail_surf)
            px[:, :] = a.T
            del px
        target.blit(self.trail_surf, (0, 0))

    def _build_blits(self):
        """Sprites at screen pixels (the world is drawn 2x)."""
        col, bank = self.colony, self.bank
        out = []
        for it in col.items:
            s = bank.wings_item if it["kind"] == "wings" else bank.refuse_sprite(it, self.light)
            out.append((s, place_fine(s.get_width(), s.get_height(), it["x"], it["y"], (0, -1))))
        for it in col.foods:
            s = bank.food_sprite(it, self.light)
            out.append((s, place_fine(s.get_width(), s.get_height(), it["x"], it["y"], (0, -1))))
        n = store_count(col.food) if col.nest is not None else 0
        skey = (n, self.light)
        if skey != self.store_key:
            self.store_key = skey
            self.store_blits = [(bank.store_sprite(k, self.light), (left, top))
                                for k, left, top in store_layout(col.nest, n)] if n else []
        out.extend(self.store_blits)
        key = (col.brood_rev, len(col.brood), self.light)
        if key != self.pile_key:
            self.pile_key = key
            self.pile_blits = [(bank.brood_sprite(b, self.light), (left, top))
                               for b, left, top in pile_layout(col.brood, col.nest)] \
                if col.brood and col.nest is not None else []
        out.extend(self.pile_blits)
        ants = col.workers if col.queen.phase == "dead" else col.workers + [col.queen]
        for a in ants:
            s = bank.sprite_for(a)
            normal = (0, -1) if a.kind == "queen" and a.winged else a.normal
            pos = place_fine(s.get_width(), s.get_height(), a.x, a.y, normal)
            out.append((s, pos))
            b = None
            if a.carrying == "pupa":
                b = bank.carried_pupa(a, self.light)
            elif a.carrying is not None:
                b = bank.carried_body(a)
            if b is not None:
                out.append((b, carry_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                         b.get_width(), b.get_height(), bank.facing(a))))
                continue
            p = bank.carried(a, self.light) if a.carrying is not None else None
            if p is not None:
                out.append((p, pellet_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                          bank.facing(a))))
        self.blit_list = out
        self.blits_light = self.light
