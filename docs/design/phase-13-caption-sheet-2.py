"""Phase 13 caption look sheet 2: dirt themed captions (owner, 2026-12-25: "dirt themed,
jagged and stuff").

Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-13-caption-sheet-2.py SURFACE.png NEST.png
Writes docs/design/phase-13-captions-dirt.png. The panels are drawn in cells (1 cell = 2 screen
px, like the world) with ragged edges and soil speckles; the text is drawn on top at screen size.
"""
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from modules.antfarm.palette import WORLD  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "phase-13-captions-dirt.png")
SHOTS = [(0, (410, 224), "Forager", "heading out to search", 74),
         (1, (560, 376), "Nurse", "feeding a larva", 31)]
CREAM = (236, 214, 162)      # seed highlight, the role word
PALE = (226, 220, 204)       # the step words
INK = (40, 26, 16)           # text on the tunnel coloured strip


def hide_badge(s):
    s.blit(s.subsurface((560, 8, 140, 28)).copy(), (660, 8))


def _walk(rng, n, hi):
    """A ragged edge: a random walk in whole cells, 0 to hi, that moves in runs (chunks)."""
    out, v = [], rng.randint(0, hi)
    while len(out) < n:
        run = rng.randint(1, 4)
        v = max(0, min(hi, v + rng.choice((-2, -1, 1, 2))))
        out += [v] * run
    return out[:n]


