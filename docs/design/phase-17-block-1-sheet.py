"""Look sheet for phase 17 block 1 (drinking): puddles after rain and morning dew in the real renderer.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-17-block-1-sheet.py
Writes docs/design/phase-17-block-1.png: three looks (rows), a full puddle, a drying puddle and
dew at dawn (columns). `pools` and `dew` are the prototype of modules/antfarm/water.py.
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
from modules.antfarm import plants as PL  # noqa: E402
from modules.antfarm.sprites import drop_pos  # noqa: E402

# deep: px painted into the ground under the water; bead: size of a dew drop in px
LOOKS = {"A (chosen): clear, deep":
         {"body": "#6aa3cf", "top": "#d4ebf8", "deep": 3, "dew": "#a9d3ee", "hi": "#ffffff", "bead": 2},
         "B: dark, deep":
         {"body": "#3c5a70", "top": "#8fb8d4", "deep": 3, "dew": "#8fb8d4", "hi": "#e8f4fb", "bead": 2},
         "C: clear, a thin film, big dew":
         {"body": "#6aa3cf", "top": "#d4ebf8", "deep": 1, "dew": "#a9d3ee", "hi": "#ffffff", "bead": 3}}
MIX = 0xD0E5


def pools(surface, lo=4, hi=24):
    """Flat runs of lo to hi columns with higher ground on both sides: (first, last)."""
    out, x, n = [], 1, len(surface)
    while x < n:
        a = x
        while x + 1 < n and surface[x + 1] == surface[a]:
            x += 1
        if x < n - 1 and surface[a - 1] < surface[a] and surface[x + 1] < surface[a] \
                and lo <= x - a + 1 <= hi:
            out.append((a, x))
        x += 1
    return out


def dew(seed):
    """(plant index, blade index, share of the blade's height) of each drop."""
    rng = random.Random(seed ^ MIX)
    out = []
    for i, p in enumerate(PL.make(seed)):
        for j, b in enumerate(p.get("blades", ())):
            if rng.random() < (0.5 if p["kind"] == "tuft" else 0.8):
                n = 1 if p["kind"] == "tuft" else 3
                out += [(i, j, rng.uniform(0.3, 0.95) if n == 1 else rng.uniform(0.05, 0.9)) for _ in range(n)]
    return out


def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    C.SEASONS_ON = False
    font = pygame.font.Font(None, 30)
    cw, ch, z = 560, 300, 4
    out = pygame.Surface((3 * (cw + 12) + 12, 3 * (ch + 44) + 8))
    out.fill((32, 34, 40))
    tmp = os.path.join(tempfile.mkdtemp(prefix="sheet-"), "save.json")
    for col_i, (at, what) in enumerate((("12:00", "full puddle"), ("15:00", "drying puddle"), ("05:00", "dew at dawn"))):
        with gzip.open(os.path.join(HERE, "../../tests/data/save-400x240.json.gz")) as a, open(tmp, "wb") as b:
            shutil.copyfileobj(a, b)
        m = load_module("antfarm", {"seed": 42, "save_path": tmp, "new_world": False, "data_dir": "data",
                                    "sky_at": f"2026-06-21T{at}:00+00:00", "sky_speed": 1.0,
                                    "weather_fixed": "clear", "weather_live": False,
                                    "touch": {"gestures": "fallback"},
                                    "location": {"lat": 51.5, "lon": 0.0}})
        m.start()
        r, col, w = m.renderer, m.colony, m.world
        sf = w.surface
        a, b = pools(sf)[7]
        cx = (a + b) // 2
        if col_i == 2:
            cx = next(p["x"] for p in PL.make(w.seed) if p["kind"] == "tuft" and PL.shown(w, p)
                      and 760 < p["x"])
        ants = [k for k in col.workers if not k.small][:4]
        spots = [(a, 0), (a + 7, 0), (b, 4)] if col_i == 0 else [(a + 3, 0), (b - 2, 4)] if col_i == 1 \
            else [(cx - 3, 0)]
        for k, (x, d) in zip(ants, spots):
            k.x, k.y, k.dir, k.heading, k.frame, k.normal = x, sf[x] - 1, d, d, 0, (0, -1)
            k.hface = 1 if d == 0 else -1
            k.carrying, k.climb, k.share_t, k.task, k.emerge = None, 0.0, 0.0, "search", 0.0
        view = (2 * cx - 100, 2 * int(sf[cx]) - 64, 200, 120, z)
        r.draw(screen, view)
        for row, (label, look) in enumerate(LOOKS.items()):
            r._paint_flora()
            tone = {k: r._tone(pygame.Color(v)[:3]) for k, v in look.items() if isinstance(v, str)}
            base = r.base.copy()
            if col_i < 2:
                f = 1.0 if col_i == 0 else 0.55
                half = (b - a + 1) * f / 2
                x0, x1 = round(cx + 0.5 - half), round(cx + 0.5 + half)
                h = 2 if col_i == 0 else 1
                y = 2 * int(sf[a])
                box = (2 * x0, y - h, 2 * (x1 - x0))
                r.flora.fill(tone["body"], (box[0], box[1] - r.flora_y0, box[2], h))
                r.flora.fill(tone["top"], (box[0] + 1, box[1] - r.flora_y0, box[2] - 2, 1))
                for d in range(look["deep"] if col_i == 0 else (look["deep"] + 1) // 2):
                    r.base.fill(tone["body"], (box[0] + 2 * d + 1, y + d, box[2] - 4 * d - 2, 1))
            else:
                plants = PL.make(w.seed)
                for i, j, t in dew(w.seed):
                    p = plants[i]
                    if not PL.shown(w, p):
                        continue
                    bl = p["blades"][j]
                    bx = 2 * p["x"] + bl["dx"]
                    _, mid = PL.blade_outline(bl, bx, 2 * int(sf[bx // 2]) + 1 - r.flora_y0)
                    px, py = mid[int(t * (len(mid) - 1))]
                    n = look["bead"]
                    r.flora.fill(tone["dew"], (round(px), round(py), n, n))
                    r.flora.set_at((round(px), round(py)), tone["hi"])
            r.drawn_view = None
            r.draw(screen, view)
            for k, (x, d) in zip(ants, spots):         # the drop at the mouth
                sp = r.bank.sprite_for(k)
                left, top = 2 * k.x + 1 - sp.get_width() // 2, 2 * k.y + 2 - sp.get_height()
                mx, my = drop_pos(sp.get_width(), sp.get_height(), left, top, d)
                pygame.draw.rect(screen, tone["top"], ((mx - view[0]) * z, (my - view[1]) * z, 2 * z, 2 * z))
            r.base.blit(base, (0, 0))
            r.base = base
            ox, oy = 12 + col_i * (cw + 12), 8 + row * (ch + 44)
            out.blit(font.render(f"{label if col_i == 0 else what}" + (f": {what}" if col_i == 0 else ""), True,
                                 (235, 235, 235)), (ox, oy + 8))
            out.blit(screen, (ox, oy + 36), (120, 110, cw, ch))
        r._paint_flora()
        print(what, "pool", a, b, "pools", len(pools(sf)), "dew drops", len(dew(w.seed)))
    pygame.image.save(out, os.path.join(HERE, "phase-17-block-1.png"))


if __name__ == "__main__":
    main()
