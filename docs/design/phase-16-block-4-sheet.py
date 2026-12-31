"""Moving look sheet for phase 16 block 4: a beetle digs into the nest, the brood goes deeper.

One scripted scene drawn with three beetles: it walks up, digs a burrow, breaks into a room, eats
a cocoon, is bitten, backs off through its burrow, and the ants pack the burrow. `Track` and
`body_at` are the prototype of the build (modules/antfarm/intruder.py): the beetle's head moves
along one line (grass, burrow, room floor) and the body lies between two points of it. Headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-16-block-4-sheet.py [out_dir]
Writes phase-16-block-4.gif (10 fps) and phase-16-block-4-still.png.
"""
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("raid", os.path.join(HERE, "phase-16-block-2-sheet.py"))
Q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
A, P, S, pygame, Image = Q.A, Q.P, Q.S, Q.pygame, Q.Image

FPS, FRAMES, PW, PH, G = 10, 210, 250, 112, 22     # G: the grass row, frame px
OUT = (1, 2, 3)

# Bodies facing east, one letter per frame px. Legs are drawn by code (two frames).
TEXT = {
    "A": """
..........vvvvvvvvvv................
......vvvvssssssssssvvv.............
...vvvbbssbbbbbbbbbbbbbvv.vvvv......
.vvbbbbbbbbbbbbbbbbbbbbbbvbbssv.hhh.
vbbbbbbbbbbbbbbbbbbbbbbbbvbbbbbhhhhj
vbbbbbbbbbbbbbbbbbbbbbbbbvbbbbbhhhh.
.vvbbbbbbbbbbbbbbbbbbbbvv.vbbbv.hhhj
...uuuuuuuuuuuuuuuuuuuu....uuu......
""",
    "B": """
..bb....................................
.bbbb...................................
.bbbbbb.................................
..bbsbbbb.........sssss..ssss...........
....bbbsbbbbbbbbbbrrrrrrbbbbbb.hhhh.....
......bbbbbbbbbbbbrrrrrrbbbbbbhhhhhjj...
........uuuuuuuuuuuuuuuuuuuuu..hhhhj....
""",
}
COLS = {
    "A": {"b": "#1b1a22", "s": "#4b4a66", "v": "#54407c", "h": "#15141a", "j": "#7a4a2a",
          "u": "#0e0d12", "leg": "#2a2530"},
    "B": {"b": "#221c18", "s": "#4e443a", "r": "#7a3a22", "h": "#1a1512", "j": "#8a5a30",
          "u": "#120f0d", "leg": "#3a2a20"},
}
HIPS = {"A": (13, 21, 29), "B": (18, 23, 28), "C": (10, 18, 25)}
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))      # noqa: E731


