"""Moving look sheet for phase 12 block 2: queen and brood.

Queen laying (gaster pulse, an egg set down), queen cleaning, tenders grooming her, a callow
working its way out of its cocoon with a nurse tearing the silk, and the block 8 brood life
(larva wriggle, cocoon twitch) for context. Built from the game's sprites by small pixel edits,
in the game's palette; writes an animated GIF (15 fps) and a still, headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-12-anim-sheet-2.py [out_dir]
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("anim1", os.path.join(HERE, "phase-12-anim-sheet.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

S, palette = A.S, A.palette
SP = palette.SPECIES[palette.ACTIVE_SPECIES]
QN, WK, BR = SP["queen"], SP["worker"], SP["brood"]
QCOLS = {"Q": QN["body"], "D": QN["dark"], "S": QN["sheen"], "L": WK["leg"]}
CAL = WK["callow"]
CCOLS = {"B": CAL["body"], "T": CAL["thorax"], "s": CAL["sheen"], "L": CAL["leg"]}
BCOLS = {"E": BR["egg"], "e": BR["egg_shade"], "G": BR["larva"], "g": BR["larva_shade"],
         "k": BR["gut"], "C": BR["cocoon"], "c": BR["cocoon_shade"], "M": BR["meconium"]}
CASE = {"C": SP["case"]["case"], "c": SP["case"]["case_shade"]}
edit, seq, at, tunnel, box = A.edit, A.seq, A.at, A.tunnel, A.box
QBASE = S.parse(S.QUEEN_SIDE_FINE_TEXT[0])


def q(grid, flip=False):
    return S.to_surface(S.flip_x(grid) if flip else grid, QCOLS)


def w(grid, flip=False):
    return A.surf(grid, flip)


# Queen laying: the gaster tip (cols 0 to 3) dips a row and the gaster draws in, twice.
Q_DIP = edit(QBASE, shift=(range(1, 7), range(0, 4), 1, 0))
Q_SQZ = edit(QBASE, clear=((6, 2), (6, 5), (5, 1)), put=((2, 0, "Q"),))
# Queen cleaning: front leg (r5 c14, r6 c15, r7 c16) up before the head, antenna drawn down.
Q_ANT = ((0, 20), (1, 19))
Q_C1 = edit(QBASE, clear=Q_ANT + ((6, 15), (7, 16)),
            put=((5, 15, "L"), (5, 16, "L"), (5, 17, "L"), (5, 18, "L"), (1, 20, "L"), (2, 19, "L")))
Q_C2 = edit(QBASE, clear=Q_ANT + ((6, 15), (7, 16)),
            put=((5, 15, "L"), (5, 16, "L"), (4, 19, "L"), (0, 21, "L"), (1, 21, "L")))
Q_DIPHEAD = edit(Q_C1, shift=(range(0, 5), range(16, 22), 1, 0))

LAY = seq((QBASE, 14), (Q_SQZ, 4), (Q_DIP, 5), (Q_SQZ, 4), (Q_DIP, 6), (QBASE, 27))
QCLEAN = seq((QBASE, 12), (Q_C1, 3), (Q_C2, 3), (Q_C1, 3), (Q_C2, 3), (Q_DIPHEAD, 5), (Q_C1, 3),
             (Q_C2, 3), (QBASE, 25))
TEND = seq((A.BASE, 6), (A.G_DOWN, 4), (A.BASE, 3), (A.G_DOWN, 4), (A.BASE, 3), (A.G_DOWN, 4),
           (A.BASE, 36))

# Larva wriggle (block 8): the head end lifts a row. Cocoon twitch: a 1 px nudge.
LARVA = [["."] * 7] + S.parse(S.LARVA_FINE_TEXT[2])
L_UP = edit(LARVA, shift=(range(1, 5), range(4, 7), -1, 0))
L_SIDE = edit(LARVA, shift=(range(1, 5), range(5, 7), -1, 0))
WRIGGLE = seq((LARVA, 20), (L_UP, 3), (L_SIDE, 3), (L_UP, 3), (LARVA, 6), (L_UP, 3), (LARVA, 22))
COC = S.parse(S.COCOON_FINE_TEXT0)
TWITCH = [0] * 40 + [1, 1, 0, 0, -1, 0] + [0] * 14     # x offset per frame


def emerge_frame(i, t, x0, floor):
    """A callow leaving its cocoon at cocoon left x0 on floor row `floor`: the nurse tears
    the far end, the callow's head shows, it pulls out a little at a time, the empty case
    stays. 90 frames (6 s)."""
    k = i % 90
    coc = S.to_surface(COC, BCOLS)
    case = S.to_surface(S.parse(S.CASE_FINE_TEXT), CASE)
    # Legs kick while it pulls itself out (the walk frames, fast), then settle once it stands.
    kicking = 20 <= k < 70
    legs = A.WALK2 if kicking and (k // 2) % 2 else A.BASE
    callow = S.to_surface(legs, CCOLS)
    ctop = floor - 4
    # Stage: 0 to 19 tearing, 20 to 59 coming out (0 to 14 px), 60 on out, standing.
    out = 0 if k < 20 else min(14, (k - 20) // 3 + 1)
    nurse_x = x0 + 9 + out                           # head at the open end; backs off as it comes out
    if out < 14:
        if out == 0:
            t.blit(coc, (x0, ctop))
        else:
            t.blit(case, (x0, ctop))
            part = callow.subsurface((14 - out, 0, out, 7))
            t.blit(part, (x0 + 9, floor - 7))
    else:
        t.blit(case, (x0, ctop))
        if kicking:
            g = legs                                       # still finding its feet
        else:
            g = A.BASE if (k // 6) % 2 else A.A_UP         # the callow stands, antenna moving
        t.blit(S.to_surface(g, CCOLS), (x0 + 9, floor - 7))
    tearing = k < 20 or (20 <= k < 56 and (k // 3) % 2 == 0)
    t.blit(w(A.G_DOWN if tearing and (k // 2) % 2 == 0 else A.BASE, True), (nurse_x, floor - 7))


def frame(i):
    z = 9
    panels = []
    t = tunnel(32, 12)
    fl = 10
    t.blit(q(at(LAY, i)), (6, fl - 8))
    k = i % len(LAY)
    if k >= 31:
        t.blit(S.to_surface(S.parse(S.EGG_FINE_TEXT), BCOLS), (3, fl - 2))
    panels.append(box("Queen laying", "gaster draws in twice, an egg", t, z))
    t = tunnel(32, 12)
    t.blit(q(at(QCLEAN, i)), (4, fl - 8))
    panels.append(box("Queen cleaning", "front leg over antenna, head dip", t, z))
    t = tunnel(50, 12)
    t.blit(w(at(TEND, i)), (1, fl - 7))
    t.blit(q(QBASE), (13, fl - 8))
    t.blit(w(at(TEND, i + 20), True), (35, fl - 7))
    panels.append(box("Tenders grooming her", "one at her gaster, one at her head", t, z))
    row2 = []
    t = tunnel(48, 12)
    emerge_frame(i, t, 4, fl)
    row2.append(box("A callow comes out", "nurse tears the silk, legs kick, it pulls free", t, z))
    t = tunnel(32, 12)
    t.blit(S.to_surface(at(WRIGGLE, i), BCOLS), (4, fl - 5))
    t.blit(S.to_surface(LARVA, BCOLS), (12, fl - 5))
    t.blit(S.to_surface(COC, BCOLS), (20 + at(TWITCH, i), fl - 4))
    row2.append(box("Brood life (phase 11 block 8)", "larva wriggles, cocoon twitches", t, z))
    # The queen's chamber at zoom 4, as on the screen.
    ch = tunnel(150, 14)
    f2 = 12
    ch.blit(w(at(TEND, i + 7)), (8, f2 - 7))
    ch.blit(q(at(LAY, i + 30)), (20, f2 - 8))
    ch.blit(w(at(TEND, i + 41), True), (42, f2 - 7))
    for j, bx in enumerate((60, 66, 71)):
        ch.blit(S.to_surface(at(WRIGGLE, i + 17 * j), BCOLS), (bx, f2 - 5))
    emerge_frame(i, ch, 92, f2)
    ch.blit(S.to_surface(COC, BCOLS), (80 + at(TWITCH, i + 25), f2 - 4))
    big = box("The queen's chamber at zoom 4, as on the screen", "all of it at once, out of step", ch, 4)
    gap = 12
    rows = [panels, row2, [big]]
    width = max(sum(p.get_width() for p in r) + gap * (len(r) + 1) for r in rows)
    height = 46 + sum(max(p.get_height() for p in r) + gap for r in rows)
    s = pygame.Surface((width, height))
    s.fill((14, 15, 18))
    s.blit(pygame.font.Font(None, 34).render("Phase 12 block 2: queen and brood", True, (216, 220, 228)),
           (gap, 12))
    y = 46
    for r in rows:
        x = gap
        for p in r:
            s.blit(p, (x, y))
            x += p.get_width() + gap
        y += max(p.get_height() for p in r) + gap
    return s


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    imgs = []
    for i in range(180):
        s = frame(i)
        imgs.append(Image.frombytes("RGB", s.get_size(), pygame.image.tostring(s, "RGB")))
    path = os.path.join(out_dir, "phase-12-block-2.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // A.FPS, loop=0)
    pygame.image.save(frame(44), os.path.join(out_dir, "phase-12-block-2-still.png"))
    print("wrote", path, imgs[0].size)


if __name__ == "__main__":
    main()
