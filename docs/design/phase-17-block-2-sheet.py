"""Look sheet for phase 17 block 2 (controlled flooding): water in the lowest room in the real renderer.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-17-block-2-sheet.py
Writes docs/design/phase-17-block-2.png: three looks (rows), the water coming in, at its height
and soaking away (columns). `basin` and `levels` are the prototype of modules/antfarm/flood.py.
"""
import gzip
import os
import shutil
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import pygame  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import intruder as IN  # noqa: E402
from modules.antfarm import workers as WK  # noqa: E402

LOOKS = {"A: clear, see-through": {"body": "#6aa3cf", "top": "#d4ebf8", "alpha": 150},
         "B (chosen): clear, solid, as the puddles": {"body": "#6aa3cf", "top": "#d4ebf8", "alpha": 255},
         "C: muddy, see-through": {"body": "#8a7a5c", "top": "#c9bd9e", "alpha": 170}}
SHARE = 0.30          # the real share is 0.10; the test nest is too small to show it


def basin(world, src, row):
    """Open cells joined to src at or below `row` (sides and up and down, not corners)."""
    seen, todo = {src}, [src]
    while todo:
        x, y = todo.pop()
        for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if c not in seen and c[1] >= row and world.is_open(*c):
                seen.add(c)
                todo.append(c)
    return seen


def levels(col, room):
    """The wet cells per level, lowest first, while they stay under SHARE of the rooms' cells and
    reach no other room."""
    w = col.world
    rooms = {i: set(WK.rest_cells(col, i)) for i in [0] + col.finished()}
    most = SHARE * sum(map(len, rooms.values()))
    src = max(rooms[room], key=lambda c: c[1])
    out = []
    for row in range(src[1], 0, -1):
        wet = basin(w, src, row)
        if len(wet) > most or any(wet & c for i, c in rooms.items() if i != room):
            break
        out.append(wet)
    return out


def paint(screen, view, wet, look):
    vx, vy, _, _, z = view
    s = 2 * z
    body = pygame.Surface((s, s))
    body.fill(pygame.Color(look["body"]))
    body.set_alpha(look["alpha"])
    for x, y in wet:
        px, py = (2 * x - vx) * z, (2 * y - vy) * z
        screen.blit(body, (px, py))
        if (x, y - 1) not in wet:
            screen.fill(pygame.Color(look["top"]), (px, py, s, z))


def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    C.SEASONS_ON = False
    font = pygame.font.Font(None, 30)
    cw, ch, z = 560, 300, 4
    out = pygame.Surface((3 * (cw + 12) + 12, 3 * (ch + 44) + 8))
    out.fill((32, 34, 40))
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
    room = max(col.finished(), key=lambda i: IN._depth(col, i))
    wets = levels(col, room)
    cells = WK.rest_cells(col, room)
    print("room", room, "cells", len(cells), "levels", [len(w) for w in wets])
    cx = (min(x for x, _ in cells) + max(x for x, _ in cells)) // 2
    cy = (min(y for _, y in cells) + max(y for _, y in cells)) // 2
    view = (2 * cx - 100, 2 * cy - 60, 200, 120, z)
    full = len(wets)
    r.draw(screen, view)
    # the ants go over the water, so take them out of the picture first and put them back after
    blits = r.blit_list
    r.blit_list = []
    empty = pygame.Surface((800, 480))
    pygame.transform.scale(r.big, (800, 480), empty)
    inside = set(cells)
    ants = [(sp, ((x - view[0]) * z, (y - view[1]) * z), ((x + sp.get_width() // 2) // 2, (y + sp.get_height() // 2) // 2)
             in inside) for sp, (x, y) in blits]
    for col_i, (n, what) in enumerate(((1, "coming in"), (full, "at its height"),
                                       (max(1, full // 2), "soaking away"))):
        for row, (label, look) in enumerate(LOOKS.items()):
            screen.blit(empty, (0, 0))
            paint(screen, view, wets[n - 1], look)
            for sp, (x, y), here in ants:
                if here and col_i:      # by then the room has been left
                    continue
                screen.blit(pygame.transform.scale(sp, (sp.get_width() * z, sp.get_height() * z)), (x, y))
            ox, oy = 12 + col_i * (cw + 12), 8 + row * (ch + 44)
            out.blit(font.render(f"{label}: {what}" if col_i == 0 else what, True, (235, 235, 235)), (ox, oy + 8))
            out.blit(screen, (ox, oy + 36), (120, 90, cw, ch))
    pygame.image.save(out, os.path.join(HERE, "phase-17-block-2.png"))


if __name__ == "__main__":
    main()
