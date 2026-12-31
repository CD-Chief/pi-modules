"""The shape of a big prey (phase 16 block 3): a chain of segments, tail to head. No pygame.
From docs/design/phase-16-block-3-sheet.py."""
import math

# kind: (segments, gap between their middles, (w, h) of one), in frame px
SHAPES = {"caterpillar": (11, 3.2, (6, 7)), "grub": (9, 3.0, (8, 9)),
          "worm": (17, 2.8, (5, 5))}
WORM_BAND = (11, 12)        # the worm's pale segments


def size(kind, i):
    """(w, h) of segment i; the two end ones are a little smaller."""
    n, _, (w, h) = SHAPES[kind]
    return (w - 1, h - 1) if i in (0, n - 1) else (w, h)


def parts(kind, t, state, left=1.0):
    """[(dx, lift, i)] tail to head, facing east: dx from the middle and height over the
    ground, frame px. state is crawl, fight or dead; left below 1 leaves out the head end."""
    n, gap, _ = SHAPES[kind]
    out = []
    for i in range(math.ceil(n * max(0.0, min(1.0, left)) - 1e-9)):
        u = i / (n - 1)                     # 0 tail, 1 head
        dx, up = (i - (n - 1) / 2) * gap, 0.0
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
            r = (n - 1) * gap / (2 * math.pi * bend)
            dx, up = r * math.sin(a), r * (1 - math.cos(a))
        else:
            if state == "crawl":
                dx += 3.0 * math.sin(2 * math.pi * (u - t * 0.6))
            elif state == "fight":
                up = 5.0 * abs(math.sin(math.pi * 2 * u + 6 * t)) * (0.4 + abs(u - 0.5))
                dx *= 0.86
        out.append((dx, up, i))
    return out
