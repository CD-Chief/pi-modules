"""Draws the world by view: the sky layer (one cell per pixel, scaled 2x for the cells the
view covers), the ground from the edge layer (2 px per cell) on top, then fine ants at frame
pixels. Only the camera's view is composed; the rest of the world is not touched."""
import math
import random
import time

import numpy as np
import pygame

from . import bigprey_look as BPL
from . import camera
from . import config as C
from . import honeypot as HP
from . import follow as FOL
from . import gait as G
from . import palette as PAL
from . import seasons as SE
from .palette import SKY, UI
from . import world as W
from . import edges as E
from . import blend as BL
from . import plants as PL
from . import aphids as AP
from . import wind as WD
from .config import COLORKEY  # noqa: F401
from . import brood as BR
from . import poses
from .brood import pile_layout
from . import store as ST
from . import water as WA
from .sprites import FLYER_PAD, WINGED_KINDS, SpriteBank, carry_pos, dim, drop_pos, piece_pos, place_fine


def paint(lut, m, s, fac):
    """Colours for edge layer pixels: the table colour times the per-pixel factor (percent)."""
    rgb = lut[m, s]
    if fac is None:
        return rgb
    out = (rgb.astype(np.uint16) * fac[..., None] + 50) // 100
    return np.minimum(out, 255).astype(np.uint8)


def build_lut(palette, light=1.0, wet=0.0):
    lut = np.zeros((11, 3, 3), dtype=np.uint8)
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
    lut[W.HOLLOW, :] = palette["hollow"]
    lut[E.HLINE, :] = palette["hollow_edge"]
    if light != 1.0:
        keep = lut[W.AIR].copy()
        lut = np.rint(lut * light).astype(np.uint8)
        lut[W.AIR] = keep
    return lut


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


