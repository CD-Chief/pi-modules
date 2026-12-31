"""Moving look sheet for phase 16 block 3: big prey that is swarmed, dies and is carried home.

`parts` is the prototype of the build (modules/antfarm/bigprey_look.py): a body is a chain of
segments, each resting on the ground under it, so it follows bumps, humps along, writhes, and
loses segments as pieces are carried off. Headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/phase-16-block-3-sheet.py [out_dir]
Writes phase-16-block-3.gif (10 fps) and phase-16-block-3-still.png.
"""
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("raid", os.path.join(HERE, "phase-16-block-2-sheet.py"))
Q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
A, P, pygame, Image = Q.A, Q.P, Q.pygame, Q.Image
S = P.S

FPS, FRAMES, PW, PH = 10, 136, 250, 60
T_BITE, T_DEAD, T_END = 3.0, 7.5, 13.5      # s: swarmed, dead, all gone
height = Q.height


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# n segments, gap between them, (w, h) of one, loads; colours: top, body, under, head, mark
PREY = {
    "caterpillar": {"n": 11, "gap": 3.2, "size": (6, 7), "loads": 16,
                    "cols": ("#a9c25a", "#7f9c3c", "#566d29", "#5a3a1e", "#d9d58a")},
    "grub": {"n": 9, "gap": 3.0, "size": (8, 9), "loads": 12,
             "cols": ("#f0e6c8", "#d9cba4", "#a89a76", "#8a4a1e", "#8b8474")},
    "worm": {"n": 17, "gap": 2.8, "size": (5, 5), "loads": 20,
             "cols": ("#d79a8c", "#b06e62", "#7d4a42", "#a05c52", "#e0b09c")},
}


def parts(kind, t, state, left=1.0):
    """[(dx, lift, i)] tail to head, facing east: dx from the middle and height over the
    ground, frame px. state is crawl, fight or dead; left is the share not yet carried off."""
    k = PREY[kind]
    n, out = k["n"], []
    for i in range(n):
        u = i / (n - 1)                     # 0 tail, 1 head
        dx, up = (i - (n - 1) / 2) * k["gap"], 0.0
        if kind == "caterpillar":
            if state == "crawl":
                up = 3.0 * max(0.0, math.sin(2 * math.pi * (u * 1.1 - t * 0.9)))
            elif state == "fight":
                up = 9.0 * max(0.0, u - 0.45) * abs(math.sin(5.0 * t)) * 1.8
                dx -= 3.0 * u * abs(math.sin(5.0 * t))
        elif kind == "grub":
            bend = {"crawl": 0.75 + 0.12 * math.sin(3 * t),
                    "fight": 0.75 + 0.3 * math.sin(8 * t), "dead": 0.6}[state]
            a = (u - 0.5) * math.pi * 2 * bend
            r = (n - 1) * k["gap"] / (2 * math.pi * bend)
            dx, up = r * math.sin(a), r * (1 - math.cos(a))
        else:
            if state == "crawl":
                dx += 3.0 * math.sin(2 * math.pi * (u - t * 0.6))
            elif state == "fight":
                up = 5.0 * abs(math.sin(math.pi * 2 * u + 6 * t)) * (0.4 + abs(u - 0.5))
                dx *= 0.86
        out.append((dx, up, i))
    return out[:math.ceil(n * left)]


