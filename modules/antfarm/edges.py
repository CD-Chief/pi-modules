"""Edge layer: the ground at 2 px per cell, each cell split in four quarters whose open or
solid state comes from a smoothed neighbourhood, so edges between open and solid read
rounded. Drawing only; the simulation's cells are unchanged."""
import numpy as np

from . import config as C
from .world import AIR, TUNNEL

LINE = 8                  # material value of wall line pixels; never stored in World.cells
REACH = 3                 # cells around a changed cell whose quarters can change

# Neighbour order for a flipped quarter at (dy, dx): own-side horizontal, vertical,
# diagonal, then the other five.
def _order(dy, dx):
    return ((0, dx), (dy, 0), (dy, dx), (0, -dx), (-dy, 0), (-dy, dx), (dy, -dx), (-dy, -dx))


QUARTERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _shift(a, dy, dx):
    """b[y, x] = a[y + dy, x + dx], edge clamped."""
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    return p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]


def build(cells, shade, x0=0, y0=0, x1=None, y1=None):
    """(mat2, shade2) for the cell box (x0, y0)-(x1, y1), uint8 of shape
    (2*(y1-y0), 2*(x1-x0))."""
    gh, gw = cells.shape
    x1 = gw if x1 is None else x1
    y1 = gh if y1 is None else y1
    P = C.EDGE_PAD
    ys = np.clip(np.arange(y0 - P, y1 + P), 0, gh - 1)
    xs = np.clip(np.arange(x0 - P, x1 + P), 0, gw - 1)
    cel = cells[np.ix_(ys, xs)]
    sha = shade[np.ix_(ys, xs)]
    openm = (cel == AIR) | (cel == TUNNEL)
    of = openm.astype(np.float32)
    p = np.pad(of, 1, mode="edge")
    h, w = of.shape
    blur = sum(p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
               for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    qs = {}
    for dy, dx in QUARTERS:
        s = (9 * blur + 3 * _shift(blur, dy, 0) + 3 * _shift(blur, 0, dx)
             + _shift(blur, dy, dx)) / 16.0
        qs[(dy, dx)] = s > 0.5
    flips = sum((q != openm).astype(np.uint8) for q in qs.values())
    # Four flips: drawn square. Three (a convex corner cell): only the outer corner
    # quarter, the one opposite the quarter that stayed, flips.
    new = {}
    for (dy, dx), q in qs.items():
        opp_stays = qs[(-dy, -dx)] == openm
        ok = (flips <= 2) | ((flips == 3) & opp_stays)
        new[(dy, dx)] = np.where(ok, q, openm)
    qs = new
    nb = {}
    mat2 = np.empty((2 * h, 2 * w), np.uint8)
    shade2 = np.empty((2 * h, 2 * w), np.uint8)
    open2 = np.empty((2 * h, 2 * w), bool)
    for (dy, dx), q in qs.items():
        m = cel.copy()
        s = sha.copy()
        todo = q != openm
        for ny, nx in _order(dy, dx):
            k = (ny, nx)
            if k not in nb:
                nb[k] = (_shift(openm, ny, nx), _shift(cel, ny, nx), _shift(sha, ny, nx))
            no, nm, ns = nb[k]
            hit = todo & (no == q)
            m[hit] = nm[hit]
            s[hit] = ns[hit]
            todo &= ~hit
        r, c = (dy > 0), (dx > 0)
        mat2[r::2, c::2] = m
        shade2[r::2, c::2] = s
        open2[r::2, c::2] = q
    if C.EDGE_LINE:
        solid = ~open2
        near = (_shift(solid, -1, 0) | _shift(solid, 1, 0)
                | _shift(solid, 0, -1) | _shift(solid, 0, 1))
        line = open2 & (mat2 == TUNNEL) & near
        mat2[line] = LINE
        shade2[line] = 0
    i = 2 * P
    return (np.ascontiguousarray(mat2[i:i + 2 * (y1 - y0), i:i + 2 * (x1 - x0)]),
            np.ascontiguousarray(shade2[i:i + 2 * (y1 - y0), i:i + 2 * (x1 - x0)]))


def tiles_for(cells_changed):
    """Tile indices (tx, ty) whose cells lie within REACH cells of any changed cell."""
    T = C.EDGE_TILE
    nx, ny = -(-C.GRID_W // T), -(-C.GRID_H // T)
    out = set()
    for x, y in cells_changed:
        for ty in range(max(0, (y - REACH) // T), min(ny - 1, (y + REACH) // T) + 1):
            for tx in range(max(0, (x - REACH) // T), min(nx - 1, (x + REACH) // T) + 1):
                out.add((tx, ty))
    return out


def tile_box(tx, ty):
    """The cell box (x0, y0, x1, y1) of a tile."""
    T = C.EDGE_TILE
    return tx * T, ty * T, min(C.GRID_W, (tx + 1) * T), min(C.GRID_H, (ty + 1) * T)
