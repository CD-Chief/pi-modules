"""Moving look sheet for phase 16 block 2: the spider hunts, the ants raise the alarm.

One scripted scene (stalk, leap, catch, alarm, defence, flight) drawn three ways, which differ
only in how the alarm shows. `Leaper.leap` is the prototype of the gait's new leap; the rest of
the gait and all sprites are the game's. Headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-16-block-2-sheet.py [out_dir]
Writes phase-16-block-2.gif (15 fps) and phase-16-block-2-still.png.
"""
import importlib.util
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("spider1", os.path.join(HERE, "phase-16-spider-sheet.py"))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
A, S, pygame, Image = P.A, P.S, P.pygame, P.Image

from modules.antfarm.gait import Gait, footing  # noqa: E402

FPS, FRAMES, PW, PH, BASE = 15, 195, 250, 60, 46
LOOK = P.LOOKS["wolf"]
LEAP_PX = 7.0              # height of a leap


def height(x):
    x = int(x) // 2 * 2
    return int(BASE - 5 * math.exp(-((x - 185) / 24) ** 2) - 2 * math.sin(x / 30)) // 2 * 2


class Leaper(Gait):
    def leap(self, x, direction, frac):
        """In the air: frac 0 to 1 of the leap. Feet go with the body, the front ones reach
        ahead; at 1 every foot stands on firm ground near its rest place."""
        self.x, self.dir = float(x), direction
        up = LEAP_PX * math.sin(math.pi * min(1.0, frac))
        got = footing(self.ground, self.x, 40)
        base = got[1] if got else self.y
        self.y = base - up
        self.swing = [None] * 8
        for i in range(8):
            fx = self.rest(i)
            at = footing(self.ground, fx) or (fx, base)
            self.feet[i] = (at[0], at[1] - up * (1.0 if i % 4 < 2 else 0.6))


rng = random.Random(3)
gait = Leaper(LOOK, height, 40, 1)
sp = {"x": 40.0, "dir": 1, "state": "stalk", "t": 0.0, "from": 0.0, "to": 0.0}
prey = {"x": 118.0}
ants = [{"x": x, "dir": d, "mode": "walk", "brave": b, "t": 0.0, "slot": s} for x, d, b, s in (
    (150, -1, True, 20), (172, 1, True, -18), (196, -1, True, 12), (214, -1, False, 0),
    (228, 1, True, 27), (84, -1, False, 0), (18, 1, False, 0), (240, -1, True, -8))]
puffs, meal, body = [], False, None
TURN_S = 0.6               # it turns on the spot before it runs, so no leg is dragged
nerve = 1.0


def update():
    global meal, body, nerve
    dt = 1.0 / FPS
    s = sp
    s["t"] += dt
    if s["state"] == "stalk":
        prey["x"] -= 10 * dt
        s["x"] += 12 * dt
        if prey["x"] - s["x"] < 26:
            s.update(state="leap", t=0.0, to=prey["x"] - 12)
            s["from"] = s["x"]
        gait.step(s["x"], 1, dt)
    elif s["state"] == "leap":
        f = min(1.0, s["t"] / 0.33)
        s["x"] = s["from"] + (s["to"] - s["from"]) * f
        gait.leap(s["x"], 1, f)
        if f >= 1.0:
            s.update(state="eat", t=0.0)
            meal = True
            puffs.append([prey["x"], 0.0])
    elif s["state"] == "eat":
        biters = sum(a["mode"] == "attack" and abs(a["x"] - s["x"] - a["slot"]) < 4 for a in ants)
        nerve -= 0.09 * biters * dt
        if nerve <= 0:
            meal, body = False, s["x"] + 12
            s.update(state="flee", t=0.0, dir=-1)
        gait.step(s["x"], 1, dt)
    else:
        s["x"] -= 32 * dt if s["t"] > TURN_S else 0.0
        gait.step(s["x"], -1, dt)
    for p in puffs:
        p[1] += dt
    for a in ants:
        a["t"] -= dt
        reach = min(60, 16 + 6 * puffs[0][1]) * 2 if puffs else 0
        if a["mode"] == "walk" and puffs and s["state"] == "eat" and abs(a["x"] - puffs[0][0]) < reach:
            a["mode"] = "attack" if a["brave"] else "run"
            a["t"] = 0.0
        if a["mode"] == "walk":
            a["x"] += a["dir"] * 10 * dt
        elif a["mode"] == "run":
            if a["t"] <= 0:
                a["t"], a["dir"] = rng.uniform(0.3, 0.9), rng.choice((1, -1))
            a["x"] += a["dir"] * 22 * dt
            if s["state"] == "flee" and s["t"] > 2:
                a["mode"] = "walk"
        else:
            to = s["x"] + a["slot"]
            if abs(to - a["x"]) > 1.5:
                a["dir"] = 1 if to > a["x"] else -1
                a["x"] += a["dir"] * min(22 * dt, abs(to - a["x"]))
            else:
                a["dir"] = 1 if s["x"] > a["x"] else -1
            if s["state"] == "flee" and s["t"] > 1.5:
                a["mode"], a["dir"] = "walk", 1
        a["x"] = max(6, min(PW - 6, a["x"]))


