"""Touch probe: records raw touch and mouse events to show whether two fingers arrive.

python3 tools/touch_probe.py [--seconds 30] [--out PATH]
"""
import argparse
import json
import os
import sys
import time

FIELDS = ("finger_id", "x", "y", "num_fingers", "touch")
PROMPT = "Touch with one finger, then pinch with two. Esc or wait to end."


def event_dict(pygame, ev, t):
    names = {pygame.FINGERDOWN: "FINGERDOWN", pygame.FINGERMOTION: "FINGERMOTION",
             pygame.FINGERUP: "FINGERUP", pygame.MULTIGESTURE: "MULTIGESTURE",
             pygame.MOUSEBUTTONDOWN: "MOUSEBUTTONDOWN", pygame.MOUSEMOTION: "MOUSEMOTION",
             pygame.MOUSEBUTTONUP: "MOUSEBUTTONUP"}
    name = names.get(ev.type)
    if name is None:
        return None
    d = {"t": round(t, 4), "type": name}
    for f in FIELDS:
        d[f] = getattr(ev, f, None)
    if name.startswith("MOUSE") and d["x"] is None:
        pos = getattr(ev, "pos", None)
        if pos is not None:
            d["x"], d["y"] = pos
    return d


def summarize(events):
    down = set()
    most = 0
    fingers = multi = mouse = mouse_touch = 0
    for e in events:
        kind = e.get("type", "")
        if kind.startswith("FINGER"):
            fingers += 1
            if kind == "FINGERDOWN":
                down.add(e.get("finger_id"))
                most = max(most, len(down))
            elif kind == "FINGERUP":
                down.discard(e.get("finger_id"))
        elif kind == "MULTIGESTURE":
            multi += 1
        elif kind.startswith("MOUSE"):
            mouse += 1
            if e.get("touch"):
                mouse_touch += 1
    return {"max_fingers": most, "finger_events": fingers, "multigesture": multi,
            "mouse_events": mouse, "mouse_touch": mouse_touch,
            "pinch": "yes" if most >= 2 else "no"}


def record(seconds):
    import pygame
    pygame.init()
    headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
    screen = pygame.display.set_mode((800, 480), 0 if headless else pygame.FULLSCREEN)
    screen.fill((0, 0, 0))
    font = pygame.font.Font(None, 28)
    screen.blit(font.render(PROMPT, True, (230, 230, 230)), (20, 20))
    pygame.display.flip()
    out = []
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < seconds:
            for ev in pygame.event.get():
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    return out
                d = event_dict(pygame, ev, time.monotonic() - t0)
                if d is not None:
                    out.append(d)
            time.sleep(0.005)
    finally:
        pygame.quit()
    return out


def main(argv=None, events=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seconds", type=float, default=30.0)
    p.add_argument("--out", default=None)
    args = p.parse_args(argv)
    got = record(args.seconds)
    if events is not None:
        got = list(events) + got
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            for e in got:
                f.write(json.dumps(e) + "\n")
    s = summarize(got)
    for k, v in s.items():
        print(f"{k}: {v}")
    return s


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    main()
