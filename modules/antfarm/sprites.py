"""Ant sprites: text grids, mirrors and quarter turns, baked once into surfaces."""
import pygame

from . import palette
from .ants import DX, DY
from .config import COLORKEY

WORKER_E_TEXT = (
    """
. . . . L . .
T s T . . . B
B B B L B B B
. . . L . L .
""",
    """
. . . L . L .
T s T . . . B
B B B L B B B
. . . . L . .
""",
)

WORKER_NE_TEXT = (
    """
. . . . . B
. . L . B B
. . . B . L
. . L . . .
T s B L . .
B B . . . .
""",
    """
. . . L . B
. . . . B B
. L . B . .
. . L . L .
T s B . . .
B B . . . .
""",
)

QUEEN_E_TEXT = (
    """
. . . . . . L . L . .
. Q S S . . D D . D .
Q Q Q Q Q L D D L D D
. Q Q Q . . D D . D .
. . . . . . . L . . .
""",
    """
. . . . . . . L . . .
. Q S S . . D D . D .
Q Q Q Q Q L D D L D D
. Q Q Q . . D D . D .
. . . . . . L . L . .
""",
)

QUEEN_NE_TEXT = (
    """
. . . . . . D D
. . . . L . L D
. . . . D D . L
. . . . D D . .
. . S L . L . .
. S Q Q . . . .
Q Q Q . . . . .
Q Q . . . . . .
""",
    """
. . . . . L D D
. . . . . . L D
. . . L D D . .
. . . . D D L .
. . S L . . . .
. S Q Q . . . .
Q Q Q . . . . .
Q Q . . . . . .
""",
)

# Fine worker, drawn at the real screen pixels (1 screen px per grid cell, half a world cell).
# A draft for comparing with the 2x worker in tools/sprite_preview.py --compare; the farm does not use it yet.
# Letters as in the worker grids: B body, T thorax, s sheen, L legs, antennae and mandibles.
WORKER_E_FINE_TEXT = (
    """
. . . . L . . . . L . L . L
. T T T . L . . L . L . L .
B s s B B . L T T L B B . .
B B B B B L T T T T B B B L
B B B B B . L T T L B B . .
. B B B . . L . L . L . L .
. . . . . L . L . . L . . L
""",
    """
. . . . . L . L . . L . . L
. T T T . . L . L . L . L .
B s s B B . L T T L B B . .
B B B B B L T T T T B B B L
B B B B B . L T T L B B . .
. B B B . L . . L . L . L .
. . . . L . . . . L . L . L
""",
)

WORKER_NE_FINE_TEXT = (
    """
. . . . . . . . L . . .
. . . . . . . . L . L .
. . . . . . L . B B . .
. . . . . L L B B B L L
. . . . . L . B B . . .
. . . L L T T . L . . .
. . . . . T T L . L . .
. T T B L L . L . . . .
T s s B B . L . . . . .
B B B B B . . . . . . .
B B B B B . . . . . . .
. B B B . . . . . . . .
""",
    """
. . . . . . . . L . . .
. . . . . . . . L . L .
. . . . . . . L B B . .
. . . . L . L B B B L L
. . . L . L . B B . . .
. . . . L T T . L L . .
. . . . . T T L . . . .
. T T B L L . . L . . .
T s s B B L . . . . . .
B B B B B . . . . . . .
B B B B B . . . . . . .
. B B B . . . . . . . .
""",
)

# Fine worker in side profile, legs down, facing east: for floors, walls and ceilings (turned to
# put the legs on the surface). The top view above is for the back wall. Draft, shown by
# tools/sprite_preview.py --views; the farm does not use it yet.
WORKER_SIDE_FINE_TEXT = (
    """
. . . . . . . . . . . . L .
. s s s . . . . . . . L . .
B s s B B . T T T . B B . .
B B B B B L T T T T B B B L
. B B B . . L . L L . . . .
. . . . . L . . L . L . . .
. . . . . L . . L . . L . .
""",
    """
. . . . . . . . . . . . L .
. s s s . . . . . . . L . .
B s s B B . T T T . B B . .
B B B B B L T T T T B B B L
. B B B . . L . L L . . . .
. . . . . . L L . . L . . .
. . . . . . . L . . L . . .
""",
)

WINGS_ITEM_TEXT = """
W W W W . .
. . W W W W
"""


def parse(text):
    return [line.split() for line in text.strip().splitlines()]


def flip_x(g):
    return [row[::-1] for row in g]


def flip_y(g):
    return g[::-1]


