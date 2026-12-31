"""Phase 15 winged ants look sheet (moving): sizes, take-off, males flying in, a queen landing
and pulling off her wings.

Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-15-winged-sheet.py
Writes docs/design/phase-15-winged.gif and phase-15-winged-still.png. Sprites are fine sprites
(1 px = 1 frame px, shown at zoom 3); the winged queen is the game's QUEEN_WINGED_FINE_TEXT.
"""
import math
import os
import random  # noqa: F401
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

from modules.antfarm import palette  # noqa: E402
from modules.antfarm import sprites as S  # noqa: E402

pygame.init()
SP = palette.SPECIES[palette.ACTIVE_SPECIES]
WK, QN, WING = SP["worker"], SP["queen"], SP["wing"]
W_ = palette.WORLD
FPS, N, Z = 15, 120, 4
PW, PH = 150, 90             # panel size in frame px (shown at zoom 4)
FONT, FONT_B = pygame.font.Font(None, 24), pygame.font.Font(None, 30)

COLS = {"B": WK["body"], "T": WK["thorax"], "s": WK["sheen"], "L": WK["leg"],
        "Q": QN["body"], "D": QN["dark"], "S": QN["sheen"], "W": WING,
        "M": (24, 18, 16), "H": (34, 26, 22), "A": WK["leg"], "e": (60, 52, 48)}

# Winged male, side view facing east: slimmer than a worker but a little longer, small head with a
# big eye (e), long antennae (A), wings past the gaster. Lasius niger males are about 3.5 mm,
# workers 3 to 5 mm, queens about 9 mm.
MALE_TEXT = (
    """
. . . . . . . . . . . . . . . . A .
. W W W W W W W W W . . . . . A . .
W W W W W W W W . . . . . . A . . .
. M M M . . T T T . . H H A . . . .
M M M M M L T T T T L H e H . . . .
. M M M . . L . L L . . . . . . . .
. . . . . L . . L . L . . . . . . .
. . . . . L . . L . . L . . . . . .
""",
    """
. . . . . . W W W W W W . . . . A .
. . . . W W W W W W . . . . . A . .
. . . . . . . . . . . . . . A . . .
. M M M . . T T T . . H H A . . . .
M M M M M L T T T T L H e H . . . .
. M M M . . L . L L . . . . . . . .
. . . . . . L L . . L . . . . . . .
. . . . . . . L . . L . . . . . . .
""",
)
QUEEN_W = S.QUEEN_WINGED_FINE_TEXT
QUEEN_BARE = S.QUEEN_SIDE_FINE_TEXT
WORKER = S.WORKER_SIDE_FINE_TEXT
WINGS_ITEM = S.WINGS_ITEM_FINE_TEXT


def surf(text, flip=False, wing_alpha=255):
    g = S.parse(text)
    h, w = len(g), len(g[0])
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c in COLS:
                a = wing_alpha if c == "W" else 255
                s.set_at((x, y), COLS[c] + (a,))
    return pygame.transform.flip(s, True, False) if flip else s


