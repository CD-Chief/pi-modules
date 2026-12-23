"""Moving look sheet for phase 12 block 1: worker idle, cleaning, resting and grooming.

Builds the frames from the game's worker side sprite (sprites.WORKER_SIDE_FINE_TEXT) by small
pixel edits, in the game's palette, and writes an animated GIF (15 fps) headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-12-anim-sheet.py [out_dir]
"""
import os
import sys

import pygame
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
pygame.init()
pygame.display.set_mode((1, 1))

from modules.antfarm import palette, sprites as S  # noqa: E402

WK = palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]
COLS = {"B": WK["body"], "T": WK["thorax"], "s": WK["sheen"], "L": WK["leg"]}
W_ = palette.WORLD
BASE = S.parse(S.WORKER_SIDE_FINE_TEXT[0])
WALK2 = S.parse(S.WORKER_SIDE_FINE_TEXT[1])
FPS = 15
FONT = pygame.font.Font(None, 24)
FONT_B = pygame.font.Font(None, 30)


def edit(base, clear=(), put=(), shift=None):
    """A copy of base with cells cleared, cells set to a letter, and optionally a block of
    cells moved: shift = (rows, cols, dr, dc)."""
    g = [row[:] for row in base]
    h, w = len(g), len(g[0])
    if shift:
        rows, cols, dr, dc = shift
        src = {(r, c): base[r][c] for r in rows for c in cols if base[r][c] != "."}
        for (r, c) in src:
            g[r][c] = "."
        for (r, c), ch in src.items():
            if 0 <= r + dr < h and 0 <= c + dc < w:
                g[r + dr][c + dc] = ch
    for r, c in clear:
        g[r][c] = "."
    for r, c, ch in put:
        g[r][c] = ch
    return g


# Antennae (one shows in profile): from the head top (row 2, col 11).
ANT_BASE = ((0, 12), (1, 11))
def antenna(g, cells):
    return edit(g, clear=ANT_BASE, put=[(r, c, "L") for r, c in cells])


A_UP = antenna(BASE, ((0, 11), (1, 11)))
A_FWD = antenna(BASE, ((1, 12), (1, 13)))
A_TAP = antenna(BASE, ((2, 13), (4, 13)))

# Self-cleaning: the front leg (row 4 col 9, row 5 col 10, row 6 col 11) comes up in front
# of the face and the antenna is drawn down through it.
FRONT_LEG = ((5, 10), (6, 11))
C1 = edit(BASE, clear=ANT_BASE + FRONT_LEG, put=((4, 10, "L"), (4, 11, "L"), (4, 12, "L"),
                                              (1, 12, "L"), (2, 13, "L")))
C2 = edit(BASE, clear=ANT_BASE + FRONT_LEG, put=((4, 10, "L"), (4, 11, "L"), (3, 12, "L"),
                                              (0, 13, "L"), (1, 13, "L")))
C3 = edit(BASE, clear=ANT_BASE + FRONT_LEG + ((3, 13),),
          put=((4, 10, "L"), (4, 11, "L"), (4, 12, "L"), (4, 13, "L"), (1, 12, "L"), (2, 13, "L")))
# Head dip: head and antenna one row down.
DIP = edit(C1, shift=(range(0, 4), range(10, 14), 1, 0))

# Resting: body lowered a row, legs tucked, antenna folded back over the head.
REST = edit(BASE, clear=[(r, c) for r in (5, 6) for c in range(14)])     # legs folded away
REST = edit(REST, shift=(range(0, 5), range(0, 14), 2, 0))                # body down on the floor
REST = edit(REST, clear=((2, 12), (3, 11)), put=((3, 10, "L"), (3, 9, "L")))  # antenna folded back
REST = edit(REST, put=((6, 6, "L"), (6, 9, "L")))                          # leg tips under it
REST2 = edit(REST, clear=((3, 9),), put=((2, 10, "L"),))                   # antenna lifts a little

# Grooming a nestmate: the groomer's head bobs down, its mouth at the other's head.
G_DOWN = edit(BASE, shift=(range(0, 4), range(10, 14), 1, 0))
G_DOWN = antenna(G_DOWN, ())


def surf(grid, flip=False):
    s = S.to_surface(S.flip_x(grid) if flip else grid, COLS)
    return s


def seq(*pairs):
    """[(grid, frames)] expanded to one grid per 15 fps frame."""
    out = []
    for g, n in pairs:
        out += [g] * n
    return out