def beetle(look, step):
    """The upright sprite on a square pad, its middle at the pad's middle."""
    pad = pygame.Surface((64, 64), pygame.SRCALPHA)
    if look == "C":
        s = S.creature_sprite("beetle", 1.0, False, False, "walk" if step else "base")
        s = pygame.transform.scale(s, (36, 12))
        pad.blit(s, (14, 27))
        return pad
    rows = TEXT[look].strip("\n").split("\n")
    w, h = max(map(len, rows)), len(rows)
    x0, y0 = 32 - w // 2, 32 - h // 2 - 1
    leg = rgb(COLS[look]["leg"])
    for n, hx in enumerate(HIPS[look]):
        for side in (0, 1):                 # near and far legs, a tripod at a time
            sw = 3 if (n + side + step) % 2 else -3
            lean = (n - 1) * 3
            hip = (x0 + hx + side, y0 + h - 2)
            knee = (hip[0] + lean + sw // 2, hip[1] - 1 + side)
            pygame.draw.line(pad, leg, hip, knee)
            pygame.draw.line(pad, leg, knee, (knee[0] + lean // 3 + sw // 2, y0 + h + 3))
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != ".":
                pad.set_at((x0 + i, y0 + j), rgb(COLS[look][c]))
    hx = x0 + w - 3
    for i in range(6):                      # antenna
        pad.set_at((hx + i - 1, y0 + 2 - (i + step) // 3), leg)
    return pad


class Track:
    """One line in frame px; negative s runs along the grass before the first point."""

    def __init__(self, pts):
        self.pts, self.at = pts, [0.0]
        for a, b in zip(pts, pts[1:]):
            self.at.append(self.at[-1] + math.dist(a, b))
        self.end = self.at[-1]

    def point(self, s):
        if s <= 0:
            return self.pts[0][0] + s, self.pts[0][1]
        for i in range(1, len(self.pts)):
            if s <= self.at[i]:
                f = (s - self.at[i - 1]) / (self.at[i] - self.at[i - 1])
                a, b = self.pts[i - 1], self.pts[i]
                return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        return self.pts[-1]


LEN = 30.0
FLOOR = 92
TRACK = Track([(70, G - 7), (84, G - 2), (122, 62), (140, FLOOR - 7), (205, FLOOR - 7)])
ROOM = pygame.Rect(118, 66, 112, FLOOR - 66)
T_DIG, T_IN, T_EAT, T_FLEE, T_OUT, T_PACK = 2.5, 8.0, 9.5, 13.5, 16.0, 16.5


def head_s(t):
    """(s of the head end, facing) through the scene."""
    dig, brk, far = 14.0, 84.0, 140.0
    if t < T_DIG:
        return -60 + (60 + dig) * t / T_DIG, 1
    if t < T_IN:
        return dig + (brk - dig) * (t - T_DIG) / (T_IN - T_DIG), 1
    if t < T_EAT:
        return brk + (far - brk) * (t - T_IN) / (T_EAT - T_IN), 1
    if t < T_FLEE:
        return far + 3 * math.sin(3 * t), 1
    return far - (far + 110) * (t - T_FLEE) / (T_OUT - T_FLEE), -1


def body_at(s):
    a, b = TRACK.point(s), TRACK.point(s - LEN)
    return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(b[1] - a[1], a[0] - b[0]))


def soil():
    s = pygame.Surface((PW, PH))
    s.fill(P.W_["sky"] if isinstance(P.W_["sky"][0], int) else P.W_["sky"][0])
    tone = P.W_["topsoil"]
    for y in range(G, PH, 2):
        for x in range(0, PW, 2):
            s.fill(tone[((x // 2) * 7 + (y // 2) * 13) % len(tone)], (x, y, 2, 2))
    for x in range(0, PW, 2):
        s.fill(P.W_["grass"][(x // 2) % 2], (x, G, 2, 2))
    return s


SOIL = soil()
HOLE = tuple(P.W_["tunnel"]) if isinstance(P.W_["tunnel"][0], int) else tuple(P.W_["tunnel"][0])
SPOIL = tuple(min(255, c + 22) for c in P.W_["topsoil"][0])


def disc(s, x, y, colour):
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx + dy * dy <= 10:
                px, py = int(x // 2 + dx) * 2, int(y // 2 + dy) * 2
                if py >= G and not ROOM.collidepoint(px, py):
                    s.fill(colour, (px, py, 2, 2))


def ground(t):
    """Soil, room, burrow and heap at time t (the same for every look)."""
    s = SOIL.copy()
    pygame.draw.rect(s, HOLE, ROOM, border_radius=8)
    pygame.draw.rect(s, HOLE, (218, 78, 32, 14))            # the way to the deeper rooms
    pygame.draw.rect(s, HOLE, (236, 78, 8, PH - 78))
    hs, _ = head_s(t)
    dug = 0.0 if t < T_DIG else min(96.0, (hs if t < T_IN else 96.0))
    pack = 0.0 if t < T_PACK else min(1.0, (t - T_PACK) / 4.0)
    q = 8.0
    while q < dug:
        x, y = TRACK.point(q)
        disc(s, x, y, HOLE)
        q += 1.0
    q = 8.0
    while pack and q < 8 + 88 * pack:       # packed from the grass down
        x, y = TRACK.point(q)
        disc(s, x, y, SPOIL)
        q += 1.0
    if pack:
        for x in range(76, 96, 2):
            s.fill(P.W_["grass"][(x // 2) % 2], (x, G, 2, 2))
    for k in range(int(min(12, max(0.0, t - T_DIG) * 3))):  # a little heap beside the hole
        s.fill(SPOIL, (56 + 2 * (k % 6), G - 2 - 2 * (k // 6), 2, 2))
    return s


def scene(look, i, back):
    t = i / FPS
    s = back.copy()
    hs, face = head_s(t)
    gone = 1 if t > T_EAT + 1.2 else 0
    away = 0 if t < 5.0 else int((t - 5.0) / 0.7)
    cocoons = max(0, 8 - away - gone)
    for k in range(cocoons):
        pygame.draw.ellipse(s, (214, 200, 160), (168 + 7 * (k % 4) + 3 * (k // 4), FLOOR - 4 - 4 * (k // 4), 8, 4))
    ants = []
    for n in range(4):                      # carriers: off with a cocoon, back for the next
        u = (t - 5.0) / 2.8 + n / 4
        if t < 5.0:
            ants.append((172 + 12 * n, FLOOR, 1 if n % 2 else -1, False, None))
        elif t < 11.0:
            u %= 1.0
            go = u < 0.5
            ants.append((186 + 72 * (2 * u if go else 2 - 2 * u), FLOOR, 1 if go else -1, True, go))
    bx, by, ang = body_at(hs)
    if 8.4 < t < 15.0:
        for n, off in enumerate((24, -14, 30, 6, -4)):
            come = max(0.0, 9.6 + 0.5 * n - t)
            if t < T_FLEE:
                ax = bx + off + (26 if off > 0 else -10) * come
            else:
                ax = bx + off * 0.4 + 30 * (t - T_FLEE)
            if 126 < ax < 250:
                ants.append((ax, FLOOR if n % 5 < 3 else FLOOR - 9, -1 if ax > bx else 1, come > 0, None))
    if t > T_PACK:
        pack = min(1.0, (t - T_PACK) / 4.0)
        for n in range(3):
            x, y = TRACK.point(min(118, 26 + 88 * pack + 9 * n))
            ants.append((x, min(FLOOR, y + 7), -1, True, None))
    step = int(t * 6) % 2 if t < T_EAT or t > T_FLEE else int(t * 2) % 2
    if -40 < bx < PW + 40:
        g = beetle(look, step)
        # nose first: turned round on the way out, never upside down
        g = pygame.transform.rotate(g if face > 0 else pygame.transform.flip(g, True, False),
                                    round(ang / 15) * 15)
        s.blit(g, (round(bx) - g.get_width() // 2, round(by) - g.get_height() // 2 + 2))
    for n, (ax, ay, d, walk, load) in enumerate(ants):
        g = (A.BASE if (i + n) % 2 else A.WALK2) if walk else \
            (A.G_DOWN if (i + 2 * n) % 6 < 3 else A.BASE)
        s.blit(A.surf(g, d < 0), (round(ax) - 7, round(ay) - 7))
        if load:
            pygame.draw.ellipse(s, (214, 200, 160), (round(ax) + 6 * d - 4, round(ay) - 8, 8, 4))
    return s


TITLES = (("A", "A: ground beetle (built)", "stout, violet edge, strong jaws"),
          ("B", "B: rove beetle", "slender, short wing cases, tail held up"),
          ("C", "C: the small beetle that passes by today", "only made longer"))


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    imgs, stills = [], []
    for i in range(FRAMES):
        back = ground(i / FPS)
        ps = [A.box(a, b, scene(n, i, back), 3) for n, a, b in TITLES]
        out = pygame.Surface((ps[0].get_width() + 24, 46 + sum(p.get_height() + 12 for p in ps)))
        out.fill((14, 15, 18))
        out.blit(pygame.font.Font(None, 30).render(
            "Phase 16 block 4: a beetle digs in (zoom 3)", True, (216, 220, 228)), (12, 12))
        y = 46
        for p in ps:
            out.blit(p, (12, y))
            y += p.get_height() + 12
        if i in (52, 112, 185):
            stills.append(out.copy())
        im = Image.frombytes("RGB", out.get_size(), pygame.image.tostring(out, "RGB"))
        imgs.append(im.quantize(48))
    w, h = stills[0].get_size()
    sheet = pygame.Surface((w * 3, h))
    for j, s in enumerate(stills):
        sheet.blit(s, (j * w, 0))
    pygame.image.save(sheet, os.path.join(out_dir, "phase-16-block-4-still.png"))
    path = os.path.join(out_dir, "phase-16-block-4.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // FPS, loop=0)
    print("wrote", path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
