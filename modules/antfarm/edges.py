"""Edge layer: the ground at 2 px per cell, each cell split in four quarters whose open or
solid state comes from a smoothed neighbourhood, so edges between open and solid read
rounded. Drawing only; the simulation's cells are unchanged."""
import numpy as np

from . import config as C
from .world import AIR, CLAY, DIRT, GRASS, HOLLOW, SPOIL, STONE, TOPSOIL, TUNNEL

LINE = 8                  # material value of wall line pixels; never stored in World.cells
HLINE = 10                # wall line of a sealed hollow; never stored either (9 is HOLLOW)
REACH = 3                 # cells around a changed cell whose quarters can change

# Neighbour order for a flipped quarter at (dy, dx): own-side horizontal, vertical,
# diagonal, then the other five.
def _order(dy, dx):
    return ((0, dx), (dy, 0), (dy, dx), (0, -dx), (-dy, 0), (-dy, dx), (dy, -dx), (-dy, -dx))


QUARTERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _shifter(a):
    """f(dy, dx)[y, x] = a[y + dy, x + dx], edge clamped; pads once."""
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    return lambda dy, dx: p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]


def build(cells, shade, x0=0, y0=0, x1=None, y1=None, fields=None):
    """(mat2, shade2) for the cell box (x0, y0)-(x1, y1), uint8 of shape
    (2*(y1-y0), 2*(x1-x0)). With fields (from blend.make_fields) solid materials are
    merged with a wobbling line and a third array comes back: the colour factor in
    percent per pixel (outline, rim, stone highlight)."""
    gh, gw = cells.shape
    x1 = gw if x1 is None else x1
    y1 = gh if y1 is None else y1
    P = C.EDGE_PAD
    ys = np.clip(np.arange(y0 - P, y1 + P), 0, gh - 1)
    xs = np.clip(np.arange(x0 - P, x1 + P), 0, gw - 1)
    cel = cells[np.ix_(ys, xs)]
    sha = shade[np.ix_(ys, xs)]
    openm = (cel == AIR) | (cel == TUNNEL) | (cel == HOLLOW)
    of = openm.astype(np.float32)
    h, w = of.shape
    sh = _shifter(of)
    blur = sum(sh(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    sb = _shifter(blur)
    qs = {}
    for dy, dx in QUARTERS:
        s = (9 * blur + 3 * sb(dy, 0) + 3 * sb(0, dx) + sb(dy, dx)) / 16.0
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
    so, sc, ss = _shifter(openm), _shifter(cel), _shifter(sha)
    mat2 = np.empty((2 * h, 2 * w), np.uint8)
    shade2 = np.empty((2 * h, 2 * w), np.uint8)
    open2 = np.empty((2 * h, 2 * w), bool)
    for (dy, dx), q in qs.items():
        m = cel.copy()
        s = sha.copy()
        todo = q != openm
        for ny, nx in _order(dy, dx):
            no, nm, ns = so(ny, nx), sc(ny, nx), ss(ny, nx)
            hit = todo & (no == q)
            m[hit] = nm[hit]
            s[hit] = ns[hit]
            todo &= ~hit
        r, c = (dy > 0), (dx > 0)
        mat2[r::2, c::2] = m
        shade2[r::2, c::2] = s
        open2[r::2, c::2] = q
    if C.EDGE_LINE:
        sq = _shifter(~open2)
        near = sq(-1, 0) | sq(1, 0) | sq(0, -1) | sq(0, 1)
        for inside, wall in ((TUNNEL, LINE), (HOLLOW, HLINE)):
            line = open2 & (mat2 == inside) & near
            mat2[line] = wall
            shade2[line] = 0
    fac = None
    if fields is not None:
        fac = _blend(cells, shade, mat2, shade2, fields, x0 - P, y0 - P)
    i = 2 * P
    sl = (slice(i, i + 2 * (y1 - y0)), slice(i, i + 2 * (x1 - x0)))
    out = (np.ascontiguousarray(mat2[sl]), np.ascontiguousarray(shade2[sl]))
    return out if fac is None else out + (np.ascontiguousarray(fac[sl]),)


def build_strips(cells, shade, fields=None, rows=None, out=None):
    """Same result as build() over the whole grid, made one strip of `rows` cell rows
    (default one tile) at a time so the temporary arrays stay small. out: preallocated
    (mat2, shade2, fac2) to fill, else new arrays are made."""
    gh, gw = cells.shape
    rows = rows or C.EDGE_TILE
    if out is None:
        out = (np.empty((2 * gh, 2 * gw), np.uint8), np.empty((2 * gh, 2 * gw), np.uint8),
               np.empty((2 * gh, 2 * gw), np.uint8) if fields is not None else None)
    for y0 in range(0, gh, rows):
        y1 = min(gh, y0 + rows)
        got = build(cells, shade, 0, y0, gw, y1, fields=fields)
        sl = slice(2 * y0, 2 * y1)
        out[0][sl] = got[0]
        out[1][sl] = got[1]
        if fields is not None:
            out[2][sl] = got[2]
    return out


def _solid(m):
    return ((m != AIR) & (m != TUNNEL) & (m != LINE)
            & (m != HOLLOW) & (m != HLINE))


# Hardness: stone is hardest, grass softest.
_RANK = np.zeros(11, np.int8)
for _m, _r in ((STONE, 5), (CLAY, 4), (DIRT, 3), (TOPSOIL, 2), (SPOIL, 1), (GRASS, 0)):
    _RANK[_m] = _r


def _blend(cells, shade, mat2, shade2, fields, cx0, cy0):
    """Merge solid materials in place on the padded edge layer (its first cell is
    (cx0, cy0)) and return the colour factor in percent."""
    wx, wy, tex = fields
    gh, gw = cells.shape
    h2, w2 = mat2.shape
    py = np.clip(2 * cy0 + np.arange(h2), 0, 2 * gh - 1)
    px = np.clip(2 * cx0 + np.arange(w2), 0, 2 * gw - 1)
    ix = np.ix_(py, px)
    sx = np.clip(((px[None, :] + wx[ix]) // 2).astype(np.intp), 0, gw - 1)
    sy = np.clip(((py[:, None] + wy[ix]) // 2).astype(np.intp), 0, gh - 1)
    wm, ws = cells[sy, sx], shade[sy, sx]
    use = _solid(mat2) & _solid(wm)
    mat2[use] = wm[use]
    shade2[use] = ws[use]
    s = _solid(mat2)
    t = s & (mat2 != SPOIL)
    shade2[t] = tex[ix][t]
    # clamp-padded neighbour views; open pixels have rank 0 so they never count as solid
    sm, ss, sr = _shifter(mat2), _shifter(s), _shifter(_RANK[mat2])
    rank = _RANK[mat2]
    edge = np.zeros(s.shape, bool)
    rim = np.zeros(s.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        ns = ss(dy, dx)
        edge |= s & ns & (sm(dy, dx) != mat2) & (rank > sr(dy, dx))
        rim |= s & ~ns
    fac = np.ones(s.shape, np.float32)
    fac[edge] *= C.BLEND_OUTLINE
    fac[rim & (mat2 != GRASS)] *= C.BLEND_RIM
    top = (mat2 == STONE) & (sm(-1, 0) != STONE)
    fac[top] *= C.BLEND_STONE_HI
    return np.rint(fac * 100).astype(np.uint8)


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