IDLE = seq((BASE, 12), (A_UP, 4), (BASE, 6), (A_FWD, 5), (A_TAP, 3), (A_FWD, 2), (A_TAP, 3),
           (A_FWD, 3), (BASE, 22))
CLEAN = seq((BASE, 10), (C1, 3), (C2, 3), (C1, 3), (C2, 3), (C3, 3), (C1, 3), (C2, 3), (DIP, 4),
            (C1, 3), (C2, 3), (BASE, 20))
RESTS = seq((BASE, 8), (REST, 30), (REST2, 10), (REST, 12))
GROOMER = seq((BASE, 10), (G_DOWN, 4), (BASE, 3), (G_DOWN, 4), (BASE, 3), (G_DOWN, 4), (BASE, 3),
              (G_DOWN, 4), (BASE, 25))
GROOMED = seq((A_UP, 60))
WALK = seq((BASE, 2), (WALK2, 2)) * 15
N = 60


def at(frames, i):
    return frames[i % len(frames)]


def tunnel(w, h):
    s = pygame.Surface((w, h))
    s.fill(W_["tunnel"])
    s.fill(W_["tunnel_edge"], (0, h - 2, w, 2))
    return s


def box(title, sub, art, z):
    pad = 10
    w = art.get_width() * z + 2 * pad
    p = pygame.Surface((max(w, 260), art.get_height() * z + 2 * pad + 52))
    p.fill((24, 26, 31))
    p.blit(FONT_B.render(title, True, (216, 220, 228)), (pad, 6))
    p.blit(FONT.render(sub, True, (150, 156, 168)), (pad, 30))
    p.blit(pygame.transform.scale(art, (art.get_width() * z, art.get_height() * z)), (pad, 52 + pad))
    return p


def frame(i):
    z = 10
    panels = []
    # Each animation alone, zoom 10.
    for title, sub, frames in (("Idle: antennae", "up, forward, tapping", IDLE),
                               ("Cleaning", "leg over antenna, head dip", CLEAN),
                               ("Resting", "low, legs tucked", RESTS)):
        t = tunnel(22, 11)
        t.blit(surf(at(frames, i)), (4, 11 - 2 - 7))
        panels.append(box(title, sub, t, z))
    t = tunnel(36, 11)
    t.blit(surf(at(GROOMER, i)), (3, 2))
    t.blit(surf(at(GROOMED, i), flip=True), (18, 2))
    panels.append(box("Grooming a nestmate", "left ant licks the other's head", t, z))
    # In the farm at zoom 3: a chamber with ants doing these at once.
    ch = tunnel(170, 14)
    ants = ((6, IDLE, False, 0), (28, CLEAN, False, 17), (50, RESTS, True, 5),
            (78, GROOMER, False, 9), (93, GROOMED, True, 0), (118, IDLE, True, 31))
    for x, frames, fl, off in ants:
        ch.blit(surf(at(frames, i + off), fl), (x, 14 - 2 - 7))
    wx = int(i * 0.9) % 170 - 20
    ch.blit(surf(at(WALK, i)), (wx, 14 - 2 - 7))
    big = box("In a chamber at zoom 4, as on the screen",
              "several at once, offset in time; one walking past", ch, 4)
    gap = 12
    row1 = panels
    width = max(sum(p.get_width() for p in row1) + gap * (len(row1) + 1), big.get_width() + 2 * gap)
    height = 50 + max(p.get_height() for p in row1) + gap + big.get_height() + gap
    s = pygame.Surface((width, height))
    s.fill((14, 15, 18))
    s.blit(pygame.font.Font(None, 34).render("Phase 12 block 1: worker idle, cleaning, resting, grooming",
                                              True, (216, 220, 228)), (gap, 12))
    x = gap
    for p in row1:
        s.blit(p, (x, 46))
        x += p.get_width() + gap
    s.blit(big, (gap, 46 + max(p.get_height() for p in row1) + gap))
    return s


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    total = 120
    imgs = []
    for i in range(total):
        s = frame(i)
        imgs.append(Image.frombytes("RGB", s.get_size(), pygame.image.tostring(s, "RGB")))
    path = os.path.join(out_dir, "phase-12-block-1.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // FPS, loop=0)
    pygame.image.save(frame(14), os.path.join(out_dir, "phase-12-block-1-still.png"))
    print("wrote", path, imgs[0].size)


if __name__ == "__main__":
    main()
