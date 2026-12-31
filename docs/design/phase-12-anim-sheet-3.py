"""Moving look sheet for phase 12 block 3: surface creatures and aphids.

Walking legs for the four creatures (today they glide with still legs), an idle move each
(springtail antenna twitch and crouch before a hop, woodlouse antennae, ladybird lifting its
wing cases, beetle antennae sweeping), and aphids shifting on their stem while an ant strokes
one for a honeydew drop. Built from the game's creature grids (sprites.CREATURE_TEXT) by small
pixel edits, scaled like the game (CREATURE_WIDTHS), in the game's palette; writes an animated
GIF (15 fps) and a still, headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-12-anim-sheet-3.py [out_dir]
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

from modules.antfarm import config as C  # noqa: E402

S, palette = A.S, A.palette
W_ = palette.WORLD
edit, seq, at = A.edit, A.seq, A.at
CT = S.CREATURE_TEXT
PAL = {k: dict(v) for k, v in palette.CREATURE.items()}
PAL["ladybird"]["v"] = (206, 210, 220)       # the thin flying wing under the cases


def grid(kind, pad_top=0):
    g = S.parse(CT[kind])
    return [["."] * len(g[0]) for _ in range(pad_top)] + g


def spr(kind, g, left=False):
    if left:
        g = S.flip_x(g)
    s = S.to_surface(g, PAL[kind])
    w = C.CREATURE_WIDTHS[kind]
    return pygame.transform.scale(s, (w, max(1, round(s.get_height() * w / s.get_width()))))


def legs(g, row_cells):
    """g with the leg pixels ('l') of the given rows replaced by the given columns."""
    rows = {r for r, _ in row_cells}
    out = edit(g, clear=[(r, c) for r in rows for c in range(len(g[0])) if g[r][c] == "l"])
    return edit(out, put=[(r, c, "l") for r, c in row_cells])


# Springtail (7 x 4): legs row 3 at 1, 3, 5.
SP0 = grid("springtail", 1)
SP1 = legs(SP0, ((4, 2), (4, 4), (4, 6)))
SP_ANT = edit(SP0, put=((0, 6, "a"),))
SP_CROUCH = edit(SP0, clear=[(4, c) for c in range(7)], shift=(range(0, 4), range(0, 7), 1, 0))
SP_WALK = seq((SP0, 2), (SP1, 2))
SP_IDLE = seq((SP0, 10), (SP_ANT, 2), (SP0, 3), (SP_ANT, 2), (SP0, 12), (SP_CROUCH, 6), (SP0, 25))

# Woodlouse (19 x 5): legs row 4 at even columns; antennae (2, 17), (3, 18).
WL0 = grid("woodlouse", 1)
WL1 = legs(WL0, [(5, c) for c in range(3, 18, 2)])
WL_UP = edit(WL0, clear=((3, 17), (4, 18)), put=((2, 17, "a"), (3, 18, "a")))
WL_WALK = seq((WL0, 3), (WL1, 3))
WL_IDLE = seq((WL0, 14), (WL_UP, 6), (WL0, 6), (WL_UP, 4), (WL0, 30))

# Ladybird (12 x 6): legs row 5 at 3, 5, 8; the red cases rows 0 to 4, cols 1 to 8.
LB0 = grid("ladybird", 2)
LB1 = legs(LB0, ((7, 4), (7, 6), (7, 9)))
# Lifting the cases: the rear half of the shell tips up a row, the pale wing tip shows behind.
LB_LIFT = edit(LB0, shift=(range(3, 7), range(1, 4), -1, 0))
LB_LIFT = edit(LB_LIFT, put=((5, 0, "v"), (6, 0, "v")))
LB_OPEN = edit(LB0, shift=(range(3, 7), range(1, 4), -2, 0))
LB_OPEN = edit(LB_OPEN, put=((4, 0, "v"), (5, 0, "v"), (6, 0, "v"), (5, 1, "v"), (6, 1, "v")))
LB_WALK = seq((LB0, 2), (LB1, 2))
LB_IDLE = seq((LB0, 16), (LB_LIFT, 3), (LB_OPEN, 4), (LB_LIFT, 3), (LB0, 14), (LB_LIFT, 2),
              (LB0, 18))

# Ground beetle (24 x 7): legs rows 5 and 6; antenna at (3, 23).
BT0 = grid("beetle", 1)
BT1 = legs(BT0, ((6, 5), (6, 8), (6, 12), (6, 16), (6, 19), (7, 4), (7, 8), (7, 11), (7, 15), (7, 18)))
BT_UP = edit(BT0, clear=((4, 23),), put=((3, 23, "a"), (2, 23, "a")))
BT_DN = edit(BT0, clear=((4, 23),), put=((5, 23, "a"),))
BT_WALK = seq((BT0, 2), (BT1, 2))
BT_IDLE = seq((BT0, 8), (BT_UP, 4), (BT0, 3), (BT_DN, 4), (BT0, 3), (BT_UP, 4), (BT0, 34))


def ground(w, h, gy):
    s = pygame.Surface((w, h))
    s.fill(W_["sky"])
    for x in range(w):
        s.fill(W_["grass"][x % 2], (x, gy, 1, 2))
        for y in range(gy + 2, h):
            sh = W_["topsoil"]
            s.set_at((x, y), sh[(x * 7 + y * 13) % len(sh)])
    return s


def blit_feet(s, sp, x, gy, lift=0):
    s.blit(sp, (x, gy - sp.get_height() - lift))


def aphid_panel(i):
    """A grass stem with five aphids; one shifts a pixel now and then; an ant strokes one
    with its antenna and a honeydew drop shows."""
    gy = 34
    s = ground(44, 40, gy)
    green = W_["blade"][2] if isinstance(W_["blade"], (list, tuple)) else W_["blade"]
    for y in range(6, gy):
        s.set_at((22, y), green)
        s.set_at((23, y), green)
    aph = W_["aphid"]
    spots = [(21, 12), (25, 15), (21, 18), (25, 21), (21, 25)]
    k = i % 60
    for j, (x, y) in enumerate(spots):
        dy = 0
        if j == 1 and 10 <= k < 30:
            dy = -1
        if j == 3 and 35 <= k < 50:
            dy = 1
        if j == 4 and (k // 4) % 6 == 0:
            x += -1 if j % 2 == 0 else 1          # a leg shift reads as a 1 px sideways nudge
        y += dy
        s.fill(aph[0], (x - 1, y, 3, 1))
        s.fill(aph[0], (x, y - 1, 1, 3))
        s.set_at((x, y - 1), aph[1])
    # The ant on the ground strokes the lowest aphid; a drop forms.
    ant = A.A_FWD if (k // 3) % 2 else A.A_UP
    s.blit(A.surf(ant), (6, gy - 7))
    if 30 <= k < 54:
        s.fill(W_["honeydew"], (19, 27, 2, 2))
    return s


def frame(i):
    z = 6
    panels = []
    gy = 18
    for kind, walk, idle, title, sub in (
            ("springtail", SP_WALK, SP_IDLE, "Springtail", "walks, antenna twitch, crouch before a hop"),
            ("woodlouse", WL_WALK, WL_IDLE, "Woodlouse", "leg ripple, antennae feeling ahead"),
            ("ladybird", LB_WALK, LB_IDLE, "Ladybird", "walks, lifts its wing cases"),
            ("beetle", BT_WALK, BT_IDLE, "Ground beetle", "walks, antennae sweep")):
        w = max(70, C.CREATURE_WIDTHS[kind] * 2 + 20)
        s = ground(w, 24, gy)
        speed = {"springtail": 0.5, "woodlouse": 0.25, "ladybird": 0.35, "beetle": 0.9}[kind]
        x = int(i * speed) % (w // 2 + 10) - 10
        blit_feet(s, spr(kind, at(walk, i)), x, gy)
        sp = spr(kind, at(idle, i), left=True)
        blit_feet(s, sp, w - sp.get_width() - 4, gy)
        panels.append(A.box(title, sub, s, z))
    ap = A.box("Aphids", "shift; a drop when stroked", aphid_panel(i), z)
    gap = 12
    rows = [panels[:2], panels[2:], [ap]]
    width = max(sum(p.get_width() for p in r) + gap * (len(r) + 1) for r in rows)
    height = 46 + sum(max(p.get_height() for p in r) + gap for r in rows)
    out = pygame.Surface((width, height))
    out.fill((14, 15, 18))
    out.blit(pygame.font.Font(None, 34).render(
        "Phase 12 block 3: surface creatures and aphids (left walking, right idle)", True, (216, 220, 228)),
        (gap, 12))
    y = 46
    for r in rows:
        x = gap
        for p in r:
            out.blit(p, (x, y))
            x += p.get_width() + gap
        y += max(p.get_height() for p in r) + gap
    return out


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    imgs = []
    for i in range(180):
        s = frame(i)
        imgs.append(Image.frombytes("RGB", s.get_size(), pygame.image.tostring(s, "RGB")))
    path = os.path.join(out_dir, "phase-12-block-3.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // A.FPS, loop=0)
    pygame.image.save(frame(22), os.path.join(out_dir, "phase-12-block-3-still.png"))
    print("wrote", path, imgs[0].size)


if __name__ == "__main__":
    main()
