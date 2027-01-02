"""Event sign look sheet (owner, 2027-01-02): three looks for the sign that says what comes next.

Run: SDL_VIDEODRIVER=dummy python3 docs/design/event-sign-sheet.py SURFACE.png OUT.png
Cells are 2 screen px, like the world; text is drawn on top at screen size.
"""
import os
import random
import sys

import pygame

sys.path.insert(0, os.environ.get("REPO", os.path.join(os.path.dirname(__file__), "..", "..")))
from modules.antfarm.follow import clod  # noqa: E402
from modules.antfarm.palette import FOLLOW, WORLD  # noqa: E402

CREAM, PALE = FOLLOW["role"], FOLLOW["step"]
AMBER, DIM = (240, 168, 72), (176, 164, 142)
RIM, SOIL = FOLLOW["rim"], WORLD["topsoil"][0]
SPECKS = WORLD["topsoil"][1:] + WORLD["dirt"][:1]
WOOD, WOOD_D, WOOD_L = (134, 94, 56), (84, 56, 32), (158, 116, 72)
INK = (38, 24, 14)
# state: (level, lead words, rest, icon)
STATES = [("Countdown", 0, "Winter", "in 3 h 20 min", "snow"),
          ("Held up", 0, "Mating flight", "waiting for daylight", "wing"),
          ("10 min before a threat", 1, "", "It's gone quiet in the grass...", "grass"),
          ("3 min before a threat", 2, "", "The ants are uneasy...", "eyes"),
          ("It starts", 3, "Spider", "is hunting near the nest", "spider")]
MISSED = [("7:10", "The old queen died"), ("10:21", "Mating flight: 2 queens came back"),
          ("10:24", "A new queen took over"), ("13:48", "Spider: 1 ant caught")]
ICONS = {
    "snow": ["...#...", ".#.#.#.", "..###..", "#######", "..###..", ".#.#.#.", "...#..."],
    "wing": [".##....", "#..#...", "#...#..", ".#..#..", "..###..", "...####", "....#.#"],
    "grass": ["....#..", "#...#..", "#..#..#", ".#.#.#.", ".#.#.#.", ".###.#.", ".#####."],
    "eyes": [".......", ".##.##.", ".##.##.", "...#...", "#.#.#.#", "#.#.#.#", "#######"],
    "spider": ["#.#.#.#", ".#.#.#.", "..###..", "#######", "..###..", ".#.#.#.", "#.#.#.#"]}


def icon(name, color):
    s = pygame.Surface((7, 7), pygame.SRCALPHA)
    for y, row in enumerate(ICONS[name]):
        for x, c in enumerate(row):
            if c == "#":
                s.set_at((x, y), color)
    return pygame.transform.scale(s, (14, 14))


def colours(level, dark=False):
    if dark:
        return (INK, INK) if level < 2 else ((120, 30, 16), (120, 30, 16))
    return {0: (CREAM, PALE), 1: (DIM, DIM), 2: (AMBER, AMBER), 3: (AMBER, PALE)}[level]


def words(font, lead, rest, cols):
    parts = [font.render(t, True, c) for t, c in ((lead, cols[0]), (rest, cols[1])) if t]
    w = sum(p.get_width() for p in parts) + 6 * (len(parts) - 1)
    s = pygame.Surface((w, max(p.get_height() for p in parts)), pygame.SRCALPHA)
    x = 0
    for p in parts:
        s.blit(p, (x, 0))
        x += p.get_width() + 6
    return s


