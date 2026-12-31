"""Moving look sheet for phase 16 block 1: a hunting spider with jointed legs.

Three looks side by side, all on the same gait: each foot stays planted on the ground while the
body moves on, then lifts and steps ahead; two groups of four legs take turns; the knee is worked
out from hip and foot. `Gait`, `knee`, `footing` and LOOKS are the prototype of the build
(modules/antfarm/gait.py). The worker ant is the game's sprite, for scale. Headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-16-spider-sheet.py [out_dir]
Writes phase-16-spider.gif (15 fps) and phase-16-spider-still.png.
"""
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("anim1", os.path.join(HERE, "phase-12-anim-sheet.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

S, W_ = A.S, A.palette.WORLD
FPS = 15

# Body grids face east, one letter per frame px.
WOLF = """
...bbbbb..............
.bbbtbtbbb............
bbtbbbbbtbb...hhhhh...
bbbbtbtbbbbb.hhsssshh.
bbtbbbbbtbbbhhhhhhhhek
.bbbbbbbbbb.hhsssshhhh
..uuuuuuuu...uuuuuuup.
....uuuu...........pp.
"""
JUMPER = """
...bbbb..........
.bbwwwwbb..hhhhh.
bbbbbbbbbbhhhhhhk
bbwwbbwwbbhhhhhek
bbbbbbbbbbhwwwhhk
.bbbbbbbb.hhhhhpp
..uuuuuu...uuuupp
"""
SLIM = """
...bbbbb..........
.bbsbbbbbb..hhhh..
bbsbbbbbbbbhhshhhk
bbbbbbbbbbbhhhhhhh
.bbbbbbbbb..uuuupp
...uuuuu..........
"""


def parse(text):
    """Rows of letters without spaces, padded to one width."""
    rows = text.strip("\n").splitlines()
    w = max(map(len, rows))
    return [list(r.ljust(w, ".")) for r in rows]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# hips: x from the body centre, front to back; feet: where each foot rests, from the centre.
# thigh and shin in frame px; ride: hip height over the ground; step: body travel per swing.
LOOKS = {
    "wolf": {"title": "A: wolf spider (built)", "sub": "brown, banded, long strong legs",
             "grid": WOLF, "hip_row": 5, "centre": 12,
             "cols": {"b": rgb("#6b5138"), "t": rgb("#3a2a1c"), "h": rgb("#5a4330"),
                      "s": rgb("#a08660"), "u": rgb("#46331f"), "k": rgb("#0c0a08"),
                      "e": rgb("#d8d2b8"), "p": rgb("#7a5e40")},
             "leg": rgb("#6e5238"), "joint": rgb("#3f2d1e"), "far": rgb("#3b2c1f"),
             "hips": (6, 4, 1, -1), "feet": (21, 11, -8, -17), "thigh": 13, "shin": 16,
             "ride": 6, "step": 9.0, "lift": 5.0},
    "jumper": {"title": "B: jumping spider", "sub": "stout, short legs, big eyes",
               "grid": JUMPER, "hip_row": 5, "centre": 11,
               "cols": {"b": rgb("#26241f"), "w": rgb("#d9d2c0"), "h": rgb("#1e1c19"),
                        "u": rgb("#15130f"), "k": rgb("#070707"), "e": rgb("#7fc8b0"),
                        "p": rgb("#c9c1ac")},
               "leg": rgb("#3a352c"), "joint": rgb("#b8b09a"), "far": rgb("#1d1a15"),
               "hips": (4, 2, 0, -2), "feet": (11, 6, -5, -10), "thigh": 7, "shin": 9,
               "ride": 5, "step": 5.0, "lift": 3.0},
    "slim": {"title": "C: ant hunter (Zodarion)", "sub": "small, dark, glossy, thin legs",
             "grid": SLIM, "hip_row": 4, "centre": 12,
             "cols": {"b": rgb("#2a1d1c"), "s": rgb("#7c5c58"), "h": rgb("#5b2f22"),
                      "u": rgb("#1a1211"), "k": rgb("#080606"), "p": rgb("#8a5a3c")},
             "leg": rgb("#96683f"), "joint": rgb("#5e3d26"), "far": rgb("#53371f"),
             "hips": (4, 2, 0, -2), "feet": (15, 8, -6, -13), "thigh": 10, "shin": 12,
             "ride": 6, "step": 7.0, "lift": 4.0},
}


def knee(hx, hy, fx, fy, a, b):
    """The joint of a two-part leg (parts a, b long) from hip to foot, bent upwards."""
    dx, dy = fx - hx, fy - hy
    d = math.hypot(dx, dy) or 0.01
    ux, uy = dx / d, dy / d
    d = max(abs(a - b) + 0.01, min(a + b - 0.01, d))
    along = (a * a - b * b + d * d) / (2 * d)
    up = math.sqrt(max(0.0, a * a - along * along))
    side = -1 if ux >= 0 else 1             # the side that points up (y grows downwards)
    return hx + ux * along - uy * up * side, hy + uy * along + ux * up * side


def footing(ground, x, reach=8):
    """(x, y) of the firm ground nearest to x; ground(x) is None over a hole."""
    for d in range(reach + 1):
        for s in (1, -1):
            y = ground(x + s * d)
            if y is not None:
                return x + s * d, y
    return None


class Gait:
    """Feet of an eight-legged walker. Legs 0 to 3 are the near side front to back, 4 to 7 the
    far side. Group 0: near 1 and 3, far 2 and 4; group 1 the rest."""

    def __init__(self, look, ground, x, direction):
        self.k, self.ground = look, ground
        self.reset(x, direction)

    def group(self, i):
        return (i % 4 + i // 4) % 2

    def rest(self, i):
        return self.x + self.dir * (self.k["feet"][i % 4] + (2 if i > 3 else 0))

    def reset(self, x, direction):
        self.x, self.dir = float(x), direction
        self.feet = []
        for i in range(8):
            off = self.k["step"] * (0.5 if self.group(i) else -0.5) * direction
            fx = self.rest(i) + off
            self.feet.append(footing(self.ground, fx) or (fx, self.ground_near()))
        self.swing = [None] * 8            # (from, to, progress)
        self.last = 0
        self.y = self.level()
        self.tilt = 0.0

    def ground_near(self):
        got = footing(self.ground, self.x, 40)
        return got[1] if got else 0.0

    def level(self):
        return sum(f[1] for f in self.feet) / 8.0

    def need(self, g):
        """How far (px) the worst foot of group g is from where it would stand now."""
        far = 0.0
        for i in range(8):
            if self.group(i) == g:
                to = footing(self.ground, self.rest(i))
                if to is not None:
                    far = max(far, abs(to[0] - self.feet[i][0]))
        return far

    def lift(self, g, lead):
        """Start the group's step, front legs a moment after the rear ones."""
        for i in range(8):
            if self.group(i) == g:
                to = self.spot(i, lead)
                if to is not None:
                    self.swing[i] = (self.feet[i], to, -0.06 * (3 - i % 4))

    def spot(self, i, lead):
        """Firm ground ahead of leg i's rest place that the leg can reach from where the body
        will be when the foot comes down; nearer the hip while it is out of reach."""
        k = self.k
        ahead = lead / 1.5
        hip = self.x + self.dir * k["hips"][i % 4] + ahead
        want = self.rest(i) + lead
        for _ in range(6):
            to = footing(self.ground, want)
            if to is None:
                return None
            if math.hypot(to[0] - hip, to[1] - (self.y - k["ride"])) <= 0.9 * (k["thigh"] + k["shin"]):
                break
            want += (hip - want) * 0.2
        return to

    def step(self, x, direction, dt):
        """Move the body to x (frame px) in dt real seconds."""
        k = self.k
        moved, self.x, self.dir = abs(x - self.x), float(x), direction
        busy = False
        for i, s in enumerate(self.swing):
            if s is None:
                continue
            a, b, p = s
            p += max(moved / k["step"], dt / 0.3)
            if p >= 1.0:
                self.feet[i], self.swing[i] = b, None
                continue
            busy = True
            self.swing[i] = (a, b, p)
            q = max(0.0, p)
            self.feet[i] = (a[0] + (b[0] - a[0]) * q,
                            a[1] + (b[1] - a[1]) * q - k["lift"] * math.sin(math.pi * q))
        if not busy:
            for g in (1 - self.last, self.last):       # the group that waited longest first
                if self.need(g) > k["step"] * 0.45:
                    self.last = g
                    self.lift(g, direction * k["step"] * 1.5 if moved > 0 else 0.0)
                    break
        ease = min(1.0, dt / 0.12)
        planted = [f for f, s in zip(self.feet, self.swing) if s is None] or self.feet
        self.y += (sum(f[1] for f in planted) / len(planted) - self.y) * ease
        lo = footing(self.ground, self.x - k["feet"][0] * 0.6)
        hi = footing(self.ground, self.x + k["feet"][0] * 0.6)
        if lo and hi and hi[0] > lo[0]:
            t = math.degrees(math.atan2(lo[1] - hi[1], hi[0] - lo[0]))
            self.tilt += (max(-30.0, min(30.0, t)) - self.tilt) * ease


def draw_spider(out, g, ox=0, oy=0):
    k = g.k
    bx, by = g.x - ox, g.y - k["ride"] - oy
    slope = math.tan(math.radians(g.tilt))

    def leg(i, col, joint):
        hx = bx + g.dir * k["hips"][i % 4]
        hy = by - (hx - bx) * slope
        fx, fy = g.feet[i][0] - ox, g.feet[i][1] - oy
        kx, ky = knee(hx, hy, fx, fy, k["thigh"], k["shin"])
        h, n, f = ((round(px), round(py)) for px, py in ((hx, hy), (kx, ky), (fx, fy - 1)))
        pygame.draw.line(out, col, h, n, 2 if i < 4 and k["thigh"] > 10 else 1)
        pygame.draw.line(out, col, n, f)
        out.set_at(n, joint)
    for i in range(4, 8):
        leg(i, k["far"], k["far"])
    grid = parse(k["grid"])
    body = S.to_surface(S.flip_x(grid) if g.dir < 0 else grid, k["cols"])
    cx = k["centre"] if g.dir > 0 else body.get_width() - 1 - k["centre"]
    t = round(g.tilt / 7.5) * 7.5
    if t:                                  # turn round the hip point
        pad = pygame.Surface((64, 64), pygame.SRCALPHA)
        pad.blit(body, (32 - cx, 32 - k["hip_row"]))
        body = pygame.transform.rotate(pad, t)
        out.blit(body, (round(bx) - body.get_width() // 2, round(by) - body.get_height() // 2))
    else:
        out.blit(body, (round(bx) - cx, round(by) - k["hip_row"]))
    for i in range(4):
        leg(i, k["leg"], k["joint"])


# The demo's ground: flat, a mound, a small hole, a slope (frame px, 2 px cells as in the farm).
PW, PH, BASE = 250, 74, 56
HOLE = (196, 204)


def height(x):
    x = int(x) // 2 * 2
    y = BASE - 10 * math.exp(-((x - 95) / 20) ** 2) - 3 * math.sin(x / 34) - 6 / (1 + math.exp((215 - x) / 9))
    return int(y) // 2 * 2


def ground(x):
    return None if HOLE[0] <= x < HOLE[1] else height(x)


def pace(i, speed):
    """Stop-start walking: frame px travelled after i frames (a run, a stop, a run...)."""
    runs = ((45, 1.0), (18, 0.0), (60, 1.0), (30, 0.0), (45, 0.6), (12, 0.0))
    d = 0.0
    k = 0
    while True:
        n, v = runs[k % len(runs)]
        if i <= n:
            return d + i * v * speed / FPS
        i -= n
        d += n * v * speed / FPS
        k += 1


FRAMES = 180
WALKERS = {n: Gait(LOOKS[n], ground, 0, 1) for n in LOOKS}
SPEED = {"wolf": 30.0, "jumper": 26.0, "slim": 28.0}


def backdrop():
    s = pygame.Surface((PW, PH))
    s.fill(W_["sky"] if isinstance(W_["sky"][0], int) else W_["sky"][0])
    soil = W_["topsoil"]
    for x in range(PW):
        y0 = height(x)
        for y in range(y0, PH):
            s.set_at((x, y), soil[((x // 2) * 7 + (y // 2) * 13) % len(soil)])
        s.fill(W_["grass"][(x // 2) % 2], (x, y0, 1, 2))
        if HOLE[0] <= x < HOLE[1]:
            t = W_["tunnel"]
            s.fill(t if isinstance(t[0], int) else t[0], (x, y0, 1, PH - y0))
    return s


BACK = backdrop()


def panel(name, i):
    g = WALKERS[name]
    x = 10 + pace(i, SPEED[name])
    if i == 0:
        g.reset(x, 1)
    else:
        g.step(x, 1, 1.0 / FPS)
    s = BACK.copy()
    ant = A.surf(A.BASE if (i // 3) % 2 else A.WALK2)
    s.blit(ant, (232, height(236) - 7))
    draw_spider(s, g)
    return s


def frame(i):
    z, gap = 3, 12
    ps = [A.box(LOOKS[n]["title"], LOOKS[n]["sub"], panel(n, i), z) for n in LOOKS]
    out = pygame.Surface((ps[0].get_width() + 2 * gap, 46 + sum(p.get_height() + gap for p in ps)))
    out.fill((14, 15, 18))
    out.blit(pygame.font.Font(None, 30).render(
        "Phase 16 block 1: spider looks, one gait (zoom 3)", True, (216, 220, 228)), (gap, 12))
    y = 46
    for p in ps:
        out.blit(p, (gap, y))
        y += p.get_height() + gap
    return out


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    imgs, slip = [], 0.0
    prev = None
    for i in range(FRAMES):
        s = frame(i)
        g = WALKERS["wolf"]
        now = [(f if w is None else None) for f, w in zip(g.feet, g.swing)]
        if prev and i > 1:
            slip = max([slip] + [abs(a[0] - b[0]) for a, b in zip(prev, now) if a and b])
        prev = now
        if i in (30, 75, 100, 150, 175):
            pygame.image.save(s, os.path.join(out_dir, f"f{i}.png")) if len(sys.argv) > 1 else None
        if i == 82:
            pygame.image.save(s, os.path.join(out_dir, "phase-16-spider-still.png"))
        im = Image.frombytes("RGB", s.get_size(), pygame.image.tostring(s, "RGB"))
        imgs.append(im.quantize(48))
    path = os.path.join(out_dir, "phase-16-spider.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // FPS, loop=0)
    print("wrote", path, imgs[0].size, os.path.getsize(path) // 1024, "KB; planted foot slip", slip)


if __name__ == "__main__":
    main()
