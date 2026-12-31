"""Phase 14 block 2 demo: the season palettes in the real renderer, and three flower sizes.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-14-block-2-sheet.py
Writes docs/design/phase-14-block-2-seasons.png (the four seasons at zoom 1) and
docs/design/phase-14-block-2-flowers.png (flower options A, B, C at zoom 1 and 3).
A prototype: it patches the renderer from outside; the plan builds it in properly.
"""
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import pygame  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm import render as R  # noqa: E402
from modules.antfarm import world as W  # noqa: E402

hx, hxs = P._rgb, P._rgbs
SEASON = {
    "spring": {
        "grass": hxs("#69a83a", "#86c24a"), "blade": hxs("#4f8a2c", "#69a83a", "#86c24a", "#a6d862"),
        "clover": hx("#69a83a"), "clover_hi": hx("#9ccf56"), "stalk": hx("#69a83a"),
        "shrub_stem": hx("#5f8a34"), "shrub_leaf": hxs("#4f8a2c", "#78b542", "#a6d862")},
    "autumn": {
        "grass": hxs("#9a7a2e", "#c09a3c"), "blade": hxs("#6e5a24", "#9a7a2e", "#c09a3c", "#d8b85a"),
        "clover": hx("#b4552a"), "clover_hi": hx("#dc9234"), "stalk": hx("#9a7a2e"),
        "shrub_stem": hx("#7a4a28"), "shrub_leaf": hxs("#8a3a1e", "#c2672b", "#e4a83a")},
    "winter": {
        "grass": hxs("#787e6c", "#959a88"), "blade": hxs("#5f6656", "#787e6c", "#959a88", "#b2b5a6"),
        "clover": hx("#787e6c"), "clover_hi": hx("#a2a693"), "stalk": hx("#787e6c"),
        "shrub_stem": hx("#5f6656"), "shrub_leaf": hxs("#5f6656", "#878c7a", "#b2b5a6")},
}
SKY_DAY = {"spring": hxs("#78aedf", "#9bc6eb"), "summer": P.SKY["day"], "autumn": P.SKY["day"],
           "winter": hxs("#9fbbd3", "#b1c7d9")}
PETAL = hxs("#f4f0e0", "#f2d04a")       # white, yellow
HEART = hxs("#f2d04a", "#c8902a")       # its middle (option C)
PER_400 = 30


def flowers(seed):
    rng = random.Random(seed ^ 0x3F10)
    lo, hi = C.PLANT_EDGE + 4, C.GRID_W - C.PLANT_EDGE - 4
    n = round(C.GRID_W * PER_400 / 400)
    w = (hi - lo) / n
    return [(int(lo + (i + rng.random()) * w), rng.randint(6, 26), 0 if rng.random() < 0.6 else 1)
            for i in range(n)]


def draw_flowers(r, style):
    w, fl = r.world, r.flora
    stalk = r._tone(r.palette["stalk"])
    for x, h, c in flowers(w.seed):
        sy = int(w.surface[x])
        if int(w.cells[sy, x]) != W.GRASS:
            continue
        bx, by = 2 * x, 2 * sy + 1 - r.flora_y0
        petal, heart = r._tone(PETAL[c]), r._tone(HEART[c])
        pygame.draw.line(fl, stalk, (bx, by), (bx, by - h), 1)
        ty = by - h
        if style == "A":
            fl.set_at((bx, ty), petal)
        elif style == "B":
            fl.fill(petal, (bx, ty - 1, 2, 2))
        else:
            fl.fill(petal, (bx - 1, ty - 1, 3, 1))
            fl.fill(petal, (bx, ty - 2, 1, 3))
            fl.set_at((bx, ty - 1), heart)


def shot(m, screen, season, style, view):
    r = m.renderer
    r.palette = {**P.WORLD, **SEASON.get(season, {})}
    P.SKY["day"] = SKY_DAY[season]
    m.sky._key = m.sky._next = None
    r.lut = R.build_lut(r.palette, r.light, r.wet)
    r.cur_view = view[:4]
    r.recolour()
    r._paint_flora()
    if season == "spring":
        draw_flowers(r, style)
    r.drawn_view = None
    r.draw(screen, view)
    return screen.copy()


def main():
    import gzip
    import shutil
    import tempfile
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
    r = m.renderer
    sh = next(s for s in r.shrubs if s["form"] == "bush")
    cx = int(sys.argv[1]) if len(sys.argv) > 1 else 2 * sh["x"]
    vx = max(0, min(C.GRID_W * 2 - 800, cx - 400))
    vy = 2 * int(r.world.surface[(vx + 400) // 2]) - 330
    font = pygame.font.Font(None, 32)

    def sheet(cells, cols, path):
        rows = -(-len(cells) // cols)
        out = pygame.Surface((cols * 812 + 12, rows * 528 + 12))
        out.fill((32, 34, 40))
        for i, (label, img) in enumerate(cells):
            x, y = 12 + i % cols * 812, 12 + i // cols * 528
            out.blit(font.render(label, True, (235, 235, 235)), (x, y + 6))
            out.blit(img, (x, y + 36))
        pygame.image.save(out, os.path.join(HERE, path))

    wide = (vx, vy, 800, 480, 1)
    sheet([(s.capitalize(), shot(m, screen, s, "C", wide))
           for s in ("spring", "summer", "autumn", "winter")], 2, "phase-14-block-2-seasons.png")
    close = (vx + 266, vy + 210, 267, 160, 3)
    names = {"A": "A: one pixel, as on the approved sheet", "B": "B: a 2 px square",
             "C": "C: four petals and a heart (chosen)"}
    sheet([(n + ", zoom %d" % v[4], shot(m, screen, "spring", k, v))
           for k, n in names.items() for v in (wide, close)], 2, "phase-14-block-2-flowers.png")


if __name__ == "__main__":
    main()
