"""An eight-legged walker's feet (phase 16 block 1), from the prototype
docs/design/phase-16-spider-sheet.py. No pygame: the renderer draws it. Every foot stays
planted while the body moves on, then lifts and steps ahead, two groups of four taking turns.
All values are frame px and real seconds."""
import math

from . import config as C


MIRROR = (3, 2, 1, 0, 7, 6, 5, 4)      # the leg at the other end of the same side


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
                to = self.spot(i, 0.0)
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
        """The firm ground nearest to leg i's rest place ahead that the leg can reach from
        where the body will be when the foot comes down: over a hole, one of its rims."""
        k = self.k
        hx = self.x + self.dir * k["hips"][i % 4] + lead / 1.5
        hy = self.y - k["ride"]
        reach = C.GAIT_REACH * (k["thigh"] + k["shin"])
        want = self.rest(i) + lead
        for d in range(C.GAIT_SPOT_SCAN + 1):
            for x in (want + self.dir * d, want - self.dir * d):
                y = self.ground(x)
                if y is not None and math.hypot(x - hx, y - hy) <= reach:
                    return x, y
        return None

    def leap(self, x, direction, frac):
        """In the air, frac 0 to 1 of the leap: the feet go with the body in an arc, the
        front ones a little higher. At 1 every foot stands on firm ground."""
        self.x, self.dir = float(x), direction
        up = C.GAIT_LEAP_PX * math.sin(math.pi * min(1.0, frac)) if frac < 1.0 else 0.0
        got = footing(self.ground, self.x, 40)
        base = got[1] if got else self.y
        self.y = base - up
        self.swing = [None] * 8
        for i in range(8):
            to = self.spot(i, 0.0) if frac >= 1.0 else None
            fx = self.rest(i)
            at = to or footing(self.ground, fx) or (fx, base)
            self.feet[i] = (at[0], at[1] - up * (1.0 if i % 4 < 2 else 0.6))

    def step(self, x, direction, dt):
        """Move the body to x (frame px) in dt real seconds."""
        k = self.k
        if direction != self.dir:       # a turn: front and rear legs exchange footholds
            self.feet = [self.feet[i] for i in MIRROR]
            self.swing = [self.swing[i] for i in MIRROR]
        moved, self.x, self.dir = abs(x - self.x), float(x), direction
        busy = False
        for i, s in enumerate(self.swing):
            if s is None:
                continue
            a, b, p = s
            p += max(moved / k["step"], dt / C.GAIT_SWING_S)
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
                if self.need(g) > k["step"] * C.GAIT_NEED:
                    self.last = g
                    self.lift(g, direction * k["step"] * 1.5 if moved > 0 else 0.0)
                    break
        ease = min(1.0, dt / C.GAIT_EASE_S)
        planted = [f for f, s in zip(self.feet, self.swing) if s is None] or self.feet
        self.y += (sum(f[1] for f in planted) / len(planted) - self.y) * ease
        lo = footing(self.ground, self.x - k["feet"][0] * 0.6)
        hi = footing(self.ground, self.x + k["feet"][0] * 0.6)
        if lo and hi and hi[0] > lo[0]:
            t = math.degrees(math.atan2(lo[1] - hi[1], hi[0] - lo[0]))
            self.tilt += (max(-C.GAIT_TILT_MAX, min(C.GAIT_TILT_MAX, t)) - self.tilt) * ease

    def tilt_step(self):
        """The tilt rounded to GAIT_TILT_STEP degrees, as the body is drawn."""
        return round(self.tilt / C.GAIT_TILT_STEP) * C.GAIT_TILT_STEP

    def key(self):
        """What the picture depends on; the renderer compares it."""
        return (round(self.x), round(self.y), self.dir, self.tilt_step(),
                tuple((round(x), round(y)) for x, y in self.feet))


def surface_ground(world):
    """ground(x) for a Gait: the frame px y of the surface under frame px x, or None where
    the cell at the surface row has been dug. Outside the world the edge column's height."""
    def ground(x):
        c = math.floor(x / C.SCALE)
        if c < 0 or c >= C.GRID_W:
            return C.SCALE * int(world.surface[max(0, min(C.GRID_W - 1, c))])
        y = int(world.surface[c])
        return C.SCALE * y if world.is_solid(c, y) else None
    return ground
