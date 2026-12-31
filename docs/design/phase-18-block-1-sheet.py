"""Look sheet for phase 18 block 1 (old hollows): sealed holes in the soil in the real renderer.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-18-block-1-sheet.py
Writes docs/design/phase-18-block-1.png: three looks (rows) of a sealed hollow, one kind per
column, and the same hollows once broken into. `shape`, `fits` and `place` are the prototype of
modules/antfarm/hollows.py.
"""
import math
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import pygame  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.rooms import clay_row  # noqa: E402

KINDS = ("root", "burrow", "cave")
TOP = 30            # rows under the surface, at least: below every founding nest
GAP = 12            # columns or rows between two hollows
COUNT = (0, 5)
TRIES = 40
NEAR = 120          # columns from the queen's landing place, at most
DEEP = 70           # rows under the surface where the top of a hollow lies, at most


def _disc(out, x, y, r):
    n = int(math.ceil(r))
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            if dx * dx + dy * dy <= r * r:
                out.add((int(round(x)) + dx, int(round(y)) + dy))


def _tube(out, rng, x, y, angle, length, r0, r1):
    """A winding tube down from (x, y); returns its points."""
    pts, bend = [], 0.0
    for k in range(length):
        bend = max(-0.5, min(0.5, bend + rng.uniform(-0.16, 0.16)))
        x += math.cos(angle + bend)
        y += math.sin(angle + bend)
        _disc(out, x, y, r0 + (r1 - r0) * k / max(1, length - 1))
        pts.append((x, y))
    return pts


def _chamber(out, rng, hw, up, down, wave):
    """A room round (0, 0): a wavy roof over a nearly flat floor."""
    p1, p2 = rng.uniform(0, 6), rng.uniform(0, 6)
    for x in range(-hw, hw + 1):
        t = math.sqrt(max(0.0, 1.0 - (x / (hw + 0.5)) ** 2))
        roof = up * t * (1.0 + wave * math.sin(x * 0.45 + p1))
        floor = down * min(1.0, 1.6 * t) + 0.6 * math.sin(x * 0.3 + p2)
        for y in range(-int(round(roof)), int(round(floor)) + 1):
            out.add((x, y))