def rot_cw(g):
    """Quarter turn clockwise: east becomes south."""
    return [list(row) for row in zip(*g[::-1])]


def rot_ccw(g):
    return [list(row) for row in zip(*g)][::-1]


def eight(e, ne):
    """Grids for directions E, SE, S, SW, W, NW, N, NE."""
    return [e, flip_y(ne), rot_cw(e), flip_x(flip_y(ne)),
            flip_x(e), flip_x(ne), rot_ccw(e), ne]


def side_views(g):
    """Side-profile grids by contact (direction to the surface) and direction of travel.

    g faces east with the legs down. Floor: E, W. Walls: N, S with the legs on the wall side.
    Ceiling: E, W upside down."""
    up = rot_ccw(g)                      # head up, legs to the right
    return {
        ((0, 1), 0): g, ((0, 1), 4): flip_x(g),
        ((1, 0), 6): up, ((1, 0), 2): flip_y(up),
        ((-1, 0), 6): flip_x(up), ((-1, 0), 2): flip_x(flip_y(up)),
        ((0, -1), 0): flip_y(g), ((0, -1), 4): flip_x(flip_y(g)),
    }


def winged(frame):
    g = parse(QUEEN_E_TEXT[0])
    w = len(g[0])
    g = [["."] * w] + [row[:] for row in g] + [["."] * w]
    if frame == 0:
        spans = {1: range(0, 6), 5: range(0, 6)}
    else:
        spans = {1: range(3, 7), 5: range(3, 7), 0: range(4, 9), 6: range(4, 9)}
    for y, xs in spans.items():
        for x in xs:
            g[y][x] = "W"
    return g


def to_surface(grid, colours):
    h, w = len(grid), len(grid[0])
    s = pygame.Surface((w, h))
    s.fill(COLORKEY)
    s.set_colorkey(COLORKEY)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                s.set_at((x, y), colours[ch])
    return s


def place(w, h, x, y, normal):
    """Top left of a sprite box that touches the anchor cell on the side facing the solid."""
    if normal == (0, -1):
        return x - w // 2, y - h + 1
    if normal == (1, 0):
        return x, y - h // 2
    if normal == (-1, 0):
        return x - w + 1, y - h // 2
    return x - w // 2, y - h // 2


def pellet_pos(w, h, left, top, dir):
    """Top left of the 2x2 pellet, just past the head of a sprite box."""
    return (left + w // 2 + DX[dir] * (w // 2 + 1) - 1,
            top + h // 2 + DY[dir] * (h // 2 + 1) - 1)


class SpriteBank:
    def __init__(self, species=None):
        sp = palette.SPECIES[species or palette.ACTIVE_SPECIES]
        wk, qn = sp["worker"], sp["queen"]
        wc = {"B": wk["body"], "T": wk["thorax"], "s": wk["sheen"], "L": wk["leg"]}
        qc = {"Q": qn["body"], "D": qn["dark"], "S": qn["sheen"], "L": wk["leg"],
              "W": sp["wing"]}
        self.worker = []
        self.queen = []
        for f in (0, 1):
            self.worker.append([to_surface(g, wc) for g in
                                eight(parse(WORKER_E_TEXT[f]), parse(WORKER_NE_TEXT[f]))])
            self.queen.append([to_surface(g, qc) for g in
                               eight(parse(QUEEN_E_TEXT[f]), parse(QUEEN_NE_TEXT[f]))])
        self.worker_fine = [[to_surface(g, wc) for g in
                             eight(parse(WORKER_E_FINE_TEXT[f]), parse(WORKER_NE_FINE_TEXT[f]))]
                            for f in (0, 1)]
        self.worker_side_fine = [{k: to_surface(g, wc) for k, g in
                                  side_views(parse(WORKER_SIDE_FINE_TEXT[f])).items()}
                                 for f in (0, 1)]
        self.winged = []
        for side in (0, 1):
            row = []
            for f in (0, 1):
                g = winged(f)
                row.append(to_surface(g if side == 0 else flip_x(g), qc))
            self.winged.append(row)
        self.wings_item = to_surface(parse(WINGS_ITEM_TEXT), qc)
        self.pellet = []
        for c in palette.WORLD["spoil"]:
            p = pygame.Surface((2, 2))
            p.fill(c)
            self.pellet.append(p)

    def sprite_for(self, ant):
        if ant.kind == "queen":
            if ant.winged:
                return self.winged[0 if ant.side > 0 else 1][ant.wing_frame]
            return self.queen[ant.frame][ant.dir]
        return self.worker[ant.frame][ant.dir]
