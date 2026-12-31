"""Phase 14 block 3 demo: snow, frost, flakes and autumn leaves in the real renderer.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-14-block-3-sheet.py
Writes docs/design/phase-14-block-3-winter.png (snow depth options A and B at zoom 1 and 3) and
docs/design/phase-14-block-3-autumn.png (fallen leaves, options A and B at zoom 1 and 3).
A prototype: it draws over the renderer from outside; the plan builds it in properly.
"""
import gzip
import os
import random
import shutil
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import pygame  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm.palette import WIND  # noqa: E402

SNOW, SHADE, TOP, FROST = P._rgbs("#f4f8fa", "#d6e0ea", "#ffffff", "#e6eef4")
LEAF = P._rgbs("#c8642a", "#d88e2e", "#a8442a", "#e0b040")
LEAVES_PER_400 = 30


def snow(seed, lo=3, hi=7):
    """Depth per column, a slow random walk."""
    rng = random.Random(seed ^ 0x5709)
    d, out = (lo + hi) // 2, []
    for _ in range(C.GRID_W):
        if rng.random() < 0.35:
            d = max(lo, min(hi, d + rng.choice((-1, 1))))
        out.append(d)
    return out


def frost(r, span):
    """The top pixel of every plant edge with nothing above it."""
    fl = r.flora
    px = pygame.surfarray.pixels2d(fl)
    a = px[span[0]:span[1]]
    m = a != fl.map_rgb(C.COLORKEY)
    m[:, 1:] &= ~m[:, :-1]
    a[m] = fl.map_rgb(r._tone(FROST))
    del a, px