class Rain:
    """A fixed list of drops [x, y] in view pixels, stepped by real time."""

    def __init__(self, seed, mono=time.monotonic):
        self.rng = random.Random(seed ^ 0x8A1)
        self.mono = mono
        w, h = camera.SCREEN_W, camera.SCREEN_H
        self.drops = [[self.rng.uniform(0, w), self.rng.uniform(-20, h)]
                      for _ in range(C.RAIN_DROPS_MAX)]
        self.active = 0
        self.last = None

    def step(self, world, rain, wind, view=None, snow=False):
        """Move the drops; view is (x, y, w, h) of the frame on screen. The number of drops
        follows the view's area, so a zoomed view is no denser than a whole one. With snow
        the same drops fall slowly as flakes and end above the snow on the soil."""
        vx, vy, vw, vh = view or (0, 0, camera.SCREEN_W, camera.SCREEN_H)
        now = self.mono()
        dt = 0.0 if self.last is None else max(0.0, min(0.2, now - self.last))
        self.last = now
        share = min(1.0, vw * vh / (camera.SCREEN_W * camera.SCREEN_H))
        self.active = round(rain * C.RAIN_DROPS_MAX * share)
        fall = C.RAIN_FALL_PX_S * dt
        side = C.WIND_SLANT * wind * fall
        height, melt = C.RAIN_DROP[1], 0
        if snow:
            fall = C.FLAKE_FALL_PX_S * dt
            side = C.FLAKE_WIND_PX_S * wind * dt
            height, melt = C.FLAKE_SIZE, C.SNOW_PX[0]
        surf = world.surface
        for i, d in enumerate(self.drops[:self.active]):
            sway = math.sin(now * 2.0 + i) * C.FLAKE_SWAY_PX_S * dt if snow else 0.0
            d[0] = (d[0] + side + sway) % vw
            d[1] += fall
            if d[1] >= vh or d[1] + vy + height >= surf[(vx + int(d[0])) // C.SCALE] * C.SCALE - melt:
                d[0] = self.rng.uniform(0, vw)
                d[1] = self.rng.uniform(-20, 0)
        return self.active > 0

    def draw(self, target, color, snow=False):
        dw, dh = (C.FLAKE_SIZE, C.FLAKE_SIZE) if snow else C.RAIN_DROP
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
CAPTION_IN = 10           # the follow caption's margin from the bottom left
OUTLINES_MAX = 64         # cached outlines of the followed ant
SPIDER_MARGIN = 48        # px past the view at which the spider is still stepped and drawn
MEAL_PX = 10              # frame px from its middle to the ant in its jaws
SPIDER_FOLLOW_S = 0.08    # real s in which the drawn body catches up with the simulation
SPIDER_JUMP = 40          # px behind at which the gait starts again (fast-forward)
FLIGHT_MARGIN = 40        # px past the view at which a flying ant is still drawn
BEETLE_MARGIN = 48        # px past the view at which the beetle is still drawn
BEETLE_STRIDE = 6.0       # px walked per leg frame
BEETLE_DOWN = 2           # px its picture lies under its middle
WORM_MARGIN = 48          # px past the view at which the earthworm's head is still drawn
WORM_R = 2.6              # px radius of its rings
WORM_PAD = 6              # px round its points in its picture


def draw_worm(surf, pts, phase, cols):
    """pts from tail to head in px, two per cell of length. Rings that swell in a wave; the
    band a third behind the head."""
    n = len(pts)
    for part, dy in (("under", 1), ("body", 0), ("top", -1)):
        for i, (x, y) in enumerate(pts):
            t = i / (n - 1)
            q = WORM_R * min(1.0, 0.45 + 5 * t, 0.5 + 5 * (1 - t))
            q += 0.45 * math.sin(i * 0.75 - phase)
            c = cols[part]
            if 0.66 < t < 0.76:
                c = cols["mark"]
            elif i % 3 == 0:
                c = tuple(int(v * 0.88) for v in c)
            k = max(1, int(round(q if part != "top" else q * 0.45)))
            pygame.draw.circle(surf, c, (int(round(x)), int(round(y + dy))), k)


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
    who = "The last queen" if s.get("heirs", 0) > 0 else "The queen"
    cause = (f"{who} {CAUSES.get(s['queen_cause'], 'died')} after {s['queen_life_y']:.1f} "
             f"colony years; the colony ran {s['screen_days']:.1f} days on screen.")
    rows = [("Workers raised", f"{s['born']:,}"), ("Most workers at once", f"{s['peak']:,}"),
            ("Eggs laid", f"{s['laid']:,}"), ("Chambers dug", f"{s['rooms']:,}"),
            ("Food brought in", f"{s['finds']:,} loads"),
            ("Died of old age", f"{s['deaths_age']:,}"),
            ("Died of hunger", f"{s['deaths_hunger']:,}"),
            ("Brood lost", f"{s.get('brood_lost', 0):,}")]
    if s.get("deaths_spider", 0) > 0:
        rows.insert(-1, ("Killed by a spider", f"{s['deaths_spider']:,}"))
    if s.get("deaths_beetle", 0) > 0:
        rows.insert(-1, ("Killed by a beetle", f"{s['deaths_beetle']:,}"))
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


FLORA_REACH = 70      # px a plant's shapes reach past its root columns (lean, leaves)
FLORA_MARGIN = 400    # px of plants painted either side of the view
QUARRY_MARGIN = 48    # px past the view at which a big prey is still drawn
FOOD_MARGIN = 200     # px of food blits built either side of the view (phase 8 fix 3)


def draw_rank(a):
    """Drawing order, back to front: resting and settling, walking, working, the queen."""
    if a.kind == "queen":
        return 4
    if a.kind in WINGED_KINDS:
        if a.state != "wait":
            return 3
        if a.share_t > 0:
            return 2
        return 0 if a.task in ("rest", "settle") else 1
    if a.share_t > 0 or a.carrying is not None or a.task in ("feed", "prey", "court", "queen"):
        return 2
    return 0 if a.task in ("rest", "settle") else 1


def _one_picture(blits):
    """(surface, (left, top)): many small sprites as one, so a heap costs one blit a frame."""
    boxes = [s.get_rect(topleft=at) for s, at in blits]
    box = boxes[0].unionall(boxes[1:])
    out = pygame.Surface(box.size)
    out.fill(COLORKEY)
    for (s, _), b in zip(blits, boxes):
        out.blit(s, b.move(-box.x, -box.y))
    out.set_colorkey(COLORKEY, pygame.RLEACCEL)
    return out, box.topleft


class Renderer:
    def __init__(self, world, palette, sky, colony=None, trails=False, mono=time.monotonic,
                 season=None):
        self.world = world
        self.rain = Rain(getattr(world, "seed", 0) or 0, mono)
        self.mono = mono
        self.drift = WD.Drift(getattr(world, "seed", 0) or 0, mono)
        self.sway = [None] * C.SWAY_FRAMES   # span-sized flora frames while the wind sways
        self.sway_key = None
        self.sway_shown = None               # the sway frame last composed (None: the still layer)
        self.sway_ws = 0.0                   # the wind step the frames were built for
        self.sway_builds = 0
        self.sway_ms = 0.0
        self.show_trails = trails and colony is not None
        self.trail_surf = None           # the cached overlay (checks only, --trails)
        self.trail_key = None
        self.colony = colony
        self.bank = SpriteBank() if colony is not None else None
        self.drawn_version = None
        self.blit_list = []
        self.blits_light = None
        self.blits_season = None
        self.pile_key = None
        self.store_key = None      # (what store.drawn gave, light)
        self.store_blits = []
        self.drawn_store = None
        self.pile_blits = []
        self.pile_pos = []           # the pile layout [(item, left, top)] behind pile_blits
        self.pile_idx = {}           # id(item) -> index in pile_blits
        self.anim = {}               # brood animation state (brood.anim_pick)
        self.anim_rng = random.Random((getattr(world, "seed", 0) or 0) + 31)
        self.anim_sig = ()
        self.poses = {}              # worker poses (poses.pick), draw only
        self.pose_rng = random.Random((getattr(world, "seed", 0) or 0) + 47)
        self.pose_sig = ()
        self.cr_ref = None           # the creature cr_t0 belongs to
        self.cr_t0 = 0.0             # its clock offset for the pose frames
        self.gait = None             # the spider's feet (gait.Gait) while it is in view
        self.gait_of = None          # the spider they belong to
        self.gait_t = 0.0            # real time of its last step
        self.gait_key = None
        self.gait_leap = False       # the spider was in the air at the last step
        self.quarry_blits = []       # the living big prey's segments, frame px
        self.quarry_key = None
        self.beetle_blit = None      # (sprite, frame px corner) of the digging beetle
        self.beetle_key = None
        self.worm_blit = None        # (picture, frame px corner) of the earthworm
        self.worm_key = None
        self.worm_builds = 0
        self.flight_blits = []       # (sprite, frame px corner) of winged ants off foot
        self.flight_key = []
        self.beetle_at = None        # (frame px x, y) of its last step, for the legs
        self.beetle_way = 0.0        # px walked
        self.aphid_key = None        # (light, wet) the aphid sprites were toned for
        self.aphid_spr = None        # (aphid 3 x 3, honeydew drop 2 x 2)
        self.cl_pos = None           # [(cluster, aphids, frame px x)]
        self.queen_pose_f = None     # the queen's pose frame (poses.queen_frame)
        self.extra_pose_f = {}       # {room: frame} of the extra queens in view
        self.emerge_parts = {}       # (id(sprite), px) -> the front px of a callow sprite
        self.drawn_water = None      # the puddles composed last
        self.drawn_flood = None      # and the flood's cells
        self.dew_painted = 0         # the dew step painted into the plant layer
        self.scene = None            # the sky layer: gradient and clouds, one cell per pixel
        self.sky_big = None          # the covered part of it scaled 2x, reused
        self.scene_builds = 0
        self.cur_view = None         # the frame rectangle (x, y, w, h) being drawn
        self.base_palette = palette
        self.fixed_season = season   # a fixed look (--season), else the colony clock's
        self.sky = sky
        self.season = self._season()
        sky.set_season(self.season)
        self.drift.set_season(self.season)
        self.palette = self._season_palette(self.season)
        sky.refresh(force=True)
        self.light = sky.light
        self.wet = self._wet_step(self.season)
        self.lut = build_lut(self.palette, self.light, self.wet)
        self.base = pygame.Surface((C.GRID_W * C.SCALE, C.GRID_H * C.SCALE))
        self.mat2 = self.shade2 = self.fac2 = None   # the cached edge layer (2 px per cell)
        self.fields = BL.make_fields(getattr(world, "seed", 0))   # fixed per world, not saved
        self.edge_builds = 0
        self.edge_ms = 0.0
        self.edge_tiles = 0
        self.frames = 0                  # frames drawn, for edge_ms per frame
        self.recolour_tiles = 0          # tiles repainted by recolour and stale repaints
        self.stale = None                # tiles whose pixels in base are out of date
        self.base.set_colorkey(COLORKEY)
        self.snow = PL.snow(getattr(world, "seed", 0) or 0)  # winter snow depth per column
        self.plants = PL.make(getattr(world, "seed", 0) or 0)   # fixed per world, not saved
        self.flora = None            # the plants' band layer (frame px), colorkeyed
        self.flora_y0 = 0
        self.flora_key = None
        self.flora_rev = None
        self.flora_ms = 0.0
        self.flora_builds = 0
        self.flora_shown = 0
        self.flora_span = (0, 0)     # frame x range of the plants painted into the layer
        self.plant_cols = np.zeros(C.GRID_W, bool)
        self.plant_box = []          # per plant: frame x range its shapes can reach
        for p in self.plants:
            self.plant_cols[p["roots"][0]:p["roots"][1] + 1] = True
            self.plant_box.append((2 * p["roots"][0] - FLORA_REACH, 2 * p["roots"][1] + FLORA_REACH))
        self.shrubs = PL.shrubs(getattr(world, "seed", 0) or 0)   # fixed per world, not saved
        self.shrubs_shown = 0
        self.shrub_box = []          # per shrub: frame x range its stems and leaves can reach
        for sh in self.shrubs:
            self.plant_cols[sh["roots"][0]:sh["roots"][1] + 1] = True
            self.shrub_box.append((2 * sh["x"] + 1 - sh["reach"] - 4,
                                   2 * sh["x"] + 1 + sh["reach"] + 4))
        self.flowers = PL.flowers(getattr(world, "seed", 0) or 0)  # drawn in spring only
        for f in self.flowers:
            self.plant_cols[f["x"]] = True
        self.fallen = PL.fallen(getattr(world, "seed", 0) or 0)    # drawn in autumn only
        for f in self.fallen:
            self.plant_cols[f["x"]:f["x"] + 3] = True
        self.stems = AP.stems(getattr(world, "seed", 0) or 0)      # same tables as the colony
        self.clusters, _ = AP.clusters(getattr(world, "seed", 0) or 0, self.stems)
        self.root_spr = [None] * len(self.shrubs)    # per shrub: (sprite, (frame x, frame y))
        self.root_key = [None] * len(self.shrubs)
        self.root_stale = [True] * len(self.shrubs)
        self.root_builds = 0
        self.root_ms = 0.0
        self.big = None              # the view's sky and ground, rebuilt only on change
        self.big_size = None
        self.card = None             # the end card surface while it shows
        self.card_key = None
        self.card_dirty = False
        self.card_builds = 0
        self.frame = None            # off-screen compose of the view while zoomed
        self.zoomed = None           # the scaled view, rebuilt only when its size changes
        self.drawn_view = None
        self.food_span = (0, -1)     # frame px range the food blits were built for
        self.drawn_badge = None
        self.drawn_caption = None
        self.drawn_signs = ()
        self.follow = None           # the followed ant
        self.follow_parts = []       # its blits, the ant first
        self.outlines = {}           # (zoom, sprites and offsets) -> (sprites, surface, offset)
        self.zoom_ms = 0.0
        self.zoom_draws = 0
        self.full_redraw()
        self._paint_flora()
        self._roots_update()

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

    def full_redraw(self, lazy=False):
        """Rebuild the edge layer; paint all of base, or with lazy only the tiles in the
        current view (the rest are marked stale)."""
        w = self.world
        out = None if self.mat2 is None else (self.mat2, self.shade2, self.fac2)
        self.mat2, self.shade2, self.fac2 = E.build_strips(w.cells, w.shade, self.fields,
                                                           out=out)
        self.edge_builds += 1
        self.recolour(lazy)
        w.dirty.clear()

    def _tile_range(self, rect):
        """Tile index ranges (tx0, tx1, ty0, ty1), end exclusive, meeting a frame rectangle
        (x, y, w, h) in px."""
        tp = C.EDGE_TILE * C.SCALE
        nx, ny = -(-C.GRID_W // C.EDGE_TILE), -(-C.GRID_H // C.EDGE_TILE)
        x, y, w, h = rect
        return (max(0, x // tp), min(nx, -(-(x + w) // tp)),
                max(0, y // tp), min(ny, -(-(y + h) // tp)))

    def _paint_tiles(self, tx0, tx1, ty0, ty1):
        """Colour the edge layer of a block of tiles into base, and clear their stale mark."""
        tp = C.EDGE_TILE * C.SCALE
        if tx1 <= tx0 or ty1 <= ty0:
            return
        x0, x1 = tx0 * tp, min(C.GRID_W * C.SCALE, tx1 * tp)
        y0, y1 = ty0 * tp, min(C.GRID_H * C.SCALE, ty1 * tp)
        sl = (slice(y0, y1), slice(x0, x1))
        rgb = paint(self.lut, self.mat2[sl], self.shade2[sl], self.fac2[sl])
        pygame.surfarray.blit_array(self.base.subsurface((x0, y0, x1 - x0, y1 - y0)),
                                    rgb.transpose(1, 0, 2))
        self.stale[ty0:ty1, tx0:tx1] = False
        self.recolour_tiles += (tx1 - tx0) * (ty1 - ty0)

    def recolour(self, lazy=False):
        """Colour the cached edge layer into base; no geometry rebuild. Not lazy: all of it,
        a tile row at a time. Lazy: only the tiles meeting the current view; every other
        tile is marked stale and painted when it comes into view."""
        nx, ny = -(-C.GRID_W // C.EDGE_TILE), -(-C.GRID_H // C.EDGE_TILE)
        self.stale = np.ones((ny, nx), bool)
        if lazy and self.cur_view is not None:
            self._paint_tiles(*self._tile_range(self.cur_view))
            return
        for ty in range(ny):
            self._paint_tiles(0, nx, ty, ty + 1)

    def _paint_stale(self, rect):
        """Paint the stale tiles that meet the frame rectangle."""
        tx0, tx1, ty0, ty1 = self._tile_range(rect)
        if self.stale[ty0:ty1, tx0:tx1].any():
            self._paint_tiles(tx0, tx1, ty0, ty1)

    def _redraw_tiles(self):
        w = self.world
        t0 = time.perf_counter()
        tiles = E.tiles_for(w.dirty)
        if len(tiles) > C.EDGE_FULL:
            self.full_redraw(lazy=True)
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
                self.stale[ty, tx] = False
        self.edge_tiles += len(tiles)
        self.edge_ms += (time.perf_counter() - t0) * 1000
        w.dirty.clear()

    def _wet_step(self, season):
        """The weather's wetness step; 0 in winter, so snow stays white."""
        w = self.sky.weather
        return 0.0 if w is None or season == "winter" else round(w.wet * C.WET_STEPS) / C.WET_STEPS

    def _season(self):
        """The season to draw: the fixed look, else the colony clock's (read from t, so a
        loaded colony's first frame is right), else summer."""
        if self.fixed_season:
            return self.fixed_season
        if self.colony is None:
            return "summer"
        return SE.at(getattr(self.colony, "t", 0.0))[0]

    def _season_palette(self, name):
        return self.base_palette if name == "summer" else PAL.world(name)

    def set_tone(self, light, wet=0.0, season=None):
        """Rebuild the colour table when the ground light, wetness step or season changed."""
        season = season or self.season
        if (light, wet, season) == (self.light, self.wet, self.season):
            return False
        self.light, self.wet = light, wet
        if season != self.season:
            self.season = season
            self.palette = self._season_palette(season)
            self.drift.set_season(season)
        self.lut = build_lut(self.palette, light, wet)
        self.recolour(lazy=True)
        self._paint_flora()
        return True

    def _tone(self, rgb):
        """A plant colour at the ground's light and the grass wet factor (as build_lut)."""
        k = C.WET_DARK.get("grass", 0.0) * self.wet
        c = np.array(rgb, dtype=np.float64)
        if k:
            c = np.rint(c * (1 - k))
        if self.light != 1.0:
            c = np.rint(c * self.light)
        return tuple(int(v) for v in np.clip(c, 0, 255))

    def _flora_state(self):
        """What the layer shows: per plant, whether it shows and the surface rows under its
        blade bases."""
        w = self.world
        sf = w.surface
        out = []
        for p in self.plants:
            if not PL.shown(w, p):
                out.append(None)
            elif "blades" in p:
                out.append(tuple(sf[(2 * p["x"] + b["dx"]) // 2] for b in p["blades"]))
            else:
                out.append(sf[p["x"]])
        for sh in self.shrubs:
            out.append(int(sf[sh["x"]]) if PL.shrub_shown(w, sh) else None)
        if self.season == "spring":
            for f in self.flowers:
                out.append(int(sf[f["x"]]) if PL.flower_shown(w, f) else None)
        elif self.season == "autumn":
            for f in self.fallen:
                out.append(int(sf[f["x"]]) if PL.fallen_shown(w, f) else None)
        elif self.season == "winter":
            out.append(tuple(sf))            # the snow follows every column
        return tuple(out)

    def _flora_band(self):
        """Frame rows (top, height) of the plant band: the tallest blade above the highest
        surface to just under the lowest."""
        sf = self.world.surface
        top = max(0, 2 * min(sf) - 2 * C.PLANT_BLADE_H[1] - 4)
        for sh in self.shrubs:
            top = min(top, max(0, 2 * int(sf[sh["x"]]) + 1 - sh["h"] - 4))
        bottom = min(C.GRID_H * C.SCALE, 2 * max(sf) + 2)
        return top, bottom - top

    def _paint_flora(self, k=None):
        """Draw every shown plant into the band layer (colorkey elsewhere). With a sway frame
        index k, draw the painted span into a new span-sized surface, bent by the wind step
        the frames are built for, and return it (nothing else changes)."""
        t0 = time.perf_counter()
        w = self.world
        y0, h = self._flora_band()
        size = (C.GRID_W * C.SCALE, h)
        if k is None:
            if self.flora is None or self.flora.get_size() != size:
                self.flora = pygame.Surface(size)
                self.flora.set_colorkey(COLORKEY)
            self.flora_y0 = y0
            if self.cur_view is None:
                vw = camera.SCREEN_W
                vx = (C.GRID_W * C.SCALE - vw) // 2
            else:
                vx, vw = self.cur_view[0], self.cur_view[2]
            span = (max(0, vx - FLORA_MARGIN), min(size[0], vx + vw + FLORA_MARGIN))
            self.flora_span = span
            fl = self.flora
            ox = 0
        else:
            span = self.flora_span
            fl = pygame.Surface((span[1] - span[0], h))
            fl.set_colorkey(COLORKEY)
            ox = span[0]
        ws = self.sway_ws if k is not None else 0.0
        fl.fill(COLORKEY)
        pal = self.palette
        if k is None:
            self.dew_painted = getattr(self.colony, "dew_step", 0)
        blade = [self._tone(c) for c in pal["blade"]]
        clover, hi = self._tone(pal["clover"]), self._tone(pal["clover_hi"])
        stalk = self._tone(pal["stalk"])
        sf = w.surface
        bark, stem = self._tone(pal["shrub_bark"]), self._tone(pal["shrub_stem"])
        leaf = [self._tone(c) for c in pal["shrub_leaf"]]
        n = 0
        for p, box in zip(self.plants, self.plant_box):
            if not PL.shown(w, p):
                continue
            n += 1
            if box[1] < span[0] or box[0] > span[1]:
                continue
            x = p["x"]
            if "blades" in p:
                for b in p["blades"]:
                    bx = 2 * x + b["dx"]
                    by = 2 * sf[bx // 2] + 1 - y0
                    if ws:
                        b = {**b, "lean": b["lean"] + WD.bend(C.SWAY_PX * ws, WD.phase(bx), k)}
                    poly, mid = PL.blade_outline(b, bx - ox, by)
                    pygame.draw.polygon(fl, blade[b["shade"]], [(round(a), round(c)) for a, c in poly])
                    if b["w"] >= 4:
                        pygame.draw.lines(fl, blade[min(3, b["shade"] + 1)], False,
                                          [(round(a), round(c)) for a, c in mid])
                continue
            bx, by = 2 * x - ox, 2 * sf[x] + 1 - y0
            if p["kind"] == "clover":
                r = p["r"]
                for i, st in enumerate(p["stems"]):
                    sx, top = bx + st["dx"], by - st["h"]
                    pygame.draw.line(fl, stalk, (bx, by), (sx, top), 2)
                    col = hi if i % 2 else clover
                    for dx, dy in ((-9, 0), (9, 0), (0, -10)):
                        pygame.draw.circle(fl, col, (sx + dx, top + dy), r)
            else:
                for i, lf in enumerate(p["leaves"]):
                    sd, ln, rise = lf["side"], lf["len"], lf["rise"]
                    pts = [(bx, by), (bx + sd * ln * 0.4, by - rise - 5),
                           (bx + sd * ln, by - rise), (bx + sd * ln * 0.4, by - rise + 3)]
                    pygame.draw.polygon(fl, hi if i % 2 else clover,
                                        [(round(a), round(c)) for a, c in pts])
        if k is None:
            self._paint_dew(fl, span, ox, y0)
        # Shrubs after the grass, so they stand in front of it (owner, 2026-12-23).
        ns = 0
        spots = []                   # frame points of the shrub leaves, for falling leaves
        for sh, box in zip(self.shrubs, self.shrub_box):
            if not PL.shrub_shown(w, sh):
                continue
            ns += 1
            if box[1] < span[0] or box[0] > span[1]:
                continue
            bx, by = 2 * sh["x"] + 1, 2 * int(sf[sh["x"]]) + 1 - y0
            amp = C.SWAY_PX * C.SWAY_SHRUB_K * ws
            sway = WD.bend(amp, WD.phase(bx), k) if ws else 0.0
            hh = float(sh["h"])

            def sx(dx, dy):
                return dx + sway * (max(0, -dy) / hh) ** 2 if sway else dx
            bx -= ox
            for st in sh["stems"]:
                col = bark if sh["form"] == "sapling" and st["w"] > 2 else stem
                pygame.draw.lines(fl, col, False,
                                  [(round(bx + sx(dx, dy)), by + dy) for dx, dy in st["pts"]],
                                  st["w"])
            if k is None and self.season == "autumn":
                spots.extend((bx + ox + dx, by + y0 + dy) for dx, dy, _, _ in sh["leaves"])
            for dx, dy, r, shade in sh["leaves"]:
                pygame.draw.circle(fl, leaf[shade], (round(bx + sx(dx, dy)), by + dy), r)
        self.shrubs_shown = ns
        if self.season == "spring":
            self._paint_flowers(fl, span, ox, y0, stalk, ws, k)
        elif self.season == "autumn":
            self._paint_fallen(fl, span, ox, y0)
        elif self.season == "winter":
            self._paint_frost(fl, span, ox)
            self._paint_snow(fl, span, ox, y0)
        if k is not None:
            self.sway_builds += 1
            self.sway_ms += (time.perf_counter() - t0) * 1000
            return fl
        self.flora_shown = n
        self.drift.spots = spots
        self.flora_key = self._flora_state()
        self.flora_rev = w.surface_rev
        self.flora_builds += 1
        self.flora_ms += (time.perf_counter() - t0) * 1000

    def _paint_flowers(self, fl, span, ox, y0, stalk, ws, k):
        """A 1 px stalk and a cross of petals with a middle; in a sway frame the top moves
        and the foot stays."""
        w = self.world
        petals = [self._tone(c) for c in PAL.FLOWER["petal"]]
        hearts = [self._tone(c) for c in PAL.FLOWER["heart"]]
        for f in self.flowers:
            bx = 2 * f["x"]
            if not span[0] - 8 <= bx <= span[1] + 8 or not PL.flower_shown(w, f):
                continue
            by = 2 * int(w.surface[f["x"]]) + 1 - y0
            sway = round(WD.bend(C.SWAY_PX * C.SWAY_SHRUB_K * ws, WD.phase(bx), k)) if ws else 0
            tx, ty = bx - ox + sway, by - f["h"]
            pygame.draw.line(fl, stalk, (bx - ox, by), (tx, ty), 1)
            petal = petals[f["c"]]
            fl.fill(petal, (tx - 1, ty - 1, 3, 1))
            fl.fill(petal, (tx, ty - 2, 1, 3))
            fl.set_at((tx, ty - 1), hearts[f["c"]])

    def _paint_fallen(self, fl, span, ox, y0):
        """Lying leaves at the soil line, the right half darker; they do not sway."""
        w = self.world
        lw, lh = C.FALLEN_PX
        cols = [(self._tone(c), self._tone(tuple(int(v * 0.85) for v in c)))
                for c in PAL.FALLEN]
        for f in self.fallen:
            bx = 2 * f["x"]
            if not span[0] - lw < bx < span[1] or not PL.fallen_shown(w, f):
                continue
            y = 2 * int(w.surface[f["x"]]) - y0
            light, dark = cols[f["c"]]
            fl.fill(light, (bx - ox, y - lh, lw // 2, lh + 1))
            fl.fill(dark, (bx - ox + lw // 2, y - lh, lw - lw // 2, lh + 1))

    def _paint_frost(self, fl, span, ox):
        """The top pixel of every plant edge with nothing above it, in the painted span."""
        px = pygame.surfarray.pixels2d(fl)
        a = px[span[0] - ox:span[1] - ox]
        m = a != fl.map_rgb(COLORKEY)
        m[:, 1:] &= ~m[:, :-1]
        a[m] = fl.map_rgb(self._tone(PAL.SNOW["frost"]))
        del a, px                            # unlock the surface

    def _paint_snow(self, fl, span, ox, y0):
        """Snow on the soil, per column: depth px above the surface to 2 px below it. The
        ground is drawn over it, so ragged soil edges show no sky."""
        sf = self.world.surface
        body, shade, top = (self._tone(PAL.SNOW[n]) for n in ("body", "shade", "top"))
        for x in range(span[0] // 2, span[1] // 2):
            d = self.snow[x]
            y = 2 * int(sf[x]) - y0
            bx = 2 * x - ox
            fl.fill(body, (bx, y - d, 2, d + 3))
            fl.fill(shade, (bx, y - 1, 2, 4))
            fl.fill(top, (bx, y - d, 2, 1))

    def _flora_check(self, touched):
        """Repaint the layer when a plant appeared, vanished or moved with the surface.
        True when it was repainted."""
        w = self.world
        if not touched and w.surface_rev == self.flora_rev:
            return False
        self.flora_rev = w.surface_rev
        if self._flora_state() == self.flora_key:
            return False
        self._paint_flora()
        return True

    def _sway_update(self):
        """Keep the sway frames for the wind: freed under SWAY_MIN, cleared when the wind step,
        the tone, the surface under a plant or the painted span changed, one built per call.
        True when the frame to show differs from the one composed last."""
        wx = self.sky.weather
        ws = WD.wind_step(wx.wind) if wx is not None else 0.0
        if self.sky.water:          # --water holds the dew, which sway frames do not paint
            ws = 0.0
        if ws == 0.0:
            if self.sway_shown is not None or any(f is not None for f in self.sway):
                self.sway = [None] * C.SWAY_FRAMES
                self.sway_key = None
                self.sway_shown = None
                return True
            return False
        key = (ws, self.light, self.wet, self.season, self.flora_key, self.flora_span)
        if key != self.sway_key:
            self.sway = [None] * C.SWAY_FRAMES
            self.sway_key = key
            self.sway_ws = ws
            self.sway_shown = None
        k = int(self.mono() / C.SWAY_STEP_S) % C.SWAY_FRAMES
        if self.sway[k] is None:
            self.sway[k] = self._paint_flora(k)
        return k != self.sway_shown

    def _on_stems(self, col):
        """True when a climber, milker or a ladybird on its stem is on the colony."""
        cr = col.creature
        if cr is not None and cr.kind == "ladybird" and cr.state in ("climb", "wait", "fly"):
            return True
        if any(a.climb > 0 for a in col.workers) or any(f.climb > 0 for f in col.flyers):
            return True
        lo, hi = self.food_span
        return any(lo <= x < hi for _, _, x in self._cl_pos())

    def _cl_pos(self):
        """The aphid clusters with their frame px x, built once; none in winter."""
        if self.season == "winter":
            return []
        if self.cl_pos is None:
            self.cl_pos = [(i, len(cl["aphids"]), 2 * self.stems[cl["stem"]]["x"]
                            + self.stems[cl["stem"]]["bx"]) for i, cl in enumerate(self.clusters)]
        return self.cl_pos

    def _aphid_sprites(self):
        key = (self.light, self.wet)
        if key != self.aphid_key:
            body, hi = (self._tone(c) for c in self.palette["aphid"])
            a = pygame.Surface((3, 3), pygame.SRCALPHA)
            a.fill(body, (0, 1, 3, 1))
            a.fill(body, (1, 0, 1, 3))
            a.set_at((1, 0), hi)
            d = pygame.Surface((2, 2), pygame.SRCALPHA)
            d.fill(self._tone(self.palette["honeydew"]))
            self.aphid_key, self.aphid_spr = key, (a, d)
        return self.aphid_spr

    def _creature_frame(self, cr):
        if cr is not self.cr_ref:
            self.cr_ref = cr
            self.cr_t0 = self.pose_rng.uniform(0, 4.0)
        return poses.creature_frame(cr, self.mono(), self.cr_t0)

    def _stem_x(self, st, py):
        """Sideways sway offset (frame px) of the point at stem height -py in the frame shown."""
        k = self.sway_shown
        return 0.0 if k is None else WD.stem_dx(st, -py, self.sway_ws, k)

    def draw(self, screen, view=None, badge=None, follow=None, caption=None, signs=()):
        """view: (x, y, w, h, zoom) of the frame to show (frame pixels, 2 per cell), or None
        for the screen-sized view at zoom 1 on the frame centre; badge: a surface for the top
        right, or None; follow: the ant to outline, or None; caption: a surface for the bottom
        left, or None; signs: [(surface, place)] of the event sign. Only that view is composed. Returns False when nothing changed and the
        screen was left alone."""
        if view is None:
            vw, vh = camera.SCREEN_W, camera.SCREEN_H
            view = ((C.GRID_W * C.SCALE - vw) // 2, (C.GRID_H * C.SCALE - vh) // 2, vw, vh, 1)
        vx, vy, vw, vh, z = view
        rect = (vx, vy, vw, vh)
        self.cur_view = rect
        w = self.world
        moved = not (self.flora_span[0] <= vx and vx + vw <= self.flora_span[1])
        season = self._season()
        self.sky.set_season(season)
        changed = self.sky.refresh()
        if self.sky.move((vx // C.SCALE, -(-(vx + vw) // C.SCALE))):
            changed = True
        if self.set_tone(self.sky.light, self._wet_step(season), season):
            changed = True
        touched = False
        if w.dirty:
            sf, cols = w.surface, self.plant_cols
            touched = any(cols[x] and abs(y - sf[x]) <= 1 for x, y in w.dirty)
            for i, spr in enumerate(self.root_spr):
                if spr is not None and not self.root_stale[i]:
                    (sp, (fx, fy)) = spr
                    bx0, by0 = fx // 2, fy // 2
                    bx1, by1 = (fx + sp.get_width() - 1) // 2, (fy + sp.get_height() - 1) // 2
                    if any(bx0 <= x <= bx1 and by0 <= y <= by1 for x, y in w.dirty):
                        self.root_stale[i] = True
            self._redraw_tiles()
            changed = True
        if self._roots_update():
            changed = True
        if self._flora_check(touched):
            changed = True
        elif getattr(self.colony, "dew_step", 0) != self.dew_painted:
            self._paint_flora()
            changed = True
        elif moved and self.flora_span != (max(0, vx - FLORA_MARGIN),
                                           min(C.GRID_W * C.SCALE, vx + vw + FLORA_MARGIN)):
            self._paint_flora()      # the view left the painted part of the world
            changed = True
        sway_moved = self._sway_update()
        if sway_moved:
            changed = True
        if self.stale is not None and self.stale.any():
            self._paint_stale(rect)
        size = (vw, vh)
        if (self.big is None or self.big_size != size
                or self.big.get_bitsize() != screen.get_bitsize()):
            self.big = pygame.Surface(size, 0, screen)
            self.big_size = size
            changed = True
        if self.scene is None or self.scene.get_bitsize() != screen.get_bitsize():
            self.scene = pygame.Surface((C.GRID_W, C.SKY_H), 0, screen)
            changed = True
        col = self.colony
        ants_changed = col is not None and col.version != self.drawn_version
        if col is not None and self._anim_update(rect):
            ants_changed = True
        if col is not None and self._pose_update(rect):
            ants_changed = True
        if col is not None and col.nest is not None and ST.drawn(col) is not self.drawn_store:
            ants_changed = True
        if self.show_trails and self._trail_key() != self.trail_key:
            ants_changed = True
        if sway_moved and col is not None and self._on_stems(col):
            ants_changed = True
        if follow is not self.follow:
            self.follow = follow
            self.follow_parts = []
            self.outlines.clear()
            ants_changed = True
        wx = self.sky.weather
        raining = wx is not None and self.rain.step(w, wx.rain, wx.wind, rect,
                                                   snow=self.season == "winter")
        if raining:
            ants_changed = True
        drifting = self.drift.step(w, wx.wind if wx is not None else 0.0, rect)
        spidering = self._spider_step(rect)
        if self._quarry_step(rect):
            spidering = True
        if self._intruder_step(rect):
            spidering = True
        if self._worm_step(rect):
            spidering = True
        if self._flight_step(rect):
            spidering = True
        if self.card_dirty:
            self.card_dirty = False
            changed = True
        water = self._water_key()
        if water != self.drawn_water:
            self.drawn_water = water
            changed = True
        flood = self._flood_key()
        if flood != self.drawn_flood:
            self.drawn_flood = flood
            changed = True
        if (view != self.drawn_view or badge is not self.drawn_badge
                or caption is not self.drawn_caption):
            self.drawn_view = view
            self.drawn_badge = badge
            self.drawn_caption = caption
            changed = True
        signs = list(signs)
        if signs != self.drawn_signs:       # on top of everything: nothing to compose again
            self.drawn_signs = signs
            spidering = True
        if not changed and not ants_changed and not drifting and not spidering:
            return False
        if changed:
            self._compose_big(rect)
        lo, hi = self.food_span
        if col is not None and (ants_changed or not self.blit_list
                                or self.blits_light != self.light
                                or self.blits_season != self.season
                                or not lo <= vx or vx + vw > hi):
            self._build_blits()
        t0 = time.perf_counter() if z > 1 else 0.0
        if z <= 1 and size == screen.get_size():
            target = screen
        else:
            if self.frame is None or self.frame.get_size() != size \
                    or self.frame.get_bitsize() != screen.get_bitsize():
                self.frame = pygame.Surface(size, 0, screen)
            target = self.frame
        target.blit(self.big, (0, 0))
        if raining:
            if self.season == "winter":
                self.rain.draw(target, mix(self.sky.low, PAL.SNOW["body"], 0.85), snow=True)
            else:
                self.rain.draw(target, mix(self.sky.low, SKY["drop"], 0.7))
        if self.drift.items:
            self.drift.draw(target, rect, self.light)
        if self.quarry_blits:           # under the ants
            target.blits([(sp, (x - vx, y - vy)) for sp, (x, y) in self.quarry_blits], False)
        if self.worm_blit is not None:      # under the ants
            sp, (x, y) = self.worm_blit
            target.blit(sp, (x - vx, y - vy))
        if self.beetle_blit is not None:    # under the ants
            sp, (x, y) = self.beetle_blit
            target.blit(sp, (x - vx, y - vy))
        if self.blit_list:
            ex, ey = vx + vw, vy + vh
            seen = [(sp, (x - vx, y - vy)) for sp, (x, y) in self.blit_list
                    if x < ex and y < ey and x + sp.get_width() > vx and y + sp.get_height() > vy]
            if seen:
                target.blits(seen, False)
        if self.flight_blits:
            target.blits([(sp, (x - vx, y - vy)) for sp, (x, y) in self.flight_blits], False)
        if self.gait is not None:
            self._draw_spider(target, vx, vy)
        if self.show_trails:
            self._draw_trails(target, rect)
        if z > 1:
            zsize = (vw * z, vh * z)
            if self.zoomed is None or self.zoomed.get_size() != zsize \
                    or self.zoomed.get_bitsize() != screen.get_bitsize():
                self.zoomed = pygame.Surface(zsize, 0, screen)
            pygame.transform.scale(self.frame, zsize, self.zoomed)
            screen.blit(self.zoomed, (0, 0))
            self.zoom_ms += (time.perf_counter() - t0) * 1000
            self.zoom_draws += 1
        elif target is not screen:
            screen.blit(target, (0, 0))
        if self.card is None and self.follow_parts:
            self._draw_outline(screen, vx, vy, z)
        if self.card is None and caption is not None:
            screen.blit(caption, (CAPTION_IN,
                                  screen.get_height() - CAPTION_IN - caption.get_height()))
        if self.card is None and signs:
            screen.blits(signs, False)
        if self.card is not None:
            screen.blit(self.card, (CARD_X, CARD_Y))
        elif badge is not None:
            screen.blit(badge, (screen.get_width() - BADGE_IN - badge.get_width(), BADGE_IN))
        if col is not None:
            self.drawn_version = col.version
            self.drawn_store = ST.drawn(col) if col.nest is not None else None
        self.frames += 1
        return True

    def _draw_outline(self, screen, vx, vy, z):
        parts = self.follow_parts
        x, y = parts[0][1]
        key = (z, tuple((id(sp), px - x, py - y) for sp, (px, py) in parts))
        hit = self.outlines.get(key)
        if hit is None:
            if len(self.outlines) >= OUTLINES_MAX:
                self.outlines.clear()
            surf, off = FOL.outline(parts, z)
            hit = self.outlines[key] = ([sp for sp, _ in parts], surf, off)   # keeps the ids
        _, surf, (dx, dy) = hit
        screen.blit(surf, ((x - vx) * z + dx, (y - vy) * z + dy))

    def _compose_big(self, rect):
        """The view's sky (the covered cells scaled 2x) and ground into big. Only the covered
        part of the sky layer is drawn: the gradient rows, then the clouds that reach it."""
        vx, vy, vw, vh = rect
        S = C.SCALE
        cx0, cx1 = vx // S, -(-(vx + vw) // S)
        cy0, cy1 = vy // S, min(C.SKY_H, -(-(vy + vh) // S))
        if cy1 > cy0:
            sc = self.scene
            area = (cx0, cy0, cx1 - cx0, cy1 - cy0)
            sc.blit(self.sky.surface, (cx0, cy0), area)
            for c in self.sky.visible_clouds():
                if c.ix < cx1 and c.ix + c.w > cx0 and c.y < cy1 and c.y + c.sprite.get_height() > cy0:
                    sc.blit(c.sprite, (c.ix, c.y), None)
            sub = sc.subsurface(area)
            bsize = (S * area[2], S * area[3])
            if self.sky_big is None or self.sky_big.get_size() != bsize \
                    or self.sky_big.get_bitsize() != sc.get_bitsize():
                self.sky_big = pygame.Surface(bsize, 0, sc)
            pygame.transform.scale(sub, bsize, self.sky_big)
            self.big.blit(self.sky_big, (S * cx0 - vx, S * cy0 - vy))
        fl = self.flora
        ya, yb = max(vy, self.flora_y0), min(vy + vh, self.flora_y0 + fl.get_height())
        k = int(self.mono() / C.SWAY_STEP_S) % C.SWAY_FRAMES if self.sway_key is not None else None
        sw = self.sway[k] if k is not None else None
        self.sway_shown = k if sw is not None else None
        if yb > ya and sw is not None:
            s0 = self.flora_span[0]
            xa, xb = max(vx, s0), min(vx + vw, s0 + sw.get_width())
            if xb > xa:
                self.big.blit(sw, (xa - vx, ya - vy), (xa - s0, ya - self.flora_y0, xb - xa, yb - ya))
        elif yb > ya:
            self.big.blit(fl, (0, ya - vy), (vx, ya - self.flora_y0, vw, yb - ya))
        self.big.blit(self.base, (0, 0), rect)
        for spr in self.root_spr:
            if spr is None:
                continue
            sf_, (fx, fy) = spr
            if fx < vx + vw and fy < vy + vh and fx + sf_.get_width() > vx \
                    and fy + sf_.get_height() > vy:
                self.big.blit(sf_, (fx - vx, fy - vy))
        self._draw_puddles(rect)
        self._draw_flood(rect)
        self.scene_builds += 1

    def _flood_key(self):
        col = self.colony
        if col is None or not getattr(col, "flood_cells", None):
            return None
        return col.flood_rev, self.light

    def _draw_flood(self, rect):
        """The water in a flooded room: solid, the top pixel row light where open air is above
        (phase 17 block 2). Under the ants, the brood and the refuse."""
        if self._flood_key() is None:
            return
        cells, w = self.colony.flood_cells, self.world
        vx, vy, vw, vh = rect
        body, top = dim(PAL.WATER["body"], self.light), dim(PAL.WATER["top"], self.light)
        S = C.SCALE
        rows = {}
        for x, y in cells:
            if vx - S < S * x < vx + vw and vy - S < S * y < vy + vh:
                rows.setdefault(y, []).append(x)
        for y, xs in rows.items():
            open_top = [x for x in xs if (x, y - 1) not in cells and w.is_open(x, y - 1)]
            for colour, some, height in ((body, xs, S), (top, open_top, 1)):
                some.sort()
                first = 0
                for i, x in enumerate(some):
                    if i + 1 == len(some) or some[i + 1] != x + 1:
                        self.big.fill(colour, (S * some[first] - vx, S * y - vy,
                                               S * (x - some[first] + 1), height))
                        first = i + 1

    def _water_key(self):
        col = self.colony
        if col is None or self.season == "winter" or not getattr(col, "puddle_step", 0):
            return None
        return col.puddle_step, tuple(col.puddles), self.light

    def _draw_puddles(self, rect):
        """Water in the dips: above the surface row and cut into the ground, the lower rows
        shorter and the top row light."""
        key = self._water_key()
        if key is None:
            return
        step, pools, light = key
        vx, vy, vw, _ = rect
        body, top = dim(PAL.WATER["body"], light), dim(PAL.WATER["top"], light)
        above, below = (2, 3) if step > 2 else (1, 2)
        for pool in pools:
            x0, x1 = WA.span(pool, step)
            left, width = C.SCALE * x0, C.SCALE * (x1 - x0 + 1)
            if left >= vx + vw or left + width <= vx:
                continue
            x, y = left - vx, C.SCALE * int(self.world.surface[pool[0]]) - vy
            self.big.fill(body, (x, y - above, width, above))
            self.big.fill(top, (x + 1, y - above, width - 2, 1))
            for d in range(below):
                if width - 4 * d - 2 > 0:
                    self.big.fill(body, (x + 2 * d + 1, y + d, width - 4 * d - 2, 1))

    def _paint_dew(self, fl, span, ox, y0):
        """The hanging drops on the shown grass, 2 px with a white spot."""
        col = self.colony
        if col is None or not getattr(col, "dew_step", 0) or self.season == "winter":
            return
        w = self.world
        drop, hi = dim(PAL.WATER["dew"], self.light), dim(PAL.WATER["hi"], self.light)
        for d in WA.dew_shown(col):
            p = self.plants[d["plant"]]
            b = p["blades"][d["blade"]]
            bx = 2 * p["x"] + b["dx"]
            if not span[0] <= bx <= span[1] or not PL.shown(w, p):
                continue
            x = round(WA.blade_x(p, d["blade"], d["px"])) - ox
            y = 2 * int(w.surface[bx // 2]) + 1 - y0 - d["px"]
            fl.fill(drop, (x, y, 2, 2))
            fl.set_at((x, y), hi)

    def _roots_update(self):
        """Rebuild the root sprites that are stale or whose base row or tone changed. True
        when any was rebuilt."""
        w = self.world
        sf = w.surface
        any_built = False
        for i, sh in enumerate(self.shrubs):
            shown = PL.shrub_shown(w, sh)
            key = (self.light, int(sf[sh["x"]]), shown)
            if not self.root_stale[i] and key == self.root_key[i]:
                continue
            t0 = time.perf_counter()
            self.root_key[i] = key
            self.root_stale[i] = False
            self.root_spr[i] = self._build_roots(sh) if shown else None
            self.root_builds += 1
            any_built = True
            self.root_ms += (time.perf_counter() - t0) * 1000
        return any_built

    def _build_roots(self, sh):
        """(sprite, (frame x, frame y)): the shrub's root lines, kept only over solid cells."""
        w = self.world
        x0, y0, x1, y1 = sh["root_box"]
        ox, oy = 2 * sh["x"] + 1 + x0, 2 * int(w.surface[sh["x"]]) + 1 + y0
        sw, shh = x1 - x0 + 1, y1 - y0 + 1
        spr = pygame.Surface((sw, shh))
        spr.fill(COLORKEY)
        spr.set_colorkey(COLORKEY)
        cols = [self._tone(c) for c in self.palette["root"]]
        for i, ln in enumerate(sh["root_lines"]):
            pts = ln["pts"]
            for k, wd in enumerate(ln["w"]):
                a, b = pts[k], pts[k + 1]
                pygame.draw.line(spr, cols[(i + k) % 2], (a[0] - x0, a[1] - y0),
                                 (b[0] - x0, b[1] - y0), wd)
        cx0, cy0 = ox // 2, oy // 2
        cx1, cy1 = (ox + sw - 1) // 2, (oy + shh - 1) // 2
        cells = w.cells[max(0, cy0):cy1 + 1, max(0, cx0):cx1 + 1]
        opn = (cells == W.AIR) | (cells == W.TUNNEL) | (cells == W.HOLLOW)
        big = np.repeat(np.repeat(opn, 2, axis=0), 2, axis=1)
        offx, offy = ox - 2 * max(0, cx0), oy - 2 * max(0, cy0)
        mask = big[offy:offy + shh, offx:offx + sw]
        if mask.shape == (shh, sw) and mask.any():
            px = pygame.surfarray.pixels2d(spr)
            px[mask.T] = spr.map_rgb(COLORKEY)
            del px
        return spr, (ox, oy)

    def _trail_key(self):
        tr = self.colony.trails
        return (id(tr), tr.steps, tr.empty)

    def _draw_trails(self, target, rect):
        """Cells at or above PHER_SENSE in UI["trail"], alpha by strength, cut to the view
        (checks only)."""
        key = self._trail_key()
        cell = C.SCALE
        full = (C.GRID_W * cell, C.GRID_H * cell)
        if key != self.trail_key or self.trail_surf is None \
                or self.trail_surf.get_size() != full:
            self.trail_key = key
            if self.trail_surf is None or self.trail_surf.get_size() != full:
                self.trail_surf = pygame.Surface(full, pygame.SRCALPHA)
                self.trail_surf.fill(UI["trail"] + (0,))
            g = self.colony.trails.grid
            a = np.where(g >= C.PHER_SENSE,
                         np.minimum(200.0, 60.0 + 140.0 * g / C.PHER_MAX), 0.0).astype(np.uint8)
            a = np.repeat(np.repeat(a, cell, axis=0), cell, axis=1)
            px = pygame.surfarray.pixels_alpha(self.trail_surf)
            px[:, :] = a.T
            del px
        target.blit(self.trail_surf, (0, 0), rect)

    def _creature_blit(self, out, cr):
        """The passing creature: feet on the ground row, lifted by its hop or flight; a
        ladybird on its stem is drawn up the stem, to the right of it."""
        bank, lo, hi = self.bank, *self.food_span
        left = cr.dir < 0
        if cr.kind == "ladybird" and cr.state in ("climb", "wait", "fly"):
            st = self.stems[cr.stem]
            if not AP.shown(self.world, st):
                return
            px, py = AP.point(st, cr.lift)
            fx = 2 * st["x"] + st["bx"] + px + self._stem_x(st, py)
            fy = 2 * int(self.world.surface[st["x"]]) + 1 + py
            fy -= max(0.0, cr.lift - st["len"])      # in flight it rises past the tip
            if not lo <= fx < hi:
                return
            f = self._creature_frame(cr)
            s = bank.creature("ladybird", self.light, False, True, f)
            pad = round(2 * s.get_width() / 8) if f else 0     # the pose grid's empty top rows
            out.append((s, (round(fx) + 1 - pad, round(fy) - s.get_height() // 2)))
            return
        fx = 2 * cr.fx
        if not lo <= fx < hi:
            return
        s = bank.creature(cr.kind, self.light, left, False, self._creature_frame(cr))
        out.append((s, (round(fx) - s.get_width() // 2,
                        2 * cr.y + 2 - s.get_height() - round(cr.lift))))

    def _spider_step(self, rect):
        """Move the drawn spider and its feet towards the simulation's point, in real time.
        True when its picture changed."""
        s = self.colony.spider if self.colony is not None else None
        x = 0.0
        if s is not None:
            vx, vy, vw, vh = rect
            x, y = C.SCALE * s.fx, C.SCALE * s.y
            if not (vx - SPIDER_MARGIN <= x < vx + vw + SPIDER_MARGIN
                    and vy - SPIDER_MARGIN <= y < vy + vh + SPIDER_MARGIN):
                s = None
        if s is None:
            was = self.gait is not None
            self.gait = self.gait_of = self.gait_key = None
            self.gait_leap = False
            return was
        now = self.mono()
        dt = max(0.0, min(0.2, now - self.gait_t))
        self.gait_t = now
        g = self.gait
        if g is None or self.gait_of is not s or (abs(x - g.x) > SPIDER_JUMP
                                                   and not self.gait_leap):
            g = self.gait = G.Gait(C.SPIDER_LOOK, G.surface_ground(self.world), x, s.dir)
            self.gait_of = s
            self.gait_leap = False
        if s.state == "leap":
            g.leap(x, s.dir, s.frac)
            self.gait_leap = True
        elif self.gait_leap:
            g.leap(x, s.dir, 1.0)
            self.gait_leap = False
        else:
            to = x if abs(x - g.x) < 0.5 else g.x + (x - g.x) * min(1.0, dt / SPIDER_FOLLOW_S)
            g.step(to, s.dir, dt)
        key = (g.key(), s.meal is not None)
        changed = key != self.gait_key
        self.gait_key = key
        return changed

    def _prey_blits(self, kind, x, direction, segments, dead):
        """The segments of a body with its middle at column x, each on the ground of its own
        column (and on the snow, a dead one in winter)."""
        out, surf = [], self.world.surface
        mid = C.SCALE * x + 1
        winter = dead and self.season == "winter"
        for dx, lift, i in segments:
            s = self.bank.prey_part(kind, i, dead, self.light)
            px = mid + direction * dx
            c = max(0, min(C.GRID_W - 1, int(px // C.SCALE)))
            foot = C.SCALE * int(surf[c]) - (self.snow[c] if winter else 0)
            out.append((s, (round(px - s.get_width() / 2),
                            round(foot - s.get_height() - lift))))
        return out

    def _quarry_step(self, rect):
        """Work out the living big prey's picture, 8 a real second, only near the view.
        True when it changed."""
        q = self.colony.quarry if self.colony is not None else None
        if q is not None:
            vx, vw = rect[0], rect[2]
            x = C.SCALE * q.fx
            if not vx - QUARRY_MARGIN <= x < vx + vw + QUARRY_MARGIN:
                q = None
        key = None
        if q is not None:
            t = int(self.mono() * 8) / 8
            state = "fight" if q.state == "fight" else "crawl"
            key = (q.kind, t, state, q.x, q.dir, round(q.out, 2), self.light)
        if key == self.quarry_key:
            return False
        self.quarry_key = key
        self.quarry_blits = [] if key is None else self._prey_blits(
            q.kind, q.x, q.dir, BPL.parts(q.kind, t, state, q.out), False)
        return True

    def _intruder_step(self, rect):
        """The digging beetle's picture, only near the view. True when it changed."""
        s = self.colony.intruder if self.colony is not None else None
        key = None
        if s is not None:
            vx, vy, vw, vh = rect
            at = s.s
            if s.state == "dig":            # on from one bite to the next
                c = max(0, min(C.GRID_W - 1, s.x)), max(0, min(C.GRID_H - 1, s.y))
                at = min(s.track.at[1], s.s + s.timer * C.BEETLE_DIG / self.world.dig_mult(*c))
            mx, my, _ = s.pose(at)
            x, y = C.SCALE * mx, C.SCALE * my
            if (vx - BEETLE_MARGIN <= x < vx + vw + BEETLE_MARGIN
                    and vy - BEETLE_MARGIN <= y < vy + vh + BEETLE_MARGIN):
                if self.beetle_at is not None:
                    self.beetle_way += min(BEETLE_STRIDE, math.dist(self.beetle_at, (x, y)))
                self.beetle_at = (x, y)
                a, b = s.track.point(at), s.track.point(at - C.BEETLE_LEN)
                nx, ny = a[0] - b[0], a[1] - b[1]
                if s.state == "flee":       # it goes out nose first
                    nx, ny = -nx, -ny
                left = nx < 0
                tilt = math.degrees(math.atan2(ny, -nx) if left else math.atan2(-ny, nx))
                step = int(self.beetle_way / BEETLE_STRIDE) % 2
                key = (self.light, left, step, round(tilt / 15) * 15, round(x), round(y))
        if key is None:
            self.beetle_at = None
        if key == self.beetle_key:
            return False
        self.beetle_key = key
        self.beetle_blit = None
        if key is not None:
            sp = self.bank.intruder(*key[:4])
            self.beetle_blit = (sp, (key[4] - sp.get_width() // 2,
                                     key[5] - sp.get_height() // 2 + BEETLE_DOWN))
        return True

    def _worm_step(self, rect):
        """The earthworm's picture, only near the view; made again when it changed."""
        s = self.colony.worm if self.colony is not None else None
        key = None
        if s is not None:
            vx, vy, vw, vh = rect
            at = s.s
            if s.state == "dig":            # on from one bite to the next
                at += s.timer * C.WORM_DIG
                if s.route.visit:
                    at = min(at, len(s.route.points) - 1.0)
            half = round(at * 2)
            hx, hy = s.route.point(half / 2)
            x, y = C.SCALE * hx, C.SCALE * hy
            reach = WORM_MARGIN + C.SCALE * C.WORM_LEN
            if vx - reach <= x < vx + vw + reach and vy - reach <= y < vy + vh + reach:
                key = (self.light, half, id(s))
        if key == self.worm_key:
            return False
        self.worm_key = key
        self.worm_blit = None
        if key is not None:
            half = key[1]
            pts = []
            for j in range(2 * C.WORM_LEN + 1):
                px, py = s.route.point(half / 2 - C.WORM_LEN + j / 2)
                pts.append((C.SCALE * px + 1, C.SCALE * py + 1))
            x0 = int(min(p[0] for p in pts)) - WORM_PAD
            y0 = int(min(p[1] for p in pts)) - WORM_PAD
            sp = pygame.Surface((int(max(p[0] for p in pts)) + WORM_PAD - x0,
                                 int(max(p[1] for p in pts)) + WORM_PAD - y0))
            sp.fill(COLORKEY)
            sp.set_colorkey(COLORKEY)
            cols = {n: dim(c, self.light) for n, c in PAL.BIG_PREY["worm"].items()}
            draw_worm(sp, [(px - x0, py - y0) for px, py in pts], half * 0.375, cols)
            self.worm_blit = (sp, (x0, y0))
            self.worm_builds += 1
        return True

    def _draw_spider(self, out, vx, vy):
        """Far legs, body, near legs, in view coordinates."""
        g, k = self.gait, C.SPIDER_LOOK
        col = {n: dim(PAL.SPIDER[n], self.light) for n in ("leg", "joint", "far")}
        bx, by = g.x - vx, g.y - k["ride"] - vy
        slope = math.tan(math.radians(g.tilt))

        def leg(i, colour, joint):
            hx = bx + g.dir * k["hips"][i % 4]
            hy = by - (hx - bx) * slope
            fx, fy = g.feet[i][0] - vx, g.feet[i][1] - vy
            kx, ky = G.knee(hx, hy, fx, fy, k["thigh"], k["shin"])
            h, n, f = ((round(px), round(py)) for px, py in ((hx, hy), (kx, ky), (fx, fy - 1)))
            pygame.draw.line(out, colour, h, n, 2 if i < 4 else 1)
            pygame.draw.line(out, colour, n, f)
            out.set_at(n, joint)

        for i in range(4, 8):
            leg(i, col["far"], col["far"])
        body, dx, dy = self.bank.spider_body(self.light, g.dir < 0, g.tilt_step())
        out.blit(body, (round(bx) + dx, round(by) + dy))
        meal = self.gait_of.meal
        if meal is not None:            # the ant in its jaws
            ant = self.bank.body_fresh[(meal["small"], 0 if g.dir > 0 else 4)]
            out.blit(ant, (round(bx) + g.dir * MEAL_PX - ant.get_width() // 2,
                           round(by) - ant.get_height() // 2))
        for i in range(4):
            leg(i, col["leg"], col["joint"])

    def _anim_update(self, rect):
        """Pick the brood items that wriggle or twitch (a few, in view). True when one
        changed frame since the last call."""
        col = self.colony
        act = self.anim.get("act")
        if not self.pile_pos or not col.brood:
            if act:
                act.clear()
            changed = bool(self.anim_sig)
            self.anim_sig = ()
            return changed
        now = self.mono()
        if now >= self.anim.get("next", 0.0):
            vx, vw = rect[0], rect[2]
            items = [(b, l, t) for b, l, t in self.pile_pos if l < vx + vw and l + 10 > vx]
            near = [(int(a.x), int(a.y)) for a in col.workers
                    if a.role != "test" and 2 * a.x < vx + vw + 12 and 2 * a.x + 12 > vx]
            gone = self.anim.pop("gone", [])
            BR.anim_pick(self.anim, items, near, now, self.anim_rng, gone)
            act = self.anim["act"]
        sig = tuple(sorted((k, BR.anim_on(e, now)) for k, e in (act or {}).items() if BR.anim_on(e, now)))
        if sig != self.anim_sig:
            self.anim_sig = sig
            return True
        return False

    def _pose_update(self, rect):
        """Pick the standing workers that show a pose. True when a shown frame changed."""
        col = self.colony
        now = self.mono()
        poses.pick(self.poses, col.workers, now, self.pose_rng, rect)
        poses.tend_pick(self.poses, col, now, self.pose_rng, rect)
        lo, hi = rect[0] - C.POSE_MARGIN_PX, rect[0] + rect[2] + C.POSE_MARGIN_PX
        emerging = [a for a in col.workers
                    if a.emerge > 0 and a.role != "test" and lo <= 2 * a.x <= hi]
        poses.nurse_pick(self.poses, emerging, col.workers, now)
        self.queen_pose_f = poses.queen_frame(col.queen, now, self.poses, self.pose_rng)
        self.extra_pose_f = {
            q.room: poses.queen_frame(q, now, self.poses, self.pose_rng, str(q.room))
            for q in col.extra_queens if lo <= 2 * q.x <= hi}
        cr = col.creature
        cf = None
        if cr is not None and lo <= 2 * cr.fx <= hi:
            cf = self._creature_frame(cr)
        act = poses.aphid_shift(self.poses, self._cl_pos(), now, self.pose_rng, (lo, hi))
        milkers = [a for a in col.workers if a.task == "milk"]
        drops = tuple(sorted(
            (i, d) for i, cl, x in ((i, self.clusters[i], x) for i, _, x in self._cl_pos())
            if milkers and lo <= x <= hi
            for d in [poses.aphid_drop(cl, cl["stem"], milkers)] if d is not None))
        sig = (poses.sig(self.poses, now), self.queen_pose_f,
               tuple(sorted(self.extra_pose_f.items())),
               tuple((id(a), poses.emerge_frame(a)[:3]) for a in emerging),
               cf, tuple(sorted((ci, e[0], e[2], e[3]) for ci, e in act.items())), drops)
        if sig != self.pose_sig:
            self.pose_sig = sig
            return True
        return False

    def _emerge_blits(self, out, a):
        """A worker coming out of its cocoon: the cocoon, then the case behind its tail with
        the front of the callow showing, then the whole callow. Walls and ceilings draw the
        plain callow only."""
        bank = self.bank
        bank.sprite_for(a)                          # updates the facing
        face = bank.facing(a)
        stage, px_out, name, _ = poses.emerge_frame(a)
        s = bank.callow_sprite(a, name, face)
        w, h = s.get_size()
        left, top = place_fine(w, h, a.x, a.y, a.normal)
        if a.normal != (0, -1):
            out.append((s, (left, top)))
            return
        case = bank.emerge_cocoon if stage == "cocoon" else bank.emerge_case
        cw, ch = case.get_size()
        east = face == 0
        out.append((case, (left - cw if east else left + w, top + h - ch)))
        if stage == "out":
            px = max(1, round(px_out * w / 14))
            key = (id(s), px)
            part = self.emerge_parts.get(key)
            if part is None:
                part = s.subsurface((w - px if east else 0, 0, px, h))
                self.emerge_parts[key] = part
            out.append((part, (left if east else left + w - px, top)))
        elif stage == "free":
            out.append((s, (left, top)))

    def _aphid_blits(self, out, lo, hi, col):
        """The aphids of the clusters in view, with the sway, a shifted one and the drop."""
        spr, drop = self._aphid_sprites()
        sf = self.world.surface
        shift = self.poses.get("aph") or {}
        milkers = [a for a in col.workers if a.task == "milk"]
        for ci, _, fx in self._cl_pos():
            if not lo - 80 <= fx < hi + 80:
                continue
            cl = self.clusters[ci]
            st = self.stems[cl["stem"]]
            if not AP.shown(self.world, st):
                continue
            fy = 2 * int(sf[st["x"]]) + 1
            e = shift.get(ci)
            dr = poses.aphid_drop(cl, cl["stem"], milkers) if milkers else None
            for j, (dx, dy) in enumerate(cl["aphids"]):
                cx, cy = fx + dx + round(self._stem_x(st, dy)), fy + dy
                if e is not None and e[0] == j:
                    cx, cy = cx + e[2], cy + e[3]
                out.append((spr, (cx - 1, cy - 1)))
                if dr == j:
                    out.append((drop, (cx - 1, cy + 2)))

    def _flight_step(self, rect):
        """The winged ants beating, in the air or pairing, only near the view. True when the
        picture changed."""
        col = self.colony
        flyers = col.flyers if col is not None else []
        keys, blits = [], []
        if flyers:
            vx, vy, vw, vh = rect
            now = self.mono()
            queens_first = sorted((f for f in flyers
                                   if f.state in ("beat", "air", "mate", "leave", "down")),
                                  key=lambda f: f.sex != "queen")
            for f in queens_first:
                x, y = f.fx, f.fy
                on_stem = f.state == "beat" and f.perch >= 0 and f.climb > 0
                if f.state == "beat":
                    if on_stem:
                        st = self.stems[f.perch]
                        px, py = AP.point(st, f.climb)
                        x = 2 * st["x"] + st["bx"] + px + self._stem_x(st, py)
                        y = 2 * int(self.world.surface[st["x"]]) + 1 + py
                    else:
                        x, y = 2 * f.x + 1, 2 * int(self.world.surface[f.x])
                if not (vx - FLIGHT_MARGIN <= x < vx + vw + FLIGHT_MARGIN
                        and vy - FLIGHT_MARGIN <= y < vy + vh + FLIGHT_MARGIN):
                    continue
                if f.state != "beat":       # a pair bobs as one
                    lead = f.mate if f.state == "mate" and f.sex == "male" else f
                    amp = 3.0
                    if f.state == "down":       # still by the time she stands
                        amp *= min(1.0, max(0.0, f.goal[1] - f.fy) / 20)
                    y += amp * math.sin(now * 6 + (lead or f).beat * 1.7)
                key = (f.kind, f.dir == 4,
                       (int(now * C.FLIGHT_BEAT_FPS) + f.beat) % 4)
                sp = self.bank.flyer(*key)
                pos = (round(x - sp.get_width() / 2),
                       round(y - sp.get_height() + FLYER_PAD))
                keys.append((key, pos))
                blits.append((sp, pos))
        if keys == self.flight_key:
            return False
        self.flight_key, self.flight_blits = keys, blits
        return True

    def _build_blits(self):
        """Sprites at screen pixels (the world is drawn 2x)."""
        col, bank = self.colony, self.bank
        out = []
        self.blits_season = self.season
        winter, surf = self.season == "winter", self.world.surface
        coming = {(a.x, a.y) for a in col.workers if a.emerge > 0 and a.role != "test"}
        for it in col.items:
            if (coming and it["kind"] == "case" and it["t"] < C.EMERGE_S
                    and (it["x"], it["y"]) in coming):
                continue            # the emerging callow draws its own case
            if winter and it["y"] < surf[it["x"]]:
                continue            # it lies under the snow
            s = bank.wings_item if it["kind"] == "wings" else bank.refuse_sprite(it, self.light)
            out.append((s, place_fine(s.get_width(), s.get_height(), it["x"], it["y"], (0, -1))))
        # Food only in the view plus FOOD_MARGIN; draw rebuilds when the view leaves it.
        if self.cur_view is not None:
            vx, vw = self.cur_view[0], self.cur_view[2]
            lo, hi = vx - FOOD_MARGIN, vx + vw + FOOD_MARGIN
        else:
            lo, hi = -10 ** 9, 10 ** 9
        self.food_span = (lo, hi)
        for h in self.world.hollows:       # what lies in the old hollows, sealed or open
            finds = [("seed", c) for c in h["seeds"]]
            if h["husk"] is not None:
                finds.append(("husk", h["husk"]))
            for kind, (x, y) in finds:
                if not lo <= 2 * x < hi:
                    continue
                if kind == "seed":
                    s = bank.food_sprite({"kind": "seed"}, self.light)
                else:
                    s = bank.refuse_sprite({"kind": "husk"}, self.light)
                out.append((s, place_fine(s.get_width(), s.get_height(), x, y, (0, -1))))
        for it in col.foods:
            if not lo <= 2 * it["x"] < hi:
                continue
            if it["kind"] in C.BIG_PREY:
                left = it["left"] / C.BIG_PREY[it["kind"]][0]
                out.extend(self._prey_blits(it["kind"], it["x"], it["dir"],
                                            BPL.parts(it["kind"], 0.0, "dead", left), True))
                continue
            s = bank.food_sprite(it, self.light)
            left, top = place_fine(s.get_width(), s.get_height(), it["x"], it["y"], (0, -1))
            if winter and it["y"] < surf[it["x"]]:
                top -= self.snow[it["x"]]        # food stays in view, on top of the snow
            out.append((s, (left, top)))
        view = ST.drawn(col) if col.nest is not None else None
        if self.store_key is None or view is not self.store_key[0] or self.light != self.store_key[1]:
            self.store_key = (view, self.light)
            self.store_blits = []
            if view is not None:
                drop = bank.honey_drop(self.light)
                heaps = [[(drop, at) for at in view[1]]] + [
                    [(bank.piece(p, self.light), (left, top)) for p, left, top in layout]
                    for layout in view[0]]
                self.store_blits = [_one_picture(h) for h in heaps if h]
        out.extend(self.store_blits)
        key = (col.brood_rev, len(col.brood), self.light)
        if key != self.pile_key:
            self.pile_key = key
            if col.brood:
                BR.dress(col.brood, col.look_rng)
            pos = pile_layout(col.brood, col.nest) if col.brood and col.nest is not None else []
            old = {id(b): (left, top) for b, left, top in self.pile_pos}
            new = {id(b) for b, _, _ in pos}
            self.anim.setdefault("gone", []).extend(v for k, v in old.items() if k not in new)
            self.pile_pos = pos
            self.pile_idx = {id(b): j for j, (b, _, _) in enumerate(pos)}
            self.pile_blits = [(bank.brood_sprite(b, self.light), (left, top))
                               for b, left, top in pos]
        base = len(out)
        out.extend(self.pile_blits)
        act = self.anim.get("act")
        if act:
            now = self.mono()
            for k, e in act.items():
                j = self.pile_idx.get(k)
                if j is not None and BR.anim_on(e, now):
                    b, left, top = self.pile_pos[j]
                    out[base + j] = (bank.brood_sprite(b, self.light, up=b["stage"] == "larva"),
                                     (left, top - 1))
        if self.clusters:
            self._aphid_blits(out, lo, hi, col)
        pot_parts, hanging = [], set()
        for a in col.pots:          # hung honeypots: after the piles, under the other ants
            if HP.hung(a):
                s, mid = bank.honeypot(HP.radius(a.pot), self.light)
                if a is self.follow:
                    pot_parts = [(s, (a.target[0] - mid, a.target[1]))]
                out.append((s, (a.target[0] - mid, a.target[1])))
                hanging.add(a)
        # a copy: the list order steers the sim
        ants = sorted([*col.workers, *col.winged], key=draw_rank)
        if col.flyers:              # the others are drawn by _flight_step
            ants.extend(f for f in col.flyers if f.state in ("out", "go", "climb", "shed"))
            ants.sort(key=draw_rank)
        ants.extend(col.extra_queens)
        if col.queen.phase != "dead":
            ants.append(col.queen)
        pose_act = self.poses.get("act") or {}
        pose_now = self.mono() if pose_act else 0.0
        sf = self.world.surface
        mark = None                  # [start, end] of the followed ant's blits
        for a in ants:
            if a in hanging:
                continue
            if mark is not None and mark[1] is None:
                mark[1] = len(out)
            if a is self.follow:
                mark = [len(out), None]
            if a.climb > 0 and 0 <= a.perch < len(self.stems) and a.kind != "queen":
                st = self.stems[a.perch]
                if AP.shown(self.world, st):
                    px, py = AP.point(st, a.climb)
                    fx = 2 * st["x"] + st["bx"] + px + self._stem_x(st, py)
                    fy = 2 * int(sf[st["x"]]) + 1 + py
                    s = bank.climb_sprite(a, a.climb_to > 0 or a.task == "milk")
                    left, top = round(fx) - 1 - s.get_width(), round(fy) - s.get_height() // 2
                    out.append((s, (left, top)))
                    if a.task == "milk" or a.sip > 0:
                        drops = bank.water_drop if a.sip > 0 else bank.share_drop
                        out.append((drops[max(0, min(C.LIGHT_LEVELS,
                                                     round(self.light * C.LIGHT_LEVELS)))],
                                    (left + s.get_width() // 2 - 1, top - 3)))
                    continue
            if a.emerge > 0 and a.kind == "worker" and a.role != "test" and a.normal != (0, 0):
                self._emerge_blits(out, a)
                continue
            e = pose_act.get(id(a)) if pose_act else None
            if e is not None:
                s = bank.sprite_for(a, poses.frame(e, pose_now), e[poses.FACE])
            elif a is col.queen and self.queen_pose_f is not None:
                s = bank.sprite_for(a, self.queen_pose_f)
            elif a.kind == "queen" and a is not col.queen \
                    and self.extra_pose_f.get(getattr(a, "room", None)) is not None:
                s = bank.sprite_for(a, self.extra_pose_f[a.room])
            else:
                s = bank.sprite_for(a)
            normal = (0, -1) if a.kind == "queen" and a.winged else a.normal
            pos = place_fine(s.get_width(), s.get_height(), a.x, a.y, normal)
            out.append((s, pos))
            dr = bank.drop(a, self.light) if a.kind != "queen" else None
            if dr is not None:
                out.append((dr, drop_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                         bank.facing(a))))
            b = None
            if a.carrying in ("pupa", "brood"):
                b = bank.carried_pupa(a, self.light)
            elif a.carrying is not None:
                b = bank.carried_body(a)
            if b is not None:
                out.append((b, carry_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                         b.get_width(), b.get_height(), bank.facing(a))))
                continue
            p = bank.carried(a, self.light) if a.carrying is not None else None
            if p is not None:
                out.append((p, piece_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                         bank.facing(a), *p.get_size())))
        self.follow_parts = pot_parts if mark is None else \
            out[mark[0]:len(out) if mark[1] is None else mark[1]]
        cr = col.creature
        if cr is not None and cr.state != "gone":
            self._creature_blit(out, cr)
        self.blit_list = out
        self.blits_light = self.light
