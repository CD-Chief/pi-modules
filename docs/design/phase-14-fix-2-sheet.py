"""Phase 14 fix 2 demo: entrance mouths in the real renderer, three entrances per option.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-14-fix-2-sheet.py
Writes docs/design/phase-14-fix-2.png. A: today's clean slot. B: crumbled mouth (chosen).
C: wide crater. The climbs and the spoil are put down by hand here; in the build the ants dig them.
`mouth` and `LOOKS` are the prototype of `mouths.mouth_cells` and its constants.
"""
import gzip
import os
import random
import shutil
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import pygame  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.nest import diggable  # noqa: E402

# depth: rows of funnel under the ground; steep, shallow: chance of a sideways cell per row on
# each side (above 1: one sure cell and the rest by chance); high, low: rows of the two lips;
# loose: single pellets lying further out
LOOKS = {"A: today, clean slot, even lips": None,
         "B: crumbled mouth, 6 to 12 wide (chosen)":
         {"depth": (3, 4), "steep": 0.35, "shallow": (0.6, 1.5), "high": (2, 3), "low": (1, 1), "loose": (3, 6), "max": 12},
         "C: wide crater, 15 to 20 wide":
         {"depth": (5, 6), "steep": 0.7, "shallow": (1.3, 1.9), "high": (3, 3), "low": (1, 2), "loose": (5, 9), "max": 20}}


def climb(world, x, rng, rows=26):
    """A wobbly TUNNEL_W wide climb that comes out near column x, bottom row first."""
    y = world.surface[x] + rows
    out = []
    x -= 3
    while y >= min(world.surface[x:x + C.TUNNEL_W]):
        out += [(x + i, y) for i in range(C.TUNNEL_W) if y >= world.surface[x + i]]
        x += rng.choice((0, 0, 1, 1, -1))
        y -= 1
    return out


def mouth(world, ground, cells, rng, look):
    """(extra cells, (left lip, right lip)): the funnel cut wider row by row above the throat."""
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    top = min(rows)
    xs = rows[top + 2]
    yt = max(ground[x] for x in range(min(xs) - 2, max(xs) + 3)) + rng.randint(*look["depth"])
    flat = rng.choice((-1, 1))          # the shallow side
    p = {flat: rng.uniform(*look["shallow"]), -flat: look["steep"]}
    lo, hi = min(rows[yt]), max(rows[yt])
    have, extra = set(cells), []
    for y in range(yt - 1, min(ground[lo - 12:hi + 13]) - 1, -1):
        a = int(p[-1]) + (rng.random() < p[-1] % 1)
        b = int(p[1]) + (rng.random() < p[1] % 1)
        if hi - lo + 1 + a + b <= look["max"]:
            lo, hi = lo - a, hi + b
        if y in rows:
            lo, hi = min(lo, min(rows[y])), max(hi, max(rows[y]))
        for x in range(lo, hi + 1):
            if (x, y) not in have and y >= ground[x] and diggable(world, x, y):
                extra.append((x, y))
    lips = {flat: rng.randint(*look["low"]), -flat: rng.randint(*look["high"])}
    return extra, (lips[-1], lips[1])


def spoil(world, x, rows, rng):
    """rows of spoil on column x."""
    for _ in range(rows):
        y = world.surface[x] - 1
        world.set_cell(x, y, W.SPOIL, rng.choice((0, 0, 1)))
        world.surface[x] = y


def entrance(world, ground, x, seed, look):
    rng = random.Random(seed)
    cells = climb(world, x, rng)
    lips, loose = (C.EXIT_MOUND_H, C.EXIT_MOUND_H), (0, 0)
    if look:
        extra, lips = mouth(world, ground, cells, rng, look)
        cells = cells + extra
        loose = look["loose"]
    for c in cells:
        world.dig(*c)
    tops = [cx for cx, cy in cells if cy <= ground[cx] + 1]
    k0, k1 = min(tops) - C.EXIT_KEEP, max(tops) + C.EXIT_KEEP
    for s, edge, h in ((-1, k0, lips[0]), (1, k1, lips[1])):
        for d in range(1, 4 + 2 * h):        # rises to the lip, then falls outward
            spoil(world, edge + s * d, min(d, h, (3 + 2 * h - d + 1) // 2), rng)
    for _ in range(rng.randint(*loose)):
        s = rng.choice((-1, 1))
        spoil(world, (k0 if s < 0 else k1) + s * rng.randint(7, 15), 1, rng)
    return (k0 + k1) // 2, k1 - k0 + 1 - 2 * C.EXIT_KEEP


def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    C.SEASONS_ON = False
    font = pygame.font.Font(None, 32)
    cw, ch = 540, 330
    out = pygame.Surface((3 * (cw + 12) + 12, 3 * (ch + 48) + 12))
    out.fill((32, 34, 40))
    tmp = os.path.join(tempfile.mkdtemp(prefix="sheet-"), "save.json")
    for row, (label, look) in enumerate(LOOKS.items()):
        with gzip.open(os.path.join(HERE, "../../tests/data/save-400x240.json.gz")) as a, open(tmp, "wb") as b:
            shutil.copyfileobj(a, b)
        m = load_module("antfarm", {"seed": 42, "save_path": tmp, "new_world": False, "data_dir": "data",
                                    "sky_at": "2026-06-21T12:00:00+00:00", "sky_speed": 1.0,
                                    "weather_fixed": "clear", "weather_live": False,
                                    "touch": {"gestures": "fallback"},
                                    "location": {"lat": 51.5, "lon": 0.0}})
        m.start()
        r, col = m.renderer, m.colony
        w, nest = m.colony.world, col.nest
        ground = list(w.surface)
        mids = [entrance(w, ground, nest.x0 + dx, 11 + i, look) for i, dx in enumerate((-190, 120, 200))]
        w.surface_rev += 1
        out.blit(font.render(label, True, (235, 235, 235)), (12, 12 + row * (ch + 48)))
        for i, (x, wide) in enumerate(mids):
            view = (2 * x - 68, 2 * ground[x] - 44, 134, 80, 6)
            r.cur_view = view[:4]
            r._paint_flora()
            r.drawn_view = None
            r.draw(screen, view)
            out.blit(screen, (12 + i * (cw + 12), 44 + row * (ch + 48)), (132, 70, cw, ch))
            print(label[0], i, "mouth width", wide)
    pygame.image.save(out, os.path.join(HERE, "phase-14-fix-2.png"))


if __name__ == "__main__":
    main()