def paint_snow(r, span, k):
    """k frame px per depth step: 1 as on the approved picture, 2 for whole cells."""
    fl, sf = r.flora, r.world.surface
    body, shade, top = r._tone(SNOW), r._tone(SHADE), r._tone(TOP)
    for x in range(span[0] // 2, span[1] // 2):
        d = r.demo_snow[x] * k
        y = 2 * int(sf[x]) - r.flora_y0
        fl.fill(body, (2 * x, y - d, 2, d + 3))
        fl.fill(shade, (2 * x, y - k, 2, k + 3))
        fl.fill(top, (2 * x, y - d, 2, 1))


def paint_leaves(r, span, size):
    rng = random.Random(r.world.seed ^ 0x1EAF)
    n = round(C.GRID_W * LEAVES_PER_400 / 400)
    w = C.GRID_W / n
    for i in range(n):
        x, c = int((i + rng.random()) * w), LEAF[rng.randrange(4)]
        bx, y = 2 * x, 2 * int(r.world.surface[x]) - r.flora_y0
        if not span[0] <= bx < span[1] - 8 or not all(
                r.world.is_solid(x + d, int(r.world.surface[x + d])) for d in range(3)):
            continue                 # no leaf hangs over an entrance
        lw, lh = size
        r.flora.fill(r._tone(c), (bx, y - lh, lw // 2, lh + 1))
        r.flora.fill(r._tone(tuple(int(v * 0.85) for v in c)), (bx + lw // 2, y - lh, lw - lw // 2, lh + 1))


def shot(m, screen, season, view, **o):
    r = m.renderer
    WIND["leaf"] = LEAF[:3]          # the air leaves in autumn colours
    r.fixed_season = season
    r.set_tone(r.light, r.wet, season)
    r.cur_view = view[:4]
    r._paint_flora()
    t0 = time.perf_counter()
    if season == "winter":
        frost(r, r.flora_span)
        t1 = time.perf_counter()
        paint_snow(r, r.flora_span, o["k"])
        print("frost %.1f ms, snow %.1f ms" % ((t1 - t0) * 1e3, (time.perf_counter() - t1) * 1e3))
    else:
        paint_leaves(r, r.flora_span, o["size"])
    r.drift.items = []
    if season == "autumn":           # a few in the air, off the shrubs in view
        rng = random.Random(5)
        pts = [(2 * sh["x"] + 1 + dx, 2 * int(r.world.surface[sh["x"]]) + dy + 30)
               for sh in r.shrubs for dx, dy, _, _ in sh["leaves"]]
        pts = [p for p in pts if view[0] < p[0] < view[0] + view[2] and view[1] < p[1]]
        r.drift.items = [[x, y, "leaf", rng.randrange(3), 0.0, 0.0]
                         for x, y in rng.sample(pts, min(4, len(pts)))]
    r.drawn_view = None
    r.draw(screen, view)
    if season == "winter":
        z = view[4]
        rng = random.Random(3)
        for _ in range(60 // z):
            x, y = rng.randrange(view[2]), rng.randrange(view[3])
            if y + view[1] < 2 * int(r.world.surface[(view[0] + x) // 2]) - 8:
                screen.fill(SNOW, (x * z, y * z, 2 * z, 2 * z))
    return screen.copy()


def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    C.SEASONS_ON = False
    tmp = os.path.join(tempfile.mkdtemp(prefix="sheet-"), "save.json")
    with gzip.open(os.path.join(HERE, "../../tests/data/save-400x240.json.gz")) as a, open(tmp, "wb") as b:
        shutil.copyfileobj(a, b)
    m = load_module("antfarm", {"seed": 42, "save_path": tmp, "new_world": False, "data_dir": "data",
                                "sky_at": "2026-06-21T12:00:00+00:00", "sky_speed": 1.0,
                                "weather_fixed": "clear", "weather_live": False,
                                "touch": {"gestures": "fallback"},
                                "location": {"lat": 51.5, "lon": 0.0}})
    m.start()
    r, col = m.renderer, m.colony
    r.demo_snow = snow(r.world.seed)
    nest = col.nest
    mid = nest.x0 + nest.x1
    print("entrance", nest.x0, nest.x1, [int(v) for v in r.world.surface[nest.x0 - 4:nest.x1 + 5]])
    vx = max(0, min(C.GRID_W * 2 - 800, (int(sys.argv[1]) if len(sys.argv) > 1 else mid) - 400))
    vy = 2 * int(r.world.surface[(vx + 400) // 2]) - 330
    wide, close = (vx, vy, 800, 480, 1), (vx + 266, vy + 230, 267, 160, 3)
    font = pygame.font.Font(None, 32)

    def sheet(cells, path):
        out = pygame.Surface((2 * 812 + 12, len(cells) // 2 * 528 + 12))
        out.fill((32, 34, 40))
        for i, (label, img) in enumerate(cells):
            x, y = 12 + i % 2 * 812, 12 + i // 2 * 528
            out.blit(font.render(label, True, (235, 235, 235)), (x, y + 6))
            out.blit(img, (x, y + 36))
        pygame.image.save(out, os.path.join(HERE, path))

    sheet([("%s, zoom %d" % (n, v[4]), shot(m, screen, "autumn", v, size=s))
           for n, s in (("A: leaves 4 x 2 px", (4, 2)), ("B: leaves 6 x 3 px (chosen)", (6, 3)))
           for v in (wide, close)], "phase-14-block-3-autumn.png")
    # Winter: nobody outside, no aphids, no food on top of the snow.
    sf = r.world.surface
    col.workers = [a for a in col.workers if a.y > sf[int(a.x)] + 2]
    col.items = [i for i in col.items if i["y"] > sf[i["x"]] + 2]
    col.foods, col.creature, r.cl_pos = [], None, []
    r.blits_light = None
    sheet([("%s, zoom %d" % (n, v[4]), shot(m, screen, "winter", v, k=k))
           for n, k in (("A: 3 to 7 px, as the approved picture (chosen)", 1),
                        ("B: 3 to 7 cells, twice as deep", 2))
           for v in (wide, close)], "phase-14-block-3-winter.png")


if __name__ == "__main__":
    main()
