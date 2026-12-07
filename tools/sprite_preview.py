"""Live preview of the ant sprites while you edit their text grids.

Shows every direction and both leg frames zoomed in, plus ants walking a tunnel loop at the real
2x screen size. Edit the grids in modules/antfarm/sprites.py and save: the view reloads. A grid
with a mistake shows the error in red and keeps the last good sprites on screen.

On the Pi screen (Esc or a tap in the top right corner closes it):
  WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 tools/sprite_preview.py
As a picture that is rewritten on every save (open it in VS Code, it refreshes by itself):
  python3 tools/sprite_preview.py --png .screenshots/sprites/preview.png --watch
Add --compare to put the 2x worker next to the fine worker (real screen pixels), both zoomed to the
same size and both walking at true size: 2x on the left, fine on the right.
Add --views for the fine worker and queen in a chamber, drawn with the farm's own choice
(SpriteBank.sprite_for and sprites.place_fine): side profile on the floor, walls and ceiling, top
view when crossing the back wall.
"""
import argparse
import importlib
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SCREEN = (800, 480)
FPS = 15
CHECK_S = 0.5               # how often the sprites file is checked for a save
WORKER_ZOOM = 8
QUEEN_ZOOM = 5
SCENE_TOP = 290             # screen y where the true-size scene starts
SCENE_ROWS = (SCREEN[1] - SCENE_TOP) // 2
TUNNEL_W = 4                # cells, as in the 4-cell tunnels the owner chose
WALK_S, PAUSE_S = 3.0, 1.0  # stop-start rhythm of the walking ants
LEG_S = 0.12                # seconds per leg frame while walking
WORKER_SPEED, QUEEN_SPEED = 6.0, 3.0   # cells per second, as in config
CLOSE_BOX = 60              # top right tap area that closes the window

# Loop through the tunnel in scene cells. Walked forward and backward it uses all 8 directions.
LOOP = [(30, 80), (30, 58), (52, 36), (300, 36), (300, 54), (326, 80)]
HALF_LOOP = [(14, 80), (14, 58), (36, 36), (150, 36), (150, 54), (176, 80)]   # --compare, per half
FINE_ZOOM = WORKER_ZOOM // 2       # fine pixels are half a cell, so this zoom matches the 2x row
# --views: a chamber (cells, inclusive) and routes along it. Each point carries the contact for the
# leg that starts there: the direction to the surface the ant stands on, or None on the back wall.
ROOM = (30, 12, 370, 82)
# Ants stand in the cell next to the surface, as in the farm.
ROUTES = [
    [((40, 82), (0, 1)), ((370, 82), (1, 0)), ((370, 30), None)],
    [((30, 76), (-1, 0)), ((30, 12), (0, -1)), ((200, 12), None)],
    [((120, 82), (0, 1)), ((260, 82), None), ((190, 40), None)],
]
QUEEN_ROUTE = [((60, 82), (0, 1)), ((300, 82), None), ((180, 30), None)]
DIR_NAMES = ("E", "SE", "S", "SW", "W", "NW", "N", "NE")

_text_cache = {}


def sprites_path():
    return os.path.join(ROOT, "modules", "antfarm", "sprites.py")


def load_bank(module=None):
    """(bank, error). Reloads the sprites module so saved edits show; error is None or one line."""
    try:
        if module is None:
            import modules.antfarm.sprites as module
            module = importlib.reload(module)
        return module.SpriteBank(), None
    except Exception as e:   # any mistake in a grid ends up here and is shown on screen
        return None, f"{type(e).__name__}: {e}"