def segment(kind, i, dead):
    k = PREY[kind]
    top, body, under, head, mark = (rgb(c) for c in k["cols"])
    w, h = k["size"]
    if i == 0 or i == k["n"] - 1:
        w, h = w - 1, h - 1
    if i == k["n"] - 1:
        top = body = head
    elif kind == "worm" and i in (11, 12):
        top, body = mark, mark
    s = pygame.Surface((w, h))
    s.set_colorkey((1, 2, 3))
    s.fill((1, 2, 3))
    fade = (lambda c: tuple(round(v * 0.8) for v in c)) if dead else (lambda c: c)
    pygame.draw.ellipse(s, fade(under), (0, 0, w, h))
    pygame.draw.ellipse(s, fade(body), (0, 0, w, h - 1))
    pygame.draw.line(s, fade(top), (1, 1), (w - 2, 1))
    if kind == "caterpillar" and i % 2 and i < k["n"] - 1:
        s.set_at((w // 2, h // 2), fade(mark))
    if kind == "grub" and i == 0:
        pygame.draw.line(s, fade(mark), (1, h // 2), (w - 2, h // 2))
    return s


def draw_prey(s, kind, x, t, state, left=1.0, shrink=False):
    if left <= 0:
        return
    zoom = 1.0
    if shrink:
        zoom, left = 0.35 + 0.65 * left, 1.0
    for dx, up, i in parts(kind, t, state, left):
        g = segment(kind, i, state == "dead")
        if zoom < 1:
            g = pygame.transform.scale(g, [max(2, round(v * zoom)) for v in g.get_size()])
        px = x + dx * zoom
        s.blit(g, (round(px - g.get_width() / 2),
                   round(height(max(0, min(PW - 1, px))) - g.get_height() - up * zoom)))


SLOTS = (-20, 16, -8, 8, 22, -14)
BIT = pygame.Surface((3, 3))


def panel(kind, i, shrink):
    t = i / FPS
    s = Q.BACK.copy()
    k = PREY[kind]
    BIT.fill(rgb(k["cols"][1]))
    x = 88 + 7 * min(t, T_BITE)
    state = "crawl" if t < T_BITE else "fight" if t < T_DEAD else "dead"
    left = 1.0 if t < T_DEAD else max(0.0, 1 - (t - T_DEAD) / (T_END - T_DEAD))
    left = math.ceil(left * k["loads"]) / k["loads"]
    draw_prey(s, kind, x, t, state, left, shrink)
    for n, slot in enumerate(SLOTS):
        side = 1 if slot > 0 else -1
        bit = False
        if t < T_DEAD:                      # arrive, bite, be thrown off once
            go = max(0.0, T_BITE - 0.6 + 0.4 * n - t)
            ax, d, step = x + slot + side * 26 * go, -side, go > 0
            if 0 <= t - 4.6 - 0.35 * n < 0.7 and n % 2:
                ax += side * 16 * math.sin(math.pi * (t - 4.6 - 0.35 * n) / 0.7)
        else:                               # fetch pieces: off to the right and back
            q = ((t - T_DEAD) * 0.42 + n / len(SLOTS)) % 1.0
            out = q < 0.5
            ax = x + slot + (PW - x) * 2 * (q if out else 1 - q)
            d, step, bit = 1 if out else -1, True, out and left > 0
        g = (A.BASE if (i + n) // 3 % 2 else A.WALK2) if step else \
            (A.G_DOWN if (i + 2 * n) % 6 < 3 else A.BASE)
        ax = max(-10, ax)
        y = height(max(0, min(PW - 1, ax)))
        s.blit(A.surf(g, d < 0), (round(ax) - 7, y - 7))
        if bit:
            s.blit(BIT, (round(ax) + 7 * d - 1, y - 6))
    return s


TITLES = (("caterpillar", False, "Caterpillar (built): rears and thrashes",
           "taking apart A (built): it gets shorter, piece by piece"),
          ("grub", False, "Beetle grub (built): curls and uncurls", "taking apart A (built)"),
          ("worm", False, "Earthworm (built): writhes, comes up when the ground is wet",
           "taking apart A (built)"),
          ("caterpillar", True, "Caterpillar, taking apart B",
           "the whole body shrinks, nothing visibly missing"))


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    imgs, stills = [], []
    for i in range(FRAMES):
        ps = [A.box(a, b, panel(kind, i, sh), 3) for kind, sh, a, b in TITLES]
        out = pygame.Surface((ps[0].get_width() + 24, 46 + sum(p.get_height() + 12 for p in ps)))
        out.fill((14, 15, 18))
        out.blit(pygame.font.Font(None, 30).render(
            "Phase 16 block 3: big prey (zoom 3)", True, (216, 220, 228)), (12, 12))
        y = 46
        for p in ps:
            out.blit(p, (12, y))
            y += p.get_height() + 12
        if i in (17, 53, 103):
            stills.append(out.copy())
        im = Image.frombytes("RGB", out.get_size(), pygame.image.tostring(out, "RGB"))
        imgs.append(im.quantize(48))
    w, h = stills[0].get_size()
    sheet = pygame.Surface((w * 3, h))
    for j, s in enumerate(stills):
        sheet.blit(s, (j * w, 0))
    pygame.image.save(sheet, os.path.join(out_dir, "phase-16-block-3-still.png"))
    path = os.path.join(out_dir, "phase-16-block-3.gif")
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=1000 // FPS, loop=0)
    print("wrote", path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