def clod(wc, hc, seed, fill, rim, specks, sod=False, bite=3):
    """A ragged soil panel wc x hc cells with a drop shadow, returned at screen size (2x)."""
    rng = random.Random(seed)
    s = pygame.Surface((wc + 2, hc + 2), pygame.SRCALPHA)
    top, bot = _walk(rng, wc, bite), _walk(rng, wc, bite)
    left, right = _walk(rng, hc, bite), _walk(rng, hc, bite)
    inside = set()
    for x in range(wc):
        for y in range(hc):
            if y < top[x] or y >= hc - bot[x] or x < left[y] or x >= wc - right[y]:
                continue
            inside.add((x, y))
    for (x, y) in inside:   # shadow one cell down and right
        s.set_at((x + 1, y + 1), (12, 8, 5, 170))
    for (x, y) in inside:
        edge = any((x + dx, y + dy) not in inside for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        c = rim if edge else (rng.choice(specks) if rng.random() < 0.16 else fill)
        s.set_at((x, y), c)
    if sod:   # grass tufts on the top edge, like a dug-up clod of turf
        g = WORLD["grass"] + WORLD["blade"][1:]
        for x in range(wc):
            y = min((yy for yy in range(hc) if (x, yy) in inside), default=None)
            if y is None:
                continue
            s.set_at((x, y), rng.choice(g))
            if rng.random() < 0.45:
                for k in range(1, rng.randint(2, 4)):
                    if y - k >= 0:
                        s.set_at((x, y - k), rng.choice(g))
    for _ in range(3):   # pebbles
        px, py = rng.randrange(3, wc - 4), rng.choice((hc - 5, 4))
        if (px, py) in inside and (px + 1, py) in inside:
            s.set_at((px, py), WORLD["stone"][0])
            s.set_at((px + 1, py), WORLD["stone"][1])
    return pygame.transform.scale(s, ((wc + 2) * 2, (hc + 2) * 2))


def pix_brackets(s, p, r=18, l=4, c=WORLD["tunnel"]):
    """Corner brackets in chunky 2 px cells, tunnel coloured with a dark edge."""
    x0, y0 = p
    for dx in (-1, 1):
        for dy in (-1, 1):
            cx, cy = x0 + dx * r, y0 + dy * r
            for i in range(l):
                for (bx, by) in ((cx - dx * i * 2, cy), (cx, cy - dy * i * 2)):
                    pygame.draw.rect(s, WORLD["topsoil"][0], (bx - 1, by - 1, 4, 4))
            for i in range(l):
                for (bx, by) in ((cx - dx * i * 2, cy), (cx, cy - dy * i * 2)):
                    pygame.draw.rect(s, c, (bx, by, 2, 2))


def option_d(s, p, role, step, left, f20, f24):
    """D: a dark clod card top left, role over step, a dug tunnel strip for the time left;
    pixel brackets round the ant."""
    r = f24.render(role, True, CREAM)
    t = f20.render(step, True, PALE)
    wc = (max(r.get_width(), t.get_width()) + 30) // 2
    card = clod(wc, 35, 7, WORLD["topsoil"][0], (30, 20, 12),
                WORLD["topsoil"][1:] + WORLD["dirt"][:1])
    card.blit(r, (16, 12))
    card.blit(t, (16, 34))
    bw = (wc * 2 - 30) * left // 120 // 2 * 2
    pygame.draw.rect(card, WORLD["tunnel_edge"], (16, 54, wc * 2 - 32, 4))
    pygame.draw.rect(card, WORLD["tunnel"], (16, 54, bw, 4))
    s.blit(card, (10, 10))
    pix_brackets(s, p)


def option_e(s, p, role, step, left, f20, f24):
    """E: a turf clod bottom left (grass fringe on top), role and step on one line."""
    r = f20.render(role, True, CREAM)
    t = f20.render(step, True, PALE)
    wc = (r.get_width() + t.get_width() + 40) // 2
    card = clod(wc, 20, 11, WORLD["topsoil"][0], (30, 20, 12),
                WORLD["topsoil"][1:] + WORLD["dirt"][:1], sod=True, bite=2)
    y = 22 - r.get_height() // 2
    card.blit(r, (18, y))
    card.blit(t, (18 + r.get_width() + 6, y))
    s.blit(card, (10, 480 - 10 - card.get_height()))


def option_f(s, p, role, step, left, f20, f24):
    """F: a dug tunnel strip (tunnel colour, ragged darker edge), dark text, bottom left;
    a small pixel pointer over the ant."""
    r = f20.render(role + ":", True, (110, 60, 30))
    t = f20.render(step, True, INK)
    wc = (r.get_width() + t.get_width() + 40) // 2
    card = clod(wc, 18, 5, WORLD["tunnel"], WORLD["tunnel_edge"], ((170, 136, 98),), bite=2)
    y = 18 - r.get_height() // 2
    card.blit(r, (18, y))
    card.blit(t, (18 + r.get_width() + 5, y))
    s.blit(card, (10, 480 - 10 - card.get_height()))
    ax, ay = p[0] // 2 * 2, p[1] - 20
    for row, half in enumerate((3, 2, 1, 0)):
        for i in range(-half - 1, half + 2):
            pygame.draw.rect(s, WORLD["topsoil"][0], (ax + i * 2, ay + row * 2, 2, 2))
    for row, half in enumerate((2, 1, 0)):
        for i in range(-half, half + 1):
            pygame.draw.rect(s, WORLD["tunnel"], (ax + i * 2, ay + row * 2, 2, 2))


def main(paths):
    pygame.init()
    f20, f24, f32 = (pygame.font.Font(None, n) for n in (20, 24, 32))
    frames = [pygame.image.load(p) for p in paths]
    for f in frames:
        hide_badge(f)
    opts = [("D  dark clod card top left, dug strip for the time left, pixel brackets", option_d),
            ("E  turf clod bottom left, grass tufts on top", option_e),
            ("F  dug tunnel strip bottom left, pixel pointer over the ant", option_f)]
    head, gap = 40, 12
    sheet = pygame.Surface((800 * 2 + gap * 3, (480 + head) * 3 + gap * 4))
    sheet.fill((32, 34, 40))
    for row, (label, fn) in enumerate(opts):
        y0 = gap + row * (480 + head + gap)
        sheet.blit(f32.render(label, True, (235, 235, 235)), (gap, y0 + 8))
        for col, (fi, p, role, step, left) in enumerate(SHOTS):
            s = frames[fi].copy()
            fn(s, p, role, step, left, f20, f24)
            sheet.blit(s, (gap + col * (800 + gap), y0 + head))
    pygame.image.save(sheet, OUT)
    # close-ups of the three panels, 2x, so the jagged edge reads
    zoom = pygame.Surface((3 * 420 + 4 * gap, 190))
    zoom.fill((32, 34, 40))
    for i, (_, fn) in enumerate(opts):
        s = frames[1].copy()
        fn(s, SHOTS[1][1], "Nurse", "feeding a larva", 31, f20, f24)
        crop = s.subsurface((0, 0, 210, 85) if i == 0 else (0, 480 - 85, 210, 85))
        zoom.blit(pygame.transform.scale(crop, (420, 170)), (gap + i * (420 + gap), 10))
    pygame.image.save(zoom, OUT.replace(".png", "-close.png"))
    print(OUT)


if __name__ == "__main__":
    main(sys.argv[1:3])