def segments(loop):
    """[(start, end, length, dir)] for a closed loop of points joined by straight or 45 degree lines."""
    from modules.antfarm.ants import DX, DY
    out = []
    for i, a in enumerate(loop):
        b = loop[(i + 1) % len(loop)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        d = next(k for k in range(8) if (DX[k], DY[k]) == (sx, sy))
        out.append((a, b, max(abs(dx), abs(dy)), d))
    return out


def walked(t, speed, phase):
    """(distance along the loop, moving) at time t, with walk bouts and pauses."""
    t = max(0.0, t + phase)
    cycle = WALK_S + PAUSE_S
    n, rem = divmod(t, cycle)
    moving = rem < WALK_S
    return (n * WALK_S + min(rem, WALK_S)) * speed, moving


def on_loop(segs, dist, backward, exact=False):
    """(x, y, dir) at a distance along the loop, either way round; exact keeps fractions."""
    total = sum(s[2] for s in segs)
    dist %= total
    if backward:
        dist = total - dist
    for a, b, n, d in segs:
        if dist <= n:
            f = dist / n
            x = a[0] + (b[0] - a[0]) * f
            y = a[1] + (b[1] - a[1]) * f
            if not exact:
                x, y = round(x), round(y)
            return x, y, (d + 4) % 8 if backward else d
        dist -= n
    a, b, n, d = segs[-1]
    return b[0], b[1], d


def walkers():
    """(kind, speed, phase, backward, start) for the ants in the scene; start is a share of the loop."""
    out = []
    for i in range(6):
        out.append(("worker", WORKER_SPEED * (0.85 + 0.06 * i), i * 1.7, i % 2 == 1, i / 6))
    out.append(("queen", QUEEN_SPEED, 0.5, False, 0.1))
    return out


def text(font, s, colour):
    key = (s, colour)
    surf = _text_cache.get(key)
    if surf is None:
        if len(_text_cache) > 200:
            _text_cache.clear()
        surf = font.render(s, True, colour)
        _text_cache[key] = surf
    return surf


def zoom_row(screen, sprites, x0, y0, zoom, colours):
    """Draw sprites zoomed on tunnel-coloured boxes with a pixel grid. Returns the row height."""
    import pygame
    slot = max(max(s.get_width(), s.get_height()) for s in sprites) * zoom + 6
    for i, s in enumerate(sprites):
        x = x0 + i * slot
        w, h = s.get_width() * zoom, s.get_height() * zoom
        box = pygame.Rect(x, y0, slot - 6, slot - 6)
        screen.fill(colours["tunnel"], box)
        bx, by = x + (box.w - w) // 2, y0 + (box.h - h) // 2
        for gx in range(s.get_width() + 1):
            screen.fill(colours["grid"], (bx + gx * zoom, by, 1, h))
        for gy in range(s.get_height() + 1):
            screen.fill(colours["grid"], (bx, by + gy * zoom, w + 1, 1))
        screen.blit(pygame.transform.scale(s, (w, h)), (bx, by))
    return slot


def build_scene(loops=(LOOP,)):
    """The true-size scene's background: dirt with 4-cell tunnel loops and two sample strips."""
    import pygame
    from modules.antfarm import palette
    g = pygame.Surface((SCREEN[0] // 2, SCENE_ROWS))
    dirt = palette.WORLD["dirt"]
    for y in range(SCENE_ROWS):
        for x in range(SCREEN[0] // 2):
            g.set_at((x, y), dirt[((x * 73856093) ^ (y * 19349663)) % len(dirt)])
    tunnel = palette.WORLD["tunnel"]
    g.fill(tunnel, (4, 2, 190, 13))          # sample strip on tunnel colour; dirt strip beside it
    for a, b, n, _ in [sg for lp in loops for sg in segments(lp)]:
        for k in range(n + 1):
            x = a[0] + (b[0] - a[0]) * k // n
            y = a[1] + (b[1] - a[1]) * k // n
            g.fill(tunnel, (x - TUNNEL_W // 2, y - TUNNEL_W // 2, TUNNEL_W, TUNNEL_W))
    return g


def walk_scene(g, sprites, loop, t, half_cells=False, screen=None, top=0):
    """Ants walking a loop. 2x sprites go on the cell surface g; fine ones on the screen in half cells."""
    segs = segments(loop)
    total = sum(sg[2] for sg in segs)
    for kind, speed, phase, back, start in walkers():
        if kind == "queen" and "queen" not in sprites:
            continue
        rows = sprites[kind]
        dist, moving = walked(t, speed, phase)
        cx, cy, d = on_loop(segs, dist + start * total, back, exact=half_cells)
        frame = int(dist / speed / LEG_S) % 2 if moving else 0
        s = rows[frame][d]
        if half_cells:
            screen.blit(s, (round(cx * 2) - s.get_width() // 2, top + round(cy * 2) - s.get_height() // 2))
        else:
            g.blit(s, (cx - s.get_width() // 2, cy - s.get_height() // 2))


def status_line(screen, font, error, stamp):
    white, red = (235, 235, 235), (255, 90, 80)
    msg, col = (error, red) if error else (f"Edit and save modules/antfarm/sprites.py to reload  {stamp}", white)
    screen.fill((0, 0, 0), (0, SCREEN[1] - 16, SCREEN[0], 16))
    screen.blit(text(font, msg[:110], col), (4, SCREEN[1] - 15))
    screen.blit(text(font, "X", white), (SCREEN[0] - 18, 4))


def render_compare(screen, bank, t, error, font, scene, stamp=""):
    """2x worker and fine worker side by side, zoomed to the same size and walking at true size."""
    import pygame
    from modules.antfarm import palette
    colours = {"tunnel": palette.WORLD["tunnel"], "grid": palette.WORLD["tunnel_edge"]}
    screen.fill((24, 20, 18))
    white, grey = (235, 235, 235), (150, 150, 150)
    if bank is not None:
        screen.blit(text(font, "Now: 2x worker (each pixel is 2x2 screen px), zoomed 8x", grey), (6, 2))
        y = 18
        for f in (0, 1):
            y += zoom_row(screen, bank.worker[f], 6, y, WORKER_ZOOM, colours)
        screen.blit(text(font, "Fine: real screen pixels, zoomed 4x (same size on screen)", grey), (6, y))
        y += 14
        for f in (0, 1):
            y += zoom_row(screen, bank.worker_fine[f], 6, y, FINE_ZOOM, colours)
    g = scene.copy()
    if bank is not None:
        x = 6
        for s in bank.worker[0]:
            g.blit(s, (x, 4))
            x += s.get_width() + 3
        walk_scene(g, {"worker": bank.worker}, HALF_LOOP, t)
    screen.blit(pygame.transform.scale(g, (g.get_width() * 2, g.get_height() * 2)), (0, SCENE_TOP))
    if bank is not None:
        x = 400 + 12
        for s in bank.worker_fine[0]:
            screen.blit(s, (x, SCENE_TOP + 8 + (14 - s.get_height()) // 2))
            x += s.get_width() + 6
        right = [(px + 200, py) for px, py in HALF_LOOP]
        walk_scene(None, {"worker": bank.worker_fine}, right, t, half_cells=True, screen=screen, top=SCENE_TOP)
        screen.blit(text(font, "2x", white), (6, SCENE_TOP + 34))
        screen.blit(text(font, "fine", white), (406, SCENE_TOP + 34))
    status_line(screen, font, error, stamp)


def build_room():
    """--views background: dirt with one big chamber, at cell scale."""
    import pygame
    from modules.antfarm import palette
    g = pygame.Surface((SCREEN[0] // 2, SCENE_ROWS))
    dirt = palette.WORLD["dirt"]
    for y in range(SCENE_ROWS):
        for x in range(SCREEN[0] // 2):
            g.set_at((x, y), dirt[((x * 73856093) ^ (y * 19349663)) % len(dirt)])
    x0, y0, x1, y1 = ROOM
    g.fill(palette.WORLD["tunnel"], (x0, y0, x1 - x0 + 1, y1 - y0 + 1))
    return g


def route_at(route, dist):
    """(x, y, dir, contact) at a distance along a closed route, coordinates in cells (fractions kept)."""
    from modules.antfarm.ants import DX, DY
    legs = []
    for i, (a, contact) in enumerate(route):
        b = route[(i + 1) % len(route)][0]
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        legs.append((a, b, n, contact))
    total = sum(leg[2] for leg in legs)
    dist %= total
    for a, b, n, contact in legs:
        if dist <= n:
            f = dist / n
            dx, dy = b[0] - a[0], b[1] - a[1]
            sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
            d = next(k for k in range(8) if (DX[k], DY[k]) == (sx, sy))
            return a[0] + dx * f, a[1] + dy * f, d, contact
        dist -= n
    a, b, n, contact = legs[-1]
    return b[0], b[1], 0, contact


class StandIn:
    """The few ant fields the farm's SpriteBank.sprite_for and sprites.place_fine read."""

    def __init__(self, kind="worker"):
        self.kind, self.x, self.y, self.dir, self.frame = kind, 0, 0, 0, 0
        self.normal, self.winged = (0, -1), False

    def set(self, x, y, d, contact, frame):
        self.x, self.y, self.dir, self.frame = round(x), round(y), d, frame
        self.normal = (0, 0) if contact is None else (-contact[0], -contact[1])
        return self


_stand_ins = {}


def view_sprite(bank, frame, d, contact, kind="worker", key=None):
    """The farm's choice: side profile on a surface, top view on the back wall."""
    ant = _stand_ins.setdefault(key, StandIn(kind)) if key is not None else StandIn(kind)
    ant.kind = kind
    return bank.sprite_for(ant.set(0, 0, d, contact, frame))


def place_fine(s, x, y, contact):
    """Screen top left from the farm's sprites.place_fine, for an ant in cell (x, y)."""
    from modules.antfarm import sprites
    normal = (0, 0) if contact is None else (-contact[0], -contact[1])
    return sprites.place_fine(s.get_width(), s.get_height(), round(x), round(y), normal)


def render_views(screen, bank, t, error, font, scene, stamp=""):
    """Fine worker in a chamber: side views on surfaces, top view on the back wall."""
    import pygame
    from modules.antfarm import palette
    colours = {"tunnel": palette.WORLD["tunnel"], "grid": palette.WORLD["tunnel_edge"]}
    screen.fill((24, 20, 18))
    grey, white = (150, 150, 150), (235, 235, 235)
    if bank is not None:
        screen.blit(text(font, "Side views by surface (floor, wall, ceiling), zoomed 4x", grey), (6, 2))
        y = 18
        for f in (0, 1):
            row = [bank.worker_side_fine[f][k] for k in sorted(bank.worker_side_fine[f])]
            y += zoom_row(screen, row, 6, y, FINE_ZOOM, colours)
        screen.blit(text(font, "Top view on the back wall, zoomed 4x", grey), (6, y))
        y += 14
        y += zoom_row(screen, bank.worker_fine[0], 6, y, FINE_ZOOM, colours)
        screen.blit(text(font, "Queen: side views, then top view E and NE, zoomed 2x", grey), (6, y))
        side = bank.queen_side[0]
        row = [side[k] for k in sorted(side)] + [bank.queen_top[0][0], bank.queen_top[0][7]]
        zoom_row(screen, row, 6, y + 14, 2, colours)
    screen.blit(pygame.transform.scale(scene, (scene.get_width() * 2, scene.get_height() * 2)), (0, SCENE_TOP))
    if bank is not None:
        for i, route in enumerate(ROUTES):
            for j in range(2):
                speed = WORKER_SPEED * (0.9 + 0.1 * j)
                dist, moving = walked(t, speed, i * 1.3 + j * 2.1)
                total = sum(max(abs(route[(k + 1) % len(route)][0][0] - p[0]), abs(route[(k + 1) % len(route)][0][1] - p[1]))
                            for k, (p, _) in enumerate(route))
                x, y, d, contact = route_at(route, dist + j * total / 2)
                frame = int(dist / speed / LEG_S) % 2 if moving else 0
                s = view_sprite(bank, frame, d, contact, key=(i, j))
                px, py = place_fine(s, x, y, contact)
                screen.blit(s, (px, SCENE_TOP + py))
        dist, moving = walked(t, QUEEN_SPEED, 0.7)
        x, y, d, contact = route_at(QUEEN_ROUTE, dist)
        frame = int(dist / QUEEN_SPEED / LEG_S) % 2 if moving else 0
        s = view_sprite(bank, frame, d, contact, "queen", key="queen")
        px, py = place_fine(s, x, y, contact)
        screen.blit(s, (px, SCENE_TOP + py))
        screen.blit(text(font, "chamber: floor, walls, ceiling and the back wall", white), (64, SCENE_TOP + 2))
    status_line(screen, font, error, stamp)


def render(screen, bank, t, error, font, scene, stamp=""):
    """Draw one frame for time t. Everything is a function of t, so a test can check a frame."""
    import pygame
    from modules.antfarm import palette
    colours = {"tunnel": palette.WORLD["tunnel"], "grid": palette.WORLD["tunnel_edge"]}
    screen.fill((24, 20, 18))
    grey = (150, 150, 150)
    if bank is not None:
        screen.blit(text(font, "Worker 8x: E SE S SW W NW N NE, leg frame 1 then 2", grey), (6, 2))
        y = 18
        for f in (0, 1):
            y += zoom_row(screen, bank.worker[f], 6, y, WORKER_ZOOM, colours)
        screen.blit(text(font, "Queen 5x", grey), (6, y))
        y += 14
        x_end = 6
        for f in (0, 1):
            slot = zoom_row(screen, bank.queen[f], 6, y, QUEEN_ZOOM, colours)
            y += slot
            x_end = 6 + slot * 8
        ox = max(x_end, 6 + 8 * (max(max(s.get_width(), s.get_height()) for s in bank.worker[0]) * WORKER_ZOOM + 6))
        if ox < SCREEN[0] - 120:
            wy = 18
            screen.blit(text(font, "Winged, wings", grey), (ox + 4, 2))
            for row in bank.winged:
                wy += zoom_row(screen, row, ox + 4, wy, QUEEN_ZOOM, colours)
            zoom_row(screen, [bank.wings_item], ox + 4, wy, QUEEN_ZOOM, colours)
    # true-size scene: grid cells drawn 2x, as on the farm
    g = scene.copy()
    if bank is not None:
        x = 6
        for s in bank.worker[0]:
            g.blit(s, (x, 4))
            x += s.get_width() + 3
        g.blit(bank.queen[0][0], (x + 2, 4))
        x = 200
        for s in bank.worker[0]:
            g.blit(s, (x, 4))
            x += s.get_width() + 3
        walk_scene(g, {"worker": bank.worker, "queen": bank.queen}, LOOP, t)
    screen.blit(pygame.transform.scale(g, (g.get_width() * 2, g.get_height() * 2)), (0, SCENE_TOP))
    status_line(screen, font, error, stamp)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Live preview of the ant sprites")
    ap.add_argument("--png", help="write the preview to this picture instead of a window")
    ap.add_argument("--watch", action="store_true", help="with --png: rewrite the picture on every save")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--compare", action="store_true", help="2x worker next to the fine worker")
    ap.add_argument("--views", action="store_true", help="fine worker: side views on surfaces, top view on the back wall")
    args = ap.parse_args(argv)
    draw = render_views if args.views else render_compare if args.compare else render
    loops = (HALF_LOOP, [(x + 200, y) for x, y in HALF_LOOP]) if args.compare else (LOOP,)
    if args.png:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    font = pygame.font.SysFont("monospace", 13)
    path = sprites_path()
    mtime = os.path.getmtime(path)
    bank, error = load_bank()
    last_good = bank
    stamp = time.strftime("loaded %H:%M:%S")

    if args.png:
        out = pygame.Surface(SCREEN)
        scene = build_room() if args.views else build_scene(loops)
        os.makedirs(os.path.dirname(os.path.abspath(args.png)), exist_ok=True)
        while True:
            draw(out, bank or last_good, 1.0, error, font, scene, stamp)
            pygame.image.save(out, args.png)
            print(error or f"wrote {args.png}", flush=True)
            if not args.watch:
                return 1 if error else 0
            while os.path.getmtime(path) == mtime:
                # SDL turns Ctrl+C and kill into a quit event, so look for it while waiting
                if any(ev.type == pygame.QUIT for ev in pygame.event.get()):
                    return 0
                time.sleep(CHECK_S)
            mtime = os.path.getmtime(path)
            bank, error = load_bank()
            last_good = bank or last_good
            stamp = time.strftime("reloaded %H:%M:%S")

    screen = pygame.display.set_mode(SCREEN, pygame.FULLSCREEN if args.fullscreen else 0)
    pygame.display.set_caption("Ant sprite preview")
    scene = build_room() if args.views else build_scene(loops)
    clock = pygame.time.Clock()
    start = time.monotonic()
    next_check = start + CHECK_S
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 0
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q):
                return 0
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.pos[0] > SCREEN[0] - CLOSE_BOX and ev.pos[1] < CLOSE_BOX:
                return 0
        now = time.monotonic()
        if now >= next_check:
            next_check = now + CHECK_S
            m = os.path.getmtime(path)
            if m != mtime:
                mtime = m
                bank, error = load_bank()
                last_good = bank or last_good
                stamp = time.strftime("reloaded %H:%M:%S")
        draw(screen, bank or last_good, now - start, error, font, scene, stamp)
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    sys.exit(main())
