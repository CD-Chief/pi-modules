"""Walking over an entrance: down the near wall, across the back wall, up the far wall
(no pygame). An ant's path is in a.over: the cells still to walk, next one first."""
import heapq

from . import config as C
from .ants import DX, DY, moves, walkable

_SPAN = 4       # columns beside a mouth the path may use, and beside its keep the search box
_ROWS = 8       # rows of the search box above and below the rim


def mouth_at(nest, x):
    """(x0, x1, keep) of the open entrance at column x or right beside it, else None."""
    mouths = [(nest.x0, nest.x1, nest.keep)] if nest.opened else []
    mouths += [(e["x0"], e["x1"], e["keep"]) for e in nest.open_exits()]
    for x0, x1, keep in mouths:
        if x0 - 1 <= x <= x1 + 1:
            return x0, x1, keep
    return None


def _leg(world, start, goal, box):
    """The cheapest cells after start up to goal inside box (lo, hi, top, bottom), or None.
    A straight step costs 10 and a diagonal one 11, so a level row is walked straight."""
    lo, hi, top, bottom = box
    best, came = {start: 0}, {}
    heap = [(0, start)]
    while heap:
        cost, cell = heapq.heappop(heap)
        if cell == goal:
            path = []
            while cell != start:
                path.append(cell)
                cell = came[cell]
            return path[::-1]
        if cost > best[cell]:
            continue
        x, y = cell
        for d in moves(world, x, y):
            nx, ny = x + DX[d], y + DY[d]
            if not (lo <= nx <= hi and top <= ny <= bottom):
                continue
            c = cost + (11 if DX[d] and DY[d] else 10)
            if c < best.get((nx, ny), c + 1):
                best[(nx, ny)] = c
                came[(nx, ny)] = cell
                heapq.heappush(heap, (c, (nx, ny)))
    return None


def plan(col, a):
    """The cells ant a would walk to get across the entrance it is at, or None."""
    world = col.world
    mouth = mouth_at(col.nest, a.x)
    if mouth is None:
        return None
    x0, x1, keep = mouth
    surf = world.surface
    rim = max(surf[x0 - 1], surf[x1 + 1])
    if a.y > rim + C.CROSS_DEEP:
        return None
    left = a.x - (x0 - 1) <= (x1 + 1) - a.x
    row = rim + col.rng.randint(*C.CROSS_DIP)
    run, best = [], []
    for x in range(x0 - _SPAN, x1 + _SPAN + 1):
        if walkable(world, x, row) and row >= surf[x]:
            run.append(x)
            if len(run) > len(best):
                best = list(run)
        else:
            run = []
    if not best:
        return None
    near, far = (best[0], best[-1]) if left else (best[-1], best[0])
    out = keep[1] + 1 if left else keep[0] - 1
    box = (keep[0] - _SPAN, keep[1] + _SPAN, rim - _ROWS, rim + _ROWS)
    path, here = [], (a.x, a.y)
    for goal in ((near, row), (far, row), (out, surf[out] - 1)):
        leg = _leg(world, here, goal, box)
        if leg is None:
            return None
        path += leg
        here = goal
    return path or None


def begin(a, col):
    """Start a crossing. False when there is no way."""
    path = plan(col, a)
    if path is None:
        return False
    a.over = [[x, y] for x, y in path]
    return True


def walk(a, dt, col):
    """True while the ant is crossing. The path is dropped when it is done, when the ant is
    no longer beside its next cell or when the way there is blocked."""
    if a.over is None:
        return False
    if a.over and [a.x, a.y] == a.over[0]:
        del a.over[0]
        if not a.over:                              # across: head on, away from the mouth
            x0, x1 = col.nest.near_entrance(a.x)
            a.heading = 0 if a.x > (x0 + x1) / 2 else 4
    if a.over:
        x, y = a.over[0]
        if max(abs(x - a.x), abs(y - a.y)) == 1:
            moved = a.walk_to(dt, col.world, col.rng, x, y, a.speed)
            if moved is not None or (a.x, a.y) == (x, y):
                return True
    a.over = None
    return False