def look_a(s, st, f, fb):
    """A: the caption's turf clod, top left; the closer hint gets an amber rim."""
    _, level, lead, rest, _ = st
    t = words(f, lead, rest, colours(level))
    rim = AMBER if level >= 2 else RIM
    card = clod((t.get_width() + 36) // 2, 20, 23, SOIL, rim, SPECKS, sod=True, bite=2)
    card.blit(t, (18, 22 - t.get_height() // 2))
    s.blit(card, (10, 8))


def list_a(s, f, fb):
    rows = [words(f, t, w, (CREAM, PALE)) for t, w in MISSED]
    w = max(r.get_width() for r in rows) + 40
    card = clod(w // 2, 64, 29, SOIL, RIM, SPECKS, sod=True, bite=2)
    card.blit(fb.render("While you were away", True, CREAM), (18, 14))
    for i, r in enumerate(rows):
        card.blit(r, (18, 38 + i * 20))
    s.blit(card, (10, 54))


def board(w, h, seed, edge=WOOD_D):
    """A weathered plank, drawn in cells."""
    rng = random.Random(seed)
    wc, hc = w // 2, h // 2
    p = pygame.Surface((wc, hc), pygame.SRCALPHA)
    cut = [rng.randint(0, 2) for _ in range(hc)], [rng.randint(0, 2) for _ in range(hc)]
    for y in range(hc):
        for x in range(cut[0][y // 2 * 2 % hc], wc - cut[1][y // 2 * 2 % hc]):
            p.set_at((x, y), edge if y in (0, hc - 1) else WOOD)
        for _ in range(wc // 14):
            x, n = rng.randrange(3, wc - 12), rng.randint(3, 9)
            if 0 < y < hc - 1:
                for k in range(n):
                    p.set_at((x + k, y), WOOD_L if y % 3 else (120, 82, 48))
    for x in (4, wc - 5):
        p.set_at((x, 3), (52, 48, 44))
    return pygame.transform.scale(p, (wc * 2, hc * 2))


def look_b(s, st, f, fb):
    """B: a wooden board hanging from the top edge on two roots; it swings for the closer hint."""
    _, level, lead, rest, _ = st
    t = words(f, lead, rest, colours(level, dark=True))
    w = (t.get_width() + 40) // 2 * 2
    edge = (150, 62, 26) if level >= 2 else WOOD_D
    b = pygame.Surface((w, 46), pygame.SRCALPHA)
    for x in (16, w - 18):
        pygame.draw.rect(b, WORLD["dirt"][0], (x, 0, 2, 20))
    b.blit(board(w, 30, 5, edge), (0, 16))
    b.blit(t, (20, 31 - t.get_height() // 2))
    if level == 2:
        b = pygame.transform.rotate(b, 2.5)
    s.blit(b, (14, 0 if level != 2 else -4))


def list_b(s, f, fb):
    rows = [words(f, t, w, (INK, INK)) for t, w in MISSED]
    w = (max(r.get_width() for r in rows) + 40) // 2 * 2
    for x in (30, w - 4):
        pygame.draw.rect(s, WORLD["dirt"][0], (x, 46, 2, 12))
    s.blit(board(w, 124, 9), (14, 56))
    s.blit(fb.render("While you were away", True, INK), (34, 66))
    for i, r in enumerate(rows):
        s.blit(r, (34, 92 + i * 20))


def look_c(s, st, f, fb):
    """C: a small clod with a picture; words only when there is something to say soon."""
    _, level, lead, rest, ic = st
    cols = colours(level)
    short = {"in 3 h 20 min": "3 h 20 min", "waiting for daylight": "at daylight"}.get(rest)
    t = None
    if short:
        t = words(f, "", short, cols)
    elif level >= 2:
        t = words(f, lead, rest, cols)
    w = 44 + (t.get_width() + 6 if t else 0)
    rim = AMBER if level >= 2 else RIM
    card = clod(w // 2, 20, 31, SOIL, rim, SPECKS, sod=True, bite=2)
    card.blit(icon(ic, cols[0]), (14, 15))
    if t:
        card.blit(t, (36, 22 - t.get_height() // 2))
    s.blit(card, (10, 8))


def list_c(s, f, fb):
    rows = [(icon(i, CREAM), words(f, t, w, (CREAM, PALE)))
            for (t, w), i in zip(MISSED, ("grass", "wing", "wing", "spider"))]
    w = max(r.get_width() for _, r in rows) + 60
    card = clod(w // 2, 56, 37, SOIL, RIM, SPECKS, sod=True, bite=2)
    for i, (ic, r) in enumerate(rows):
        card.blit(ic, (16, 18 + i * 21))
        card.blit(r, (40, 18 + i * 21))
    s.blit(card, (10, 54))


def main(shot, out):
    pygame.init()
    f, fb = pygame.font.Font(None, 20), pygame.font.Font(None, 22)
    f.set_bold(False)
    h1, small = pygame.font.Font(None, 34), pygame.font.Font(None, 20)
    base = pygame.image.load(shot)
    looks = [("A   Turf clod, like the ant captions", look_a, list_a),
             ("B   Wooden board hanging from the top; it swings when a threat is close", look_b, list_b),
             ("C   Small picture sign; fewer words", look_c, list_c)]
    gap, head, cw = 14, 44, 380
    sheet = pygame.Surface((800 + cw + gap * 3, (480 + head + gap) * 3 + gap))
    sheet.fill((32, 34, 40))
    for i, (label, fn, lst) in enumerate(looks):
        y0 = gap + i * (480 + head + gap)
        sheet.blit(h1.render(label, True, (235, 235, 235)), (gap, y0 + 6))
        s = base.copy()
        fn(s, STATES[0], f, fb)
        lst(s, f, fb)
        sheet.blit(s, (gap, y0 + head))
        for k, st in enumerate(STATES):
            y = y0 + head + k * 96
            c = base.copy()
            fn(c, st, f, fb)
            sheet.blit(small.render(st[0], True, (190, 194, 204)), (gap * 2 + 800, y))
            sheet.blit(c, (gap * 2 + 800, y + 18), (0, 0, cw, 72))
    pygame.image.save(sheet, out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