def flyer(text, i, flip=False):
    """In flight: the body with legs tucked, two wings beating up, level and down (a blur on the
    down stroke), hinged at the top of the thorax."""
    g = [r for r in S.parse(text) if r]
    body = [["." if c == "W" else ("." if c == "L" and y > 5 else c) for c in row]
            for y, row in enumerate(g)]
    top = next(y for y, row in enumerate(body) if any(c in "TD" for c in row))
    root = next(x for x, c in enumerate(body[top]) if c in "TD") + 1
    length = 12 if any("Q" in row for row in body) else 10
    base = surf("\n" + "\n".join(" ".join(r) for r in body) + "\n")
    w, h = base.get_size()
    pad = 9
    s = pygame.Surface((w + pad, h + 2 * pad), pygame.SRCALPHA)
    s.blit(base, (pad, pad))
    rx, ry = root + pad, top + pad
    ph = (i // 1) % 4
    dy = (-7, -2, 4, -2)[ph]
    alpha = (190, 200, 110, 200)[ph]
    for k, (ln, off) in enumerate(((length, 0), (length - 3, 2))):
        tip = (rx - ln, ry + dy + off * (1 if dy >= 0 else -1) // 2)
        poly = [(rx, ry), (rx + 1, ry), (tip[0] + 2, tip[1] + (1 if dy < 0 else -1)), tip]
        pygame.draw.polygon(s, WING + (alpha - 40 * k,), poly)
        pygame.draw.line(s, (240, 246, 250, alpha), (rx, ry), tip)
    return pygame.transform.flip(s, True, False) if flip else s


def ground(s, y0, blades=()):
    s.fill(W_["sky"])
    pygame.draw.rect(s, W_["topsoil"][0], (0, y0, PW, PH - y0))
    rng = random.Random(3)
    for x in range(PW):
        for y in range(y0, PH):
            if rng.random() < 0.12:
                s.set_at((x, y), W_["topsoil"][1])
        s.set_at((x, y0), W_["grass"][x % 2])
    for (bx, top, lean) in blades:   # tall grass blades
        for y in range(top, y0):
            t = (y0 - y) / max(1, y0 - top)
            x = bx + int(lean * t * t)
            pygame.draw.line(s, W_["blade"][1], (x - 1, y), (x + 1, y))
            s.set_at((x - 1, y), W_["blade"][0])


def put(s, img, x, y):
    """Blit with (x, y) at the sprite's bottom middle (feet)."""
    s.blit(img, (round(x - img.get_width() / 2), round(y - img.get_height())))


def panel_sizes(i):
    s = pygame.Surface((PW, PH))
    ground(s, 66)
    f = (i // 4) % 2
    put(s, surf(WORKER[f]), 30, 66)
    put(s, surf(MALE_TEXT[f]), 70, 66)
    put(s, surf(QUEEN_W[0]), 116, 66)
    put(s, flyer(MALE_TEXT[0], i), 70, 40)
    put(s, flyer(QUEEN_W[0], i + 2), 116, 40)
    return s, [("worker", 30), ("male", 70), ("winged queen", 116)]


BLADE = (75, 14, 5)


def blade_x(y):
    bx, top, lean = BLADE
    t = (66 - y) / (66 - top)
    return bx + int(lean * t * t)


def panel_takeoff(i):
    """A winged queen climbs a blade, beats her wings at the tip, and takes off; a male follows."""
    s = pygame.Surface((PW, PH))
    ground(s, 66, (BLADE, (25, 30, -3), (125, 24, 4)))
    t = i / N
    if t < 0.4:          # climbing, body turned up the blade
        y = 66 - (66 - 18) * t / 0.4
        img = pygame.transform.rotate(surf(QUEEN_W[(i // 3) % 2]), 90)
        s.blit(img, (blade_x(y) - img.get_width() + 2, y - img.get_height() // 2))
    elif t < 0.6:        # at the tip, wings open and beat
        img = flyer(QUEEN_W[0], i) if (i // 2) % 2 else surf(QUEEN_W[1])
        put(s, img, blade_x(16) + 4, 18)
    else:                # up and away with a wobble
        k = (t - 0.6) / 0.4
        x = blade_x(16) + 4 + 70 * k
        y = 18 - 26 * k + 4 * math.sin(k * 18)
        put(s, flyer(QUEEN_W[0], i), x, y)
    if t > 0.5:          # a male goes up after her from the grass
        k = (t - 0.5) / 0.5
        put(s, flyer(MALE_TEXT[0], i + 1), 28 + 90 * k, 50 - 60 * k + 5 * math.sin(k * 22))
    else:
        put(s, surf(MALE_TEXT[(i // 4) % 2]), 28, 66)
    return s, []


def panel_males(i):
    """Males from elsewhere fly in from the right edge; one meets a queen in the air."""
    s = pygame.Surface((PW, PH))
    ground(s, 74, ((22, 40, 3), (130, 36, -3)))
    t = i / N
    for m, sy in enumerate((14, 44, 28, 58)):
        start = m * 0.15
        k = max(0.0, t - start) / (1 - start)
        sx = PW + 20
        x = sx - 150 * k
        y = sy + 6 * math.sin(k * 14 + m * 2)
        if k > 0:
            put(s, flyer(MALE_TEXT[0], i + m, flip=True), x, y)
    # the queen circles left of centre; at t 0.6 to 0.8 a male flies with her
    qx = 55 + 20 * math.cos(t * 6.28)
    qy = 34 + 8 * math.sin(t * 12.5)
    put(s, flyer(QUEEN_W[0], i), qx, qy)
    if 0.6 < t < 0.85:
        put(s, flyer(MALE_TEXT[0], i + 1), qx + 5, qy - 7)
    return s, []


def panel_landing(i):
    """A mated queen drops to the soil, bends and pulls off her wings, and walks to the entrance;
    the wings stay on the ground. Some queens come back home this way as extra queens."""
    s = pygame.Surface((PW, PH))
    ground(s, 66, ((15, 30, 3),))
    # entrance at x 118
    pygame.draw.rect(s, W_["tunnel"], (114, 66, 8, 30))
    pygame.draw.line(s, W_["tunnel_edge"], (114, 66), (114, 90))
    pygame.draw.line(s, W_["tunnel_edge"], (121, 66), (121, 90))
    t = i / N
    if t < 0.25:         # gliding down
        k = t / 0.25
        put(s, flyer(QUEEN_W[0], i), 20 + 34 * k, 14 + 52 * k)
    elif t < 0.55:       # landed: rubs, wings off at 0.45
        k = (t - 0.25) / 0.3
        if k < 0.65:
            img = surf(QUEEN_W[(i // 3) % 2])
            put(s, img, 56 + ((i // 2) % 2), 66)
        else:
            put(s, surf(QUEEN_BARE[0]), 56, 66)
    else:                # walks to the entrance and goes in
        k = (t - 0.55) / 0.45
        x = 56 + 62 * min(1, k * 1.3)
        y = 66 + max(0, (k * 1.3 - 1)) * 60
        put(s, surf(QUEEN_BARE[(i // 3) % 2]), x, y)
    if t >= 0.25 + 0.3 * 0.65:
        put(s, surf(WINGS_ITEM), 46, 66)
    return s, []


PANELS = [("Sizes", "worker, winged male, winged queen (the game's founding queen)", panel_sizes),
          ("Take-off", "a queen climbs a grass blade, beats her wings, flies; a male follows",
           panel_takeoff),
          ("Males fly in", "males from other nests come in from the edge; one meets our queen",
           panel_males),
          ("Back home", "a mated queen lands, pulls off her wings, walks into the nest",
           panel_landing)]


def frame(i):
    head, gap = 52, 12
    W, H = PW * Z, PH * Z
    out = pygame.Surface((W * 2 + gap * 3, (H + head) * 2 + gap * 3))
    out.fill((32, 34, 40))
    for k, (title, sub, fn) in enumerate(PANELS):
        x0, y0 = gap + (k % 2) * (W + gap), gap + (k // 2) * (H + head + gap)
        out.blit(FONT_B.render(title, True, (235, 235, 235)), (x0, y0 + 2))
        out.blit(FONT.render(sub, True, (170, 176, 188)), (x0, y0 + 28))
        s, labels = fn(i)
        big = pygame.transform.scale(s, (W, H))
        for text, lx in labels:
            img = FONT.render(text, True, (240, 236, 220))
            big.blit(img, (lx * Z - img.get_width() // 2, 72 * Z))
        out.blit(big, (x0, y0 + head))
    return out


def main():
    imgs = []
    for i in range(N):
        f = frame(i)
        if i == N // 2:
            pygame.image.save(f, os.path.join(HERE, "phase-15-winged-still.png"))
        raw = pygame.image.tostring(f, "RGB")
        imgs.append(Image.frombytes("RGB", f.get_size(), raw).quantize(colors=128))
    path = os.path.join(HERE, "phase-15-winged.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // FPS, loop=0)
    print(path)


if __name__ == "__main__":
    main()