def shape(kind, rng):
    """The cells of a hollow round (0, 0)."""
    out = set()
    if kind == "root":              # a rotted root: thin, steep, with one side root
        a = math.pi / 2 + rng.uniform(-0.5, 0.5)
        n = rng.randint(26, 40)
        pts = _tube(out, rng, 0.0, -n / 2.0, a, n, 1.9, 1.0)
        x, y = pts[rng.randint(n // 4, n // 2)]
        side = rng.choice((1, -1))
        _tube(out, rng, x, y, math.pi / 2 + side * rng.uniform(0.7, 1.0), rng.randint(10, 16), 1.3, 1.0)
    elif kind == "burrow":          # an old animal's room with the stump of its way in
        hw = rng.randint(11, 15)
        _chamber(out, rng, hw, rng.uniform(3.5, 4.5), 2.5, 0.05)
        side = rng.choice((1, -1))
        _tube(out, rng, side * (hw - 3), -2.0, -math.pi / 2 + side * rng.uniform(0.5, 0.9),
              rng.randint(9, 14), 2.0, 1.4)
    else:                           # a small cave: wider, higher, uneven
        _chamber(out, rng, rng.randint(14, 19), rng.uniform(6.0, 8.0), 3.5, 0.18)
    return out


def fits(world, cells, taken):
    low = clay_row()
    for x, y in cells:
        if not (C.ROOM_EDGE + 2 <= x < C.GRID_W - C.ROOM_EDGE - 2):
            return False
        if y < world.surface[x] + TOP or y >= low or world.material(x, y) == W.STONE:
            return False
    xs, ys = [x for x, _ in cells], [y for _, y in cells]
    box = (min(xs), min(ys), max(xs), max(ys))
    return all(box[0] - GAP > b[2] or b[0] - GAP > box[2]
               or box[1] - GAP > b[3] or b[1] - GAP > box[3] for b in taken) and box


def place(world, rng, x0, count=None):
    """[(kind, cells)] of a new world whose queen lands at column x0."""
    taken, out = [], []
    for _ in range(rng.randint(*COUNT) if count is None else count):
        kind = rng.choice(KINDS)
        for _ in range(TRIES):
            cells = shape(kind, rng)
            x = x0 + rng.randint(-NEAR, NEAR)
            if not 0 <= x < C.GRID_W:
                continue
            y = world.surface[x] + rng.randint(TOP, DEEP)
            cells = {(x + a, y + b) for a, b in cells}
            box = fits(world, cells, taken)
            if box:
                taken.append(box)
                out.append((kind, cells))
                break
    return out


LOOKS = (("A (chosen): dusty, darker than the nest", (0.80, 0.80, 0.84)),
         ("B: the same as the nest", (1.0, 1.0, 1.0)),
         ("C: hidden, a faint shadow in the soil", None))


def farm():
    m = load_module("antfarm", {"seed": 5, "save_path": None, "new_world": True, "data_dir": "data",
                                "sky_at": "2026-06-21T12:00:00+00:00", "sky_speed": 1.0,
                                "weather_fixed": "clear", "weather_live": False,
                                "touch": {"gestures": "fallback"},
                                "location": {"lat": 51.5, "lon": 0.0}})
    m.start()
    return m


def item(kind, cells, n):
    """A place on the floor of the hollow, n columns from its middle."""
    xs = sorted({x for x, _ in cells})
    x = xs[min(len(xs) - 1, max(0, len(xs) // 2 + n))]
    return x, max(y for a, y in cells if a == x)


def main():
    from modules.antfarm.ants import Ant, surface_normal
    from modules.antfarm import palette
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    C.SEASONS_ON = False
    font = pygame.font.Font(None, 30)
    m = farm()
    w, col, rng = m.world, m.colony, random.Random(11)
    x0 = col.queen.lx
    print("landing", x0)
    got = {}
    for s in range(400):
        for kind, cells in place(w, random.Random(s), x0):
            got.setdefault(kind, cells)
        if len(got) == 3:
            break
    cw, ch, z = 440, 330, 4
    out = pygame.Surface((3 * (cw + 12) + 12, 4 * (ch + 42) + 8))
    out.fill((32, 34, 40))

    def shot(cells):
        r = m.renderer
        cx = (min(x for x, _ in cells) + max(x for x, _ in cells)) // 2
        cy = (min(y for _, y in cells) + max(y for _, y in cells)) // 2
        r.draw(screen, (2 * cx - 100, 2 * cy - 60, 200, 120, z))
        pic = screen.subsurface((400 - cw // 2, 240 - ch // 2, cw, ch)).copy()
        return pic

    tone = [pygame.Color(*palette.WORLD[k]) if not isinstance(palette.WORLD[k], str)
            else pygame.Color(palette.WORLD[k]) for k in ("tunnel", "tunnel_edge")]
    for ci, kind in enumerate(KINDS):
        cells = got[kind]
        soil = shot(cells)
        old = {c: (w.material(*c), int(w.shade[c[1], c[0]])) for c in cells}
        for c in cells:
            w.set_cell(*c, W.TUNNEL)
        plain = shot(cells)
        finds = {"root": [], "burrow": [("seed", -3), ("seed", 0), ("seed", 2)], "cave": [("husk", 4)]}[kind]
        for k, n in finds:
            x, y = item(kind, cells, n)
            if k == "seed":
                col.foods.append({"kind": "seed", "x": x, "y": y, "left": 1, "t": 0.0})
            else:
                col.items.append({"kind": "husk", "x": x, "y": y, "t": 0.0, "dumped": True})
        m.renderer.drawn_version = None
        col.version += 1
        filled = shot(cells)
        for ri, (label, k) in enumerate(LOOKS):
            pic = filled.copy()
            if k is None:
                pic = soil.copy()
                dim = pygame.Surface((cw, ch))
                for px in range(0, cw, 2):
                    for py in range(0, ch, 2):
                        same = plain.get_at((px, py)) == soil.get_at((px, py))
                        dim.fill((255, 255, 255) if same else (232, 232, 232), (px, py, 2, 2))
                pic.blit(dim, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            elif k != (1.0, 1.0, 1.0):
                px = pygame.surfarray.pixels3d(pic)
                a = pygame.surfarray.array3d(pic)
                for t in tone:
                    hit = (a == (t.r, t.g, t.b)).all(axis=2)
                    px[hit] = [int(v * f) for v, f in zip((t.r, t.g, t.b), k)]
                del px
            ox, oy = 12 + ci * (cw + 12), 8 + ri * (ch + 42)
            out.blit(font.render(label if ci == 0 else kind, True, (235, 235, 235)), (ox, oy + 8))
            out.blit(pic, (ox, oy + 34))
        # broken into: a tunnel from above and a few ants inside
        top = min(cells, key=lambda c: c[1])
        for dy in range(1, 26):
            for dx in range(4):
                c = (top[0] - 1 + dx + dy // 3, top[1] - dy)
                if w.material(*c) in W.DIGGABLE:
                    w.set_cell(*c, W.TUNNEL)
        walk = [c for c in cells if w.walk[c[1] * C.GRID_W + c[0]] and not w.is_open(c[0], c[1] + 1)]
        for x, y in rng.sample(sorted(walk), min(5, len(walk))):
            a = Ant("worker", x, y, rng.choice((0, 4)), C.WORKER_SPEED, rng, w)
            a.normal = a.prev_n = surface_normal(w, x, y)
            col.workers.append(a)
        col.version += 1
        ox, oy = 12 + ci * (cw + 12), 8 + 3 * (ch + 42)
        out.blit(font.render("broken into: the colour of the nest" if ci == 0 else kind, True, (235, 235, 235)), (ox, oy + 8))
        out.blit(shot(cells), (ox, oy + 34))
        print(kind, len(cells), "cells", len({x for x, _ in cells}), "wide")
        col.foods.clear()
        col.items.clear()
        col.workers.clear()
        del old
    pygame.image.save(out, os.path.join(HERE, "phase-18-block-1.png"))


if __name__ == "__main__":
    main()