def backdrop():
    s = pygame.Surface((PW, PH))
    s.fill(P.W_["sky"] if isinstance(P.W_["sky"][0], int) else P.W_["sky"][0])
    for x in range(PW):
        soil, y0 = P.W_["topsoil"], height(x)
        for y in range(y0, PH):
            s.set_at((x, y), soil[((x // 2) * 7 + (y // 2) * 13) % len(soil)])
        s.fill(P.W_["grass"][(x // 2) % 2], (x, y0, 1, 2))
    return s


BACK = backdrop()
DEAD = pygame.transform.flip(A.surf(A.REST), False, True)


def panel(look, i):
    s = BACK.copy()
    if look == "B":
        for x, age in puffs:
            r = int(min(60, 16 + 6 * age))
            k = max(0.0, 0.5 ** (age / 3.0))
            fog = pygame.Surface((2 * r, r), pygame.SRCALPHA)
            for n in range(5, 0, -1):
                pygame.draw.ellipse(fog, (240, 214, 120, int(70 * k * (6 - n) / 5)),
                                    (r - r * n // 5, r // 2 - r * n // 10, 2 * r * n // 5, r * n // 5))
            s.blit(fog, (x - r, height(x) - r // 2 - 6))
    todo = [(a["x"], a["dir"], a["mode"]) for a in ants]
    if sp["state"] in ("stalk", "leap"):
        todo.append((prey["x"], -1, "walk"))
    if body is not None:
        s.blit(DEAD, (body - 7, height(body) - 7))
    P.draw_spider(s, gait)
    if meal:
        s.blit(DEAD, (gait.x + 6, gait.y - LOOK["ride"] - 2))
    for n, (x, d, mode) in enumerate(todo):
        step = 3 if mode == "walk" else 1
        g = A.BASE if ((i + n) // step) % 2 else A.WALK2
        if mode == "attack" and (i + n) % 6 < 3:
            g = A.G_DOWN
        s.blit(A.surf(g, d < 0), (round(x) - 7, height(x) - 7))
        if look == "C" and mode == "attack" and abs(x - sp["x"]) < 34 and (i + 3 * n) % 9 < 7:
            for q in range(3):
                s.set_at((round(x) + d * (8 + 2 * q), height(x) - 7 - q - (i + q) % 2), (255, 255, 255))
    return s


TITLES = (("A", "A: only the ants show it (built)", "they run wildly or rush to the spider"),
          ("B", "B: a faint haze", "the scent spreads and fades in the air"),
          ("C", "C: drops of acid", "defenders spray at the spider"))


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    imgs, far = [], {}
    log = []
    for i in range(FRAMES):
        was = sp["state"]
        update()
        if sp["state"] != was:
            log.append((i, sp["state"]))
        k = LOOK
        if 0 < gait.x < PW:
            for j in range(8):
                hip = (gait.x + gait.dir * k["hips"][j % 4], gait.y - k["ride"])
                d = math.dist(hip, gait.feet[j]) / (k["thigh"] + k["shin"])
                far[sp["state"]] = max(far.get(sp["state"], 0.0), round(d, 2))
        ps = [A.box(t, sub, panel(n, i), 3) for n, t, sub in TITLES]
        out = pygame.Surface((ps[0].get_width() + 24, 46 + sum(p.get_height() + 12 for p in ps)))
        out.fill((14, 15, 18))
        out.blit(pygame.font.Font(None, 30).render(
            "Phase 16 block 2: how the alarm shows (zoom 3)", True, (216, 220, 228)), (12, 12))
        y = 46
        for p in ps:
            out.blit(p, (12, y))
            y += p.get_height() + 12
        if i == next((f for f, st in log if st == "eat"), -99) + 38:
            pygame.image.save(out, os.path.join(out_dir, "phase-16-block-2-still.png"))
        im = Image.frombytes("RGB", out.get_size(), pygame.image.tostring(out, "RGB"))
        imgs.append(im.quantize(48))
    path = os.path.join(out_dir, "phase-16-block-2.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // FPS, loop=0)
    print("wrote", path, os.path.getsize(path) // 1024, "KB; longest leg by state", far, log)


if __name__ == "__main__":
    main()
