"""Look sheet for phase 15 block 2: winged brood in a room and winged ants waiting there.

Three options side by side; A is the one the plan builds. Run:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-15-block-2-sheet.py
Writes docs/design/phase-15-block-2.png. Fine sprites, 1 px = 1 frame px, shown at zoom 5.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from modules.antfarm import palette as P  # noqa: E402
from modules.antfarm import sprites as S  # noqa: E402

pygame.init()
Z, PW, PH = 5, 150, 92
FONT, FONT_B = pygame.font.Font(None, 22), pygame.font.Font(None, 30)
SP = P.SPECIES[P.ACTIVE_SPECIES]
BR = SP["brood"]
BC = {"G": BR["larva"], "g": BR["larva_shade"], "k": BR["gut"], "C": BR["cocoon"],
      "c": BR["cocoon_shade"], "M": BR["meconium"], "h": S.mix(BR["cocoon"], (255, 250, 235), 0.35)}
DARK = dict(BC, C=S.mix(BR["cocoon"], (120, 95, 65), 0.35), c=S.mix(BR["cocoon_shade"], (90, 70, 48), 0.4))

QUEEN_LARVA = """
. . . G G G G . . . .
. G G G k k G G G . .
G G G k k k k G G G g
G G G G k k G G G G g
. g G G G G G G G g .
. . g g . . . g g . .
"""
QUEEN_COCOON = """
. . . C C C C C C C . . . .
. C C h h h C C C C C C . .
C C C C C C C C C C C C C M
c C C C C C C C C C C C C M
. c c C C C C C C C C c c .
. . . c c c c c c c c . . .
"""
MID_LARVA = """
. . G G G G G . .
. G G k k k G G .
G G G k k G G G g
. g G G G G G g .
"""
MID_COCOON = """
. . C C C C C C C . .
. C h h C C C C C C .
C C C C C C C C C C M
c C C C C C C C C c M
. . c c c c c c c . .
"""
OPTIONS = (
    ("A (built): queens' brood clearly bigger, males' as the workers'", QUEEN_LARVA, QUEEN_COCOON, BC),
    ("B: as A, males' cocoons darker", QUEEN_LARVA, QUEEN_COCOON, DARK),
    ("C: queens' brood only a little bigger", MID_LARVA, MID_COCOON, BC),
)


def spr(text, colours=BC, left=False):
    s = S.to_surface(S.parse(text), colours)
    return pygame.transform.flip(s, True, False) if left else s


def put(s, img, x, foot):
    s.blit(img, (x, foot - img.get_height()))


def panel(bank, larva_q, cocoon_q, male_c):
    s = pygame.Surface((PW, PH))
    s.fill(P.WORLD["dirt"][0] if "dirt" in P.WORLD else (96, 70, 48))
    pygame.draw.rect(s, P.WORLD["tunnel"], (4, 6, PW - 8, 20))
    pygame.draw.rect(s, P.WORLD["tunnel"], (4, 40, PW - 8, 46), border_radius=6)
    worker_l, worker_c = S.LARVA_FINE_TEXT[2], S.COCOON_FINE_TEXT[0]
    # upper strip: worker larva, queen larva, worker cocoon, male cocoon, queen cocoon
    for x, img in ((10, spr(worker_l)), (36, spr(larva_q)), (66, spr(worker_c)),
                   (94, spr(S.COCOON_FINE_TEXT[2], male_c)), (122, spr(cocoon_q))):
        put(s, img, x, 24)
    # the room: a heap, two nurses, winged ants waiting on the floor and the back wall
    f = 86
    for x, up, img in ((22, 0, spr(worker_c)), (32, 0, spr(cocoon_q)), (47, 0, spr(worker_c, left=True)),
                       (57, 0, spr(S.COCOON_FINE_TEXT[2], male_c)), (27, 4, spr(worker_c)),
                       (12, 0, spr(larva_q)), (68, 0, spr(worker_l)), (40, 5, spr(larva_q, left=True))):
        put(s, img, x, f - up)
    side = (0, 1)
    put(s, bank.winged_side["gyne"][0][(side, 0)], 80, f)
    put(s, bank.winged_side["male"][0][(side, 4)], 106, f)
    put(s, bank.worker_side[0][(side, 0)], 126, f)
    s.blit(bank.winged_top["gyne"][0][0], (100, 54))
    s.blit(bank.winged_top["male"][0][4], (74, 50))
    s.blit(bank.worker_top[0][2], (30, 56))
    return s


def main():
    pygame.display.set_mode((1, 1))
    bank = S.SpriteBank()
    w, h = PW * Z + 40, (PH * Z + 74) * len(OPTIONS) + 20
    out = pygame.Surface((w, h))
    out.fill((28, 26, 24))
    y = 12
    names = ((10, "worker larva"), (36, "queen larva"), (64, "worker cocoon"),
             (92, "male cocoon"), (119, "queen cocoon"))
    for title, lq, cq, mc in OPTIONS:
        out.blit(FONT_B.render(title, True, (240, 232, 215)), (20, y))
        out.blit(pygame.transform.scale(panel(bank, lq, cq, mc), (PW * Z, PH * Z)), (20, y + 28))
        for x, n in names:
            out.blit(FONT.render(n, True, (245, 235, 215)), (20 + x * Z, y + 28 + 28 * Z))
        y += PH * Z + 74
    pygame.image.save(out, os.path.join(HERE, "phase-15-block-2.png"))


if __name__ == "__main__":
    main()
