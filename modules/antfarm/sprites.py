"""Ant sprites: text grids, mirrors and quarter turns, baked once into surfaces."""
import math

import pygame

from . import bigprey_look as BPL
from . import palette
from . import config as C
from . import food as FD
from . import store as ST
from .ants import DX, DY
from .brood import callow_level, larva_size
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
# Used by the farm for the back wall (top view).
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
# put the legs on the surface). The top view above is for the back wall.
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

# Fine queen, same letters as the 2x queen: Q gaster, D head and thorax, S sheen, L legs,
# W wings. About 1.6 times the worker's length with a much larger gaster. Drafts; refine
# with tools/sprite_preview.py --views.
QUEEN_E_FINE_TEXT = (
    """
. . . . . . . . . . . . L . . . L . . . . L
. . Q Q Q Q Q . . . . . . L . L . . . . L .
. Q S S S Q Q Q . . . D D . L . . D D L . .
Q Q S S Q Q Q Q Q . L D D D D L D D D D . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
Q Q Q Q Q Q Q Q Q . L D D D D L D D D D . .
. Q Q Q Q Q Q Q . . . D D . L . . D D L . .
. . Q Q Q Q Q . . . . . . L . L . . . . L .
. . . . . . . . . . . . L . . . L . . . . L
""",
    """
. . . . . . . . . . . L . . . L . . . L . .
. . Q Q Q Q Q . . . . . L . . . L . . L . L
. Q S S S Q Q Q . . . D D . L . . D D L . .
Q Q S S Q Q Q Q Q . L D D D D L D D D D . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
Q Q Q Q Q Q Q Q Q . L D D D D L D D D D . .
. Q Q Q Q Q Q Q . . . D D . L . . D D L . .
. . Q Q Q Q Q . . . . . L . . . L . . L . L
. . . . . . . . . . . L . . . L . . . L . .
""",
)

QUEEN_NE_FINE_TEXT = (
    """
. . . . . . . . . . . . . L . . . . .
. . . . . . . . . . . . . L . . . . .
. . . . . . . . . . . . . . . . . . .
. . . . . . . . . L . . D D . D . . .
. . . . . . . . . . . D D D D . . . .
. . . . . . . . . L . D D D D D . L L
. . . . . . L . L L L L D D D D . . .
. . . . . . . . . D D D L D D . . . .
. . . . . . . D D D D D L . . . . . .
. . . . . . . L D D D D L L . L . . .
. . . . . . . L D D D . L . . . . . .
. . . Q Q Q Q L L L D . . . . . . . .
. . Q Q Q Q Q Q . . . . L . . . . . .
. Q S Q Q Q Q Q . . . . . . . . . . .
Q S S Q Q Q Q Q . . . . . . . . . . .
Q S S Q Q Q Q Q . . . . . . . . . . .
Q Q Q Q Q Q Q . . . . . . . . . . . .
Q Q Q Q Q Q . . . . . . . . . . . . .
. Q Q Q Q . . . . . . . . . . . . . .
""",
    """
. . . . . . . . . . . . . . . . . . .
. . . . . . . . . . . L . . . . . . .
. . . . . . . . . . . . L . . . . . .
. . . . . . . . . . . . D D . D . . .
. . . . . . . . L L L D D D D . . . .
. . . . . . . . . . . D D D D D . . .
. . . . . . . . . L L L D D D D L . .
. . . . . . L L . D D D L D D . . L .
. . . . . . . D D D D D L . L . . . .
. . . . . . . L D D D D L . L . . . .
. . . . . . . L D D D . . . L . . . .
. . . Q Q Q Q L L L D L . . . . . . .
. . Q Q Q Q Q Q . . . L . . . . . . .
. Q S Q Q Q Q Q . . . . . . . . . . .
Q S S Q Q Q Q Q . . . . . . . . . . .
Q S S Q Q Q Q Q . . . . . . . . . . .
Q Q Q Q Q Q Q . . . . . . . . . . . .
Q Q Q Q Q Q . . . . . . . . . . . . .
. Q Q Q Q . . . . . . . . . . . . . .
""",
)

QUEEN_SIDE_FINE_TEXT = (
    """
. . . . . . . . . . . . . . . . . . . . L .
. . S S S S . . . . . . . . . . D D . L . .
. Q S S Q Q Q Q . . . D D D D . D D D . . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
Q Q Q Q Q Q Q Q Q . D D D D D . D D . . . .
. Q Q Q Q Q Q Q . . L . L . L . . . . . . .
. . Q Q Q Q . . . L . . L . . L . . . . . .
. . . . . . . . . L . . L . . . L . . . . .
""",
    """
. . . . . . . . . . . . . . . . . . . . L .
. . S S S S . . . . . . . . . . D D . L . .
. Q S S Q Q Q Q . . . D D D D . D D D . . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
Q Q Q Q Q Q Q Q Q . D D D D D . D D . . . .
. Q Q Q Q Q Q Q . . . L . L . L . . . . . .
. . Q Q Q Q . . . . L . L . . L . . . . . .
. . . . . . . . . . L . L . . . L . . . . .
""",
)

QUEEN_WINGED_FINE_TEXT = (
    """
. . . . . . . . . . . . . . . . . . . . . .
. W W W W W W W W W W W . . . . . . . . L .
W W W W S S . . . . . . . . . . D D . L . .
. Q S S Q Q Q Q . . . D D D D . D D D . . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
Q Q Q Q Q Q Q Q Q . D D D D D . D D . . . .
. Q Q Q Q Q Q Q . . L . L . L . . . . . . .
. . Q Q Q Q . . . L . . L . . L . . . . . .
. . . . . . . . . L . . L . . . L . . . . .
""",
    """
. . . . . . . W W W W W W W . . . . . . . .
. . . . . W W W W W W . . . . . . . . . L .
. . S S S S . . . . . . . . . . D D . L . .
. Q S S Q Q Q Q . . . D D D D . D D D . . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
Q Q Q Q Q Q Q Q Q . D D D D D . D D . . . .
. Q Q Q Q Q Q Q . . L . L . L . . . . . . .
. . Q Q Q Q . . . L . . L . . L . . . . . .
. . . . . . . . . L . . L . . . L . . . . .
""",
)

# The winged male (phase 15 block 1), side view facing east, from the approved sheet: a small
# head with a big eye (e), long antennae (A), wings past the gaster.
MALE_FINE_TEXT = (
    """
. . . . . . . . . . . . . . . . A .
. W W W W W W W W W . . . . . A . .
W W W W W W W W . . . . . . A . . .
. M M M . . T T T . . H H A . . . .
M M M M M L T T T T L H e H . . . .
. M M M . . L . L L . . . . . . . .
. . . . . L . . L . L . . . . . . .
. . . . . L . . L . . L . . . . . .
""",
    """
. . . . . . W W W W W W . . . . A .
. . . . W W W W W W . . . . . A . .
. . . . . . . . . . . . . . A . . .
. M M M . . T T T . . H H A . . . .
M M M M M L T T T T L H e H . . . .
. M M M . . L . L L . . . . . . . .
. . . . . . L L . . L . . . . . . .
. . . . . . . L . . L . . . . . . .
""",
)
# Brood, from the approved demo (screen pixels). E egg, e egg shade, G larva, g larva shade,
# k gut, C cocoon, c cocoon shade, M meconium (the larva's waste at one end).
EGG_FINE_TEXT = """
E E
e E
"""

LARVA_FINE_TEXT = (
    """
G G g
g G G
""",
    """
. G G G .
G G k G G
. g G G g
""",
    """
. . G G G . .
. G G k k G .
G G k k G G g
. g G G G g .
""", """
. . . G G G G . . . .
. G G G k k G G G . .
G G G k k k k G G G g
G G G G k k G G G G g
. g G G G G G G G g .
. . g g . . . g g . .
""",
)
# A winged queen's cocoon (phase 15 block 2, sheet option A), clearly bigger than a worker's.
QUEEN_COCOON_FINE_TEXT = """
. . . C C C C C C C . . . .
. C C h h h C C C C C C . .
C C C C C C C C C C C C C M
c C C C C C C C C C C C C M
. c c C C C C C C C C c c .
. . . c c c c c c c c . . .
"""

# Six cocoon shapes (phase 11 block 8): 0 today's, 1 plump, 2 long, 3 young (no dark tip),
# 4 tilted up, 5 tilted down. h light silk.
COCOON_FINE_TEXT = (
    """
. C C C C C C C .
C C C C C C C C M
c C C C C C C C M
. c c c c c c c .
""", """
. . C C C C . .
. C C h C C C .
C C C C C C C M
c C C C C C c M
. c c c c c . .
""", """
. . C C C C C C . .
. C h C C C C C C M
c c C C C C C C c M
. . c c c c c c . .
""", """
. C C C C C C .
C C h C C C C C
c C C C C C C c
. c c c c c c .
""", """
. . . . . C C . .
. . . C C C C C M
. C C h C C C c M
C C C C C c c . .
. c c c . . . . .
""", """
. . C C C . . . .
C C C C C C C . .
c C C h C C C C .
. c c C C C C C M
. . . . c c c c M
""",
)
COCOON_FINE_TEXT0 = COCOON_FINE_TEXT[0]

# The wriggle frame of each larva: the head (left) end one pixel higher, same bottom row.
LARVA_UP_FINE_TEXT = (
    """
G . .
G G g
g G G
""",
    """
G . . . .
G G G G .
G G k G G
. g G G g
""",
    """
G . . . . . .
G . G G G . .
G G G k k G .
G G k k G G g
. g G G G g .
""", """
. . . . . . . . . . .
. G G G G G G . . . .
G G G G k k G G G . .
G G G k k k k G G G g
. G G G k k G G G G g
. g G G G G G G G g .
. . g g . . . g g . .
""",
)

# Nanitic: the first, small workers, 10 pixels long against the worker's 14. Side view from the
# demo; the top views are drafts from the worker's (refine with tools/sprite_preview.py).
NANITIC_SIDE_FINE_TEXT = (
    """
. . . . . . . . . L
. s s . . . . . L .
B s B . T T . B B .
B B B L T T T B B L
. . . . L . L L . .
. . . L . . L . L .
""",
    """
. . . . . . . . . L
. s s . . . . . L .
B s B . T T . B B .
B B B L T T T B B L
. . . . L . L L . .
. . . . L L . . L .
""",
)

NANITIC_E_FINE_TEXT = (
    """
. . . L . . L . L .
B B B . L T L B B .
B s B L T T T B B L
B B B . L T L B B .
. . . L . . L . L .
""",
    """
. . L . . L . . . L
B B B . L T L B B .
B s B L T T T B B L
B B B . L T L B B .
. . L . . L . . . L
""",
)

NANITIC_NE_FINE_TEXT = (
    """
. . . . . . L .
. . . . . L B B
. . . . L . B B
. . . L T T L .
. . . T T . . .
B B B L . L . .
B s B . . . . .
B B B . . . . .
""",
    """
. . . . . . L .
. . . . . . B B
. . . L . L B B
. . . . T T . L
. . L T T L . .
B B B . . . . .
B s B L . . . .
B B B . . . . .
""",
)

# Refuse, from the approved demo (phase 3 block 3). A body on its back, legs up (option A);
# the nanitic's is its side frame 0 flipped the same way, antenna-tip row dropped.
BODY_FINE_TEXT = """
. . . . . L . . L . . L . .
. . . . . L . . L . L . . .
. B B B . . L . L L . . . .
B B B B B L T T T T B B B L
B s s B B . T T T . B B . .
. s s s . . . . . . . L . .
"""

NANITIC_BODY_FINE_TEXT = """
. . . L . . L . L .
. . . . L . L L . .
B B B L T T T B B L
B s B . T T . B B .
. s s . . . . . L .
"""

# The queen's body (phase 3 block 5): her side frame 0 flipped the same way, antenna-tip
# row dropped. Fresh in the queen colours, dried in the dead colours.
QUEEN_BODY_FINE_TEXT = """
. . . . . . . . . L . . L . . . L . . . . .
. . Q Q Q Q . . . L . . L . . L . . . . . .
. Q Q Q Q Q Q Q . . L . L . L . . . . . . .
Q Q Q Q Q Q Q Q Q . D D D D D . D D . . . .
Q Q Q Q Q Q Q Q Q L D D D D D D D D D D D L
. Q S S Q Q Q Q . . . D D D D . D D D . . .
. . S S S S . . . . . . . . . . D D . L . .
"""

CASE_FINE_TEXT = """
. C C C C C . . .
C c . . . c C . .
c C C C C C C C .
. c c c c c c . .
"""

HUSK_FINE_TEXT = """
. R r
R R .
r . .
"""

WINGS_ITEM_FINE_TEXT = """
. W W W W W W . . .
W W W W W W W W W .
. . . W W W W W W W
"""

WINGS_ITEM_TEXT = """
W W W W . .
. . W W W W
"""

# Food on the surface (phase 5 block 1, option B), facing E, bottom row on the ground.
STORE_DROP_FINE_TEXT = """
w H .
H H d
"""

SEED_FINE_TEXT = """
. h S S
s S S s
"""

INSECT_FINE_TEXT = (
    """
. G g G g G k .
G G g G g G G k
g G g G g G g g
. k . k . k . .
""",
    """
. G g G k .
G g G g G k
g G g G g g
. k . k . .
""",
    """
. G k .
G g G k
g g g g
""",
)

HONEYDEW_FINE_TEXT = (
    """
. w H .
w H H H
H H H d
. d d .
""",
    """
. w .
w H d
. d .
""",
    """
w H
H d
""",
)


def food_size(item):
    """0 full, 1 middle, 2 small, from the loads left."""
    f = item["left"] / FD.loads(item["kind"])
    return 0 if f > 2 / 3 else 1 if f > 1 / 3 else 2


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


def edit_grid(base, clear=(), put=(), shift=None):
    """A copy of base with cells cleared, cells set to a letter, and optionally a block of
    cells moved: shift = (rows, cols, dr, dc)."""
    g = [row[:] for row in base]
    h, w = len(g), len(g[0])
    if shift:
        rows, cols, dr, dc = shift
        src = {(r, c): base[r][c] for r in rows for c in cols if base[r][c] != "."}
        for (r, c) in src:
            g[r][c] = "."
        for (r, c), ch in src.items():
            if 0 <= r + dr < h and 0 <= c + dc < w:
                g[r + dr][c + dc] = ch
    for r, c in clear:
        g[r][c] = "."
    for r, c, ch in put:
        g[r][c] = ch
    return g


# Worker pose grids (phase 12 block 1), from the side sprite by small pixel edits.
_POSE_BASE = parse(WORKER_SIDE_FINE_TEXT[0])
_ANT_BASE = ((0, 12), (1, 11))


def _antenna(g, cells):
    return edit_grid(g, clear=_ANT_BASE, put=[(r, c, "L") for r, c in cells])


_FRONT_LEG = ((5, 10), (6, 11))
_C1 = edit_grid(_POSE_BASE, clear=_ANT_BASE + _FRONT_LEG,
                put=((4, 10, "L"), (4, 11, "L"), (4, 12, "L"), (1, 12, "L"), (2, 13, "L")))
_C2 = edit_grid(_POSE_BASE, clear=_ANT_BASE + _FRONT_LEG,
                put=((4, 10, "L"), (4, 11, "L"), (3, 12, "L"), (0, 13, "L"), (1, 13, "L")))
_C3 = edit_grid(_POSE_BASE, clear=_ANT_BASE + _FRONT_LEG + ((3, 13),),
                put=((4, 10, "L"), (4, 11, "L"), (4, 12, "L"), (4, 13, "L"), (1, 12, "L"),
                     (2, 13, "L")))
_REST = edit_grid(_POSE_BASE, clear=[(r, c) for r in (5, 6) for c in range(14)])
_REST = edit_grid(_REST, shift=(range(0, 5), range(0, 14), 2, 0))
_REST = edit_grid(_REST, clear=((2, 12), (3, 11)), put=((3, 10, "L"), (3, 9, "L")))
_REST = edit_grid(_REST, put=((6, 6, "L"), (6, 9, "L")))
_G_DOWN = _antenna(edit_grid(_POSE_BASE, shift=(range(0, 4), range(10, 14), 1, 0)), ())

WORKER_POSE_GRIDS = {
    "up": _antenna(_POSE_BASE, ((0, 11), (1, 11))),
    "fwd": _antenna(_POSE_BASE, ((1, 12), (1, 13))),
    "tap": _antenna(_POSE_BASE, ((2, 13), (4, 13))),
    "c1": _C1, "c2": _C2, "c3": _C3,
    "dip": edit_grid(_C1, shift=(range(0, 4), range(10, 14), 1, 0)),
    "low": _REST,
    "low2": edit_grid(_REST, clear=((3, 9),), put=((2, 10, "L"),)),
    "gdown": _G_DOWN,
}


# Queen pose grids (phase 12 block 2), from the queen side sprite by small pixel edits.
_QBASE = parse(QUEEN_SIDE_FINE_TEXT[0])
_Q_ANT = ((0, 20), (1, 19))
_Q_TIP = edit_grid(_QBASE, shift=(range(1, 7), range(0, 4), 1, 0))
_Q_SQZ = edit_grid(_QBASE, clear=((6, 2), (6, 5), (5, 1)), put=((2, 0, "Q"),))
_Q_C1 = edit_grid(_QBASE, clear=_Q_ANT + ((6, 15), (7, 16)),
                  put=((5, 15, "L"), (5, 16, "L"), (5, 17, "L"), (5, 18, "L"), (1, 20, "L"),
                       (2, 19, "L")))
_Q_C2 = edit_grid(_QBASE, clear=_Q_ANT + ((6, 15), (7, 16)),
                  put=((5, 15, "L"), (5, 16, "L"), (4, 19, "L"), (0, 21, "L"), (1, 21, "L")))
_Q_CDIP = edit_grid(_Q_C1, shift=(range(0, 5), range(16, 22), 1, 0))
QUEEN_POSE_GRIDS = {"q_tip": _Q_TIP, "q_sqz": _Q_SQZ, "q_c1": _Q_C1, "q_c2": _Q_C2,
                    "q_cdip": _Q_CDIP}

# The callow coming out of its cocoon: worker side frames (kicking, standing, antenna up) and
# the same for the small workers (nanitic grids).
_NAN_BASE = parse(NANITIC_SIDE_FINE_TEXT[0])
CALLOW_GRIDS = {
    "base": parse(WORKER_SIDE_FINE_TEXT[0]),
    "walk2": parse(WORKER_SIDE_FINE_TEXT[1]),
    "up": WORKER_POSE_GRIDS["up"],
}
CALLOW_SMALL_GRIDS = {
    "base": _NAN_BASE,
    "walk2": parse(NANITIC_SIDE_FINE_TEXT[1]),
    "up": edit_grid(_NAN_BASE, clear=((0, 9), (1, 8)), put=((0, 8, "L"), (1, 8, "L"))),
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


WINGED_KINDS = ("gyne", "male")


def winged_gaster(g):
    """A top view grid (facing E or NE) with its gaster painted as wing, all but the middle
    line. The gaster is the run of body cells reached from the rearmost (leftmost, lowest) one."""
    body = "QSBs"
    h, w = len(g), len(g[0])
    cells = [(x, y) for y in range(h) for x in range(w) if g[y][x] in body]
    diagonal = h == w
    seen = {min(cells, key=lambda c: (c[0] - c[1] if diagonal else c[0], c[0]))}
    todo = list(seen)
    while todo:
        x, y = todo.pop()
        for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if c in cells and c not in seen:
                seen.add(c)
                todo.append(c)
    across = (lambda c: c[0] + c[1]) if diagonal else (lambda c: c[1])
    mid = round(sum(across(c) for c in seen) / len(seen))
    out = [row[:] for row in g]
    for x, y in seen:
        if across((x, y)) != mid:
            out[y][x] = "W"
    return out


def flyer_grid(text):
    """The body of a winged ant in flight (folded wings off, lower legs tucked), where the
    wings are hinged (x, y) and their length."""
    g = [r for r in parse(text) if r]
    body = [["." if c == "W" or (c == "L" and y > 5) else c for c in row]
            for y, row in enumerate(g)]
    top = next(y for y, row in enumerate(body) if any(c in "TD" for c in row))
    root = next(x for x, c in enumerate(body[top]) if c in "TD") + 1
    return body, (root, top), 12 if any("Q" in row for row in body) else 10


FLYER_PAD = 9
_BEAT_DY, _BEAT_ALPHA = (-7, -2, 4, -2), (190, 200, 110, 200)   # up, level, down, level


def flyer_sprite(text, beat, colours):
    """A winged ant in the air facing east, two wings beating."""
    body, (rx, ry), length = flyer_grid(text)
    base = to_surface(body, colours)
    w, h = base.get_size()
    s = pygame.Surface((w + FLYER_PAD, h + 2 * FLYER_PAD), pygame.SRCALPHA)
    s.blit(base, (FLYER_PAD, FLYER_PAD))
    rx, ry = rx + FLYER_PAD, ry + FLYER_PAD
    dy, alpha = _BEAT_DY[beat], _BEAT_ALPHA[beat]
    wing = colours["W"]
    for k, (ln, off) in enumerate(((length, 0), (length - 3, 2))):
        tip = (rx - ln, ry + dy + off * (1 if dy >= 0 else -1) // 2)
        poly = [(rx, ry), (rx + 1, ry), (tip[0] + 2, tip[1] + (1 if dy < 0 else -1)), tip]
        pygame.draw.polygon(s, tuple(wing) + (alpha - 40 * k,), poly)
        pygame.draw.line(s, (240, 246, 250, alpha), (rx, ry), tip)
    return s


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def dim(c, light):
    return tuple(round(v * light) for v in c)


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
    """Top left of the 3x3 pellet (screen pixels), just past the head of a sprite box."""
    return (left + w // 2 + DX[dir] * (w // 2 + 2) - 1,
            top + h // 2 + DY[dir] * (h // 2 + 2) - 1)


def piece_pos(w, h, left, top, dir, pw, ph):
    """Top left of a carried piece (pw x ph): in the jaws, no lower than the 3x3 pellet."""
    x, y = pellet_pos(w, h, left, top, dir)
    dx, dy = DX[dir], DY[dir]
    return (x if dx > 0 else x + 3 - pw if dx < 0 else x + (3 - pw) // 2,
            y if dy > 0 else y + 3 - ph)


def drop_pos(w, h, left, top, dir):
    """Top left of the 2x2 share drop (one cell), just in front of the head."""
    return (left + w // 2 + DX[dir] * (w // 2 + 1) - 1,
            top + h // 2 + DY[dir] * (h // 2 + 1) - 1)


def carry_pos(w, h, left, top, bw, bh, dir):
    """Top left of a carried body (bw x bh) held ahead of the head and 4 pixels up, for a
    carrier sprite box w x h at (left, top) facing dir; mirrored for W, along N or S on walls."""
    if dir == 0:
        return left + w - 2, top + h - 4 - bh
    if dir == 4:
        return left + 2 - bw, top + h - 4 - bh
    if dir == 6:
        return left + w // 2 - bw // 2, top - bh + 2
    if dir == 2:
        return left + w // 2 - bw // 2, top + h - 2
    return pellet_pos(w, h, left, top, dir)


def place_fine(w, h, x, y, normal):
    """Screen top left of a fine sprite for an ant in cell (x, y), which covers screen pixels
    2x..2x+1, 2y..2y+1. The sprite's edge sits on the surface; on the back wall it is centred."""
    left, top = 2 * x + 1 - w // 2, 2 * y + 1 - h // 2
    if normal == (0, -1):
        top = 2 * y + 2 - h
    elif normal == (0, 1):
        top = 2 * y
    elif normal == (1, 0):
        left = 2 * x
    elif normal == (-1, 0):
        left = 2 * x + 2 - w
    return left, top


# Creature grids (phase 11 block 3), facing east, from the approved sheet.
CREATURE_TEXT = {
    "springtail": """
. . . . a a .
. . a a a a a
a a a a a a .
. l . l . l .
""",
    "woodlouse": """
. . . . . g h g h g h g h g . . . . .
. . . g h g h g h g h g h g h g . . .
. . g h g h g h g h g h g h g h g a .
. g g g g g g g g g g g g g g g g g a
. . l . l . l . l . l . l . l . l . .
""",
    "ladybird": """
. . . . r r r r r . . .
. . r r k r r r k r . .
. r r r r r k r r r w .
. r k r r r r r r k k k
. . r r r r r r r k k .
. . . l . l . . l . . .
""",
    "beetle": """
. . . . . . . b b b b b b b b b . . . . . . . .
. . . . . b s s b b b b b b b b b b . . . . . .
. . . b b b b s s b b b b b b b b b b . t t . .
. . b b b b b b b b b b b b b b b b b t t t t a
. . . b b b b b b b b b b b b b b b b . t t . .
. . . . l . . l . . . l . . . l . . l . . . . .
. . . l . . . l . . . . l . . . l . . l . . . .
""",
}


# The hunting spider's body facing east, one letter per frame px (phase 16 block 1).
SPIDER_TEXT = """
...bbbbb..............
.bbbtbtbbb............
bbtbbbbbtbb...hhhhh...
bbbbtbtbbbbb.hhsssshh.
bbtbbbbbtbbbhhhhhhhhek
.bbbbbbbbbb.hhsssshhhh
..uuuuuuuu...uuuuuuup.
....uuuu...........pp.
"""
SPIDER_PAD = 64          # side of the square the body is tilted in, round the hip point


def spider_body_sprite(light, left, tilt):
    """(sprite, dx, dy): the body and where its corner lies from the hip point. tilt is in
    degrees, anticlockwise."""
    rows = SPIDER_TEXT.strip().splitlines()
    w = max(map(len, rows))
    g = [list(r.ljust(w, ".")) for r in rows]
    if left:
        g = flip_x(g)
    cols = {k: dim(v, light) for k, v in palette.SPIDER.items()}
    s = to_surface(g, cols)
    cx = C.SPIDER_LOOK["centre"]
    cx, cy = w - 1 - cx if left else cx, C.SPIDER_LOOK["hip_row"]
    if not tilt:
        return s, -cx, -cy
    pad = pygame.Surface((SPIDER_PAD, SPIDER_PAD), pygame.SRCALPHA)
    pad.blit(s, (SPIDER_PAD // 2 - cx, SPIDER_PAD // 2 - cy))
    s = pygame.transform.rotate(pad, tilt)
    return s, -(s.get_width() // 2), -(s.get_height() // 2)


# The digging beetle (phase 16 block 4), look A, facing east; legs are drawn by code.
BEETLE_TEXT = """
..........vvvvvvvvvv................
......vvvvssssssssssvvv.............
...vvvbbssbbbbbbbbbbbbbvv.vvvv......
.vvbbbbbbbbbbbbbbbbbbbbbbbvbbssv.hhh.
vbbbbbbbbbbbbbbbbbbbbbbbbbvbbbbbhhhhj
vbbbbbbbbbbbbbbbbbbbbbbbbbvbbbbbhhhh.
.vvbbbbbbbbbbbbbbbbbbbbvv.vbbbv.hhhj
...uuuuuuuuuuuuuuuuuuuu....uuu......
"""
BEETLE_HIPS = (13, 21, 29)
BEETLE_PAD = 64          # side of the square the body is tilted in


def beetle_sprite(light, left, step, tilt):
    """The beetle on a square surface, its middle at the surface's middle. step picks the leg
    frame; tilt is in degrees, anticlockwise, applied after mirroring."""
    rows = BEETLE_TEXT.strip().splitlines()
    w, h = max(map(len, rows)), len(rows)
    x0, y0 = BEETLE_PAD // 2 - w // 2, BEETLE_PAD // 2 - h // 2 - 1
    cols = {k: dim(v, light) for k, v in palette.INTRUDER.items()}
    leg = cols["leg"]
    s = pygame.Surface((BEETLE_PAD, BEETLE_PAD))
    s.fill(COLORKEY)
    for n, hx in enumerate(BEETLE_HIPS):
        for side in (0, 1):                 # near and far legs, a tripod at a time
            sw = 3 if (n + side + step) % 2 else -3
            lean = (n - 1) * 3
            hip = (x0 + hx + side, y0 + h - 2)
            knee = (hip[0] + lean + sw // 2, hip[1] - 1 + side)
            pygame.draw.line(s, leg, hip, knee)
            pygame.draw.line(s, leg, knee, (knee[0] + lean // 3 + sw // 2, y0 + h + 3))
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != ".":
                s.set_at((x0 + i, y0 + j), cols[c])
    hx = x0 + w - 3
    for i in range(6):                      # antenna
        s.set_at((hx + i - 1, y0 + 2 - (i + step) // 3), leg)
    if left:
        s = pygame.transform.flip(s, True, False)
    s.set_colorkey(COLORKEY)
    if tilt:
        s = pygame.transform.rotate(s, tilt)
        s.set_colorkey(COLORKEY)
    return s


def _creature_base(kind, pad_top):
    g = parse(CREATURE_TEXT[kind])
    return [["."] * len(g[0]) for _ in range(pad_top)] + g


def _legs(g, row_cells):
    """g with the leg pixels ('l') of the given rows replaced by the given cells."""
    rows = {r for r, _ in row_cells}
    out = edit_grid(g, clear=[(r, c) for r in rows for c in range(len(g[0])) if g[r][c] == "l"])
    return edit_grid(out, put=[(r, c, "l") for r, c in row_cells])


# Creature pose grids (phase 12 block 3), from docs/design/phase-12-anim-sheet-3.py; padded
# with empty top rows so every pose of a kind has the same size.
_SP0 = _creature_base("springtail", 1)
_WL0 = _creature_base("woodlouse", 1)
_WL1 = _legs(_WL0, [(5, c) for c in range(3, 18, 2)])
_WL_UP = ((3, 17), (4, 18)), ((2, 17, "a"), (3, 18, "a"))
_LB0 = _creature_base("ladybird", 2)
_LB_LIFT = edit_grid(_LB0, shift=(range(3, 7), range(1, 4), -1, 0))
_LB_OPEN = edit_grid(_LB0, shift=(range(3, 7), range(1, 4), -2, 0))
_BT0 = _creature_base("beetle", 1)
_BT1 = _legs(_BT0, ((6, 5), (6, 8), (6, 12), (6, 16), (6, 19), (7, 4), (7, 8), (7, 11),
                    (7, 15), (7, 18)))
_BT_UP = ((4, 23),), ((3, 23, "a"), (2, 23, "a"))
_BT_DN = ((4, 23),), ((5, 23, "a"),)

CREATURE_POSE_GRIDS = {
    "springtail": {
        "base": _SP0,
        "walk": _legs(_SP0, ((4, 2), (4, 4), (4, 6))),
        "ant": edit_grid(_SP0, put=((0, 6, "a"),)),
        "crouch": edit_grid(_SP0, clear=[(4, c) for c in range(7)],
                            shift=(range(0, 4), range(0, 7), 1, 0)),
    },
    "woodlouse": {
        "base": _WL0,
        "walk": _WL1,
        "up": edit_grid(_WL0, clear=_WL_UP[0], put=_WL_UP[1]),
        "walk_up": edit_grid(_WL1, clear=_WL_UP[0], put=_WL_UP[1]),
    },
    "ladybird": {
        "base": _LB0,
        "walk": _legs(_LB0, ((7, 4), (7, 6), (7, 9))),
        "lift": edit_grid(_LB_LIFT, put=((5, 0, "v"), (6, 0, "v"))),
        "open": edit_grid(_LB_OPEN, put=((4, 0, "v"), (5, 0, "v"), (6, 0, "v"), (5, 1, "v"),
                                         (6, 1, "v"))),
    },
    "beetle": {
        "base": _BT0,
        "walk": _BT1,
        "up": edit_grid(_BT0, clear=_BT_UP[0], put=_BT_UP[1]),
        "dn": edit_grid(_BT0, clear=_BT_DN[0], put=_BT_DN[1]),
        "walk_up": edit_grid(_BT1, clear=_BT_UP[0], put=_BT_UP[1]),
        "walk_dn": edit_grid(_BT1, clear=_BT_DN[0], put=_BT_DN[1]),
    },
}


def creature_sprite(kind, light=1.0, left=False, up=False, frame=None):
    """A creature scaled once to CREATURE_WIDTHS (nearest neighbour); cached by the bank.
    frame names a pose grid (padded, same size for every pose of a kind); None is today's."""
    g = CREATURE_POSE_GRIDS[kind][frame] if frame else parse(CREATURE_TEXT[kind])
    if left:
        g = flip_x(g)
    if up:
        g = rot_ccw(g)
    cols = {k: dim(v, light) for k, v in palette.CREATURE[kind].items()}
    s = to_surface(g, cols)
    w = C.CREATURE_WIDTHS[kind]
    if up:      # the length runs up the page
        return pygame.transform.scale(s, (max(1, round(s.get_width() * w / s.get_height())), w))
    return pygame.transform.scale(s, (w, max(1, round(s.get_height() * w / s.get_width()))))


def prey_part_sprite(kind, i, dead, light):
    """Segment i (tail 0) of a big prey; a dead one is duller."""
    n = BPL.SHAPES[kind][0]
    w, h = BPL.size(kind, i)
    cols = {k: dim(v, light * (0.8 if dead else 1.0)) for k, v in palette.BIG_PREY[kind].items()}
    top, body = cols["top"], cols["body"]
    if i == n - 1:
        top = body = cols["head"]
    elif kind == "worm" and i in BPL.WORM_BAND:
        top = body = cols["mark"]
    s = pygame.Surface((w, h))
    s.fill(COLORKEY)
    s.set_colorkey(COLORKEY)
    pygame.draw.ellipse(s, cols["under"], (0, 0, w, h))
    pygame.draw.ellipse(s, body, (0, 0, w, h - 1))
    pygame.draw.line(s, top, (1, 1), (w - 2, 1))
    if kind == "caterpillar" and i % 2 and i < n - 1:
        s.set_at((w // 2, h // 2), cols["mark"])
    if kind == "grub" and i == 0:
        pygame.draw.line(s, cols["mark"], (1, h // 2), (w - 2, h // 2))
    return s


def _belly(r, gold):
    """A round belly of radius r, lit from the upper left. gold: rim to shine."""
    s = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            d = math.hypot(x, y)
            if d > r + .3:
                continue
            li = (-x * .5 - y * .8) / r
            s.set_at((x + r, y + r), gold[0] if d > r - .8 else gold[1] if li < -.35
                     else gold[2] if li < .3 else gold[3])
    if r >= 4:
        s.fill(gold[4], (r - r // 2, r - r // 2 - 1, 2, 1))
    return s


class SpriteBank:
    """Fine sprites (screen pixels) for the farm. The old 2x grids stay for the preview's --compare."""

    def __init__(self, species=None):
        sp = palette.SPECIES[species or palette.ACTIVE_SPECIES]
        wk, qn = sp["worker"], sp["queen"]
        wc = {"B": wk["body"], "T": wk["thorax"], "s": wk["sheen"], "L": wk["leg"]}
        qc = {"Q": qn["body"], "D": qn["dark"], "S": qn["sheen"], "L": wk["leg"],
              "W": sp["wing"]}
        self.worker_top, self.worker_side = [], []
        self.queen_top, self.queen_side = [], []
        for f in (0, 1):
            self.worker_top.append([to_surface(g, wc) for g in eight(
                parse(WORKER_E_FINE_TEXT[f]), parse(WORKER_NE_FINE_TEXT[f]))])
            self.worker_side.append({k: to_surface(g, wc) for k, g in
                                     side_views(parse(WORKER_SIDE_FINE_TEXT[f])).items()})
            self.queen_top.append([to_surface(g, qc) for g in eight(
                parse(QUEEN_E_FINE_TEXT[f]), parse(QUEEN_NE_FINE_TEXT[f]))])
            self.queen_side.append({k: to_surface(g, qc) for k, g in
                                    side_views(parse(QUEEN_SIDE_FINE_TEXT[f])).items()})
        # Winged queens and males (phase 15 block 1); not dimmed by light, like the ants.
        qw = {**qc, "T": wk["thorax"]}
        mc = {**sp["male"], "T": wk["thorax"], "L": wk["leg"], "W": sp["wing"]}
        mt = {"B": mc["M"], "s": mc["H"], "T": mc["T"], "L": mc["L"], "W": mc["W"]}
        self.winged_text = {"gyne": (QUEEN_WINGED_FINE_TEXT, qw), "male": (MALE_FINE_TEXT, mc)}
        self.winged_side = {kind: [{k: to_surface(g, c) for k, g in
                                    side_views(parse(text[f])).items()} for f in (0, 1)]
                            for kind, (text, c) in self.winged_text.items()}
        self.winged_top = {
            kind: [[to_surface(g, c) for g in eight(winged_gaster(parse(e[f])),
                                                    winged_gaster(parse(ne[f])))]
                   for f in (0, 1)]
            for kind, e, ne, c in (("gyne", QUEEN_E_FINE_TEXT, QUEEN_NE_FINE_TEXT, qc),
                                   ("male", WORKER_E_FINE_TEXT, WORKER_NE_FINE_TEXT, mt))}
        self._flyers = {}
        # The 2x sprites, for the preview's --compare only; the farm does not draw them.
        self.worker = [[to_surface(g, wc) for g in eight(
            parse(WORKER_E_TEXT[f]), parse(WORKER_NE_TEXT[f]))] for f in (0, 1)]
        self.queen = [[to_surface(g, qc) for g in eight(
            parse(QUEEN_E_TEXT[f]), parse(QUEEN_NE_TEXT[f]))] for f in (0, 1)]
        self.worker_fine, self.worker_side_fine = self.worker_top, self.worker_side
        self.worker_pose = {name: {k: to_surface(g, wc) for k, g in side_views(grid).items()}
                            for name, grid in WORKER_POSE_GRIDS.items()}
        self.queen_pose = {name: {k: to_surface(g, qc) for k, g in side_views(grid).items()}
                           for name, grid in QUEEN_POSE_GRIDS.items()}
        cc = {"B": wk["callow"]["body"], "T": wk["callow"]["thorax"],
              "s": wk["callow"]["sheen"], "L": wk["callow"]["leg"]}
        self.callow_side = {name: {k: to_surface(g, cc) for k, g in side_views(grid).items()}
                            for name, grid in CALLOW_GRIDS.items()}
        self.callow_small = {name: {k: to_surface(g, cc) for k, g in side_views(grid).items()}
                             for name, grid in CALLOW_SMALL_GRIDS.items()}
        self.winged = []
        for side in (0, 1):
            row = []
            for f in (0, 1):
                g = parse(QUEEN_WINGED_FINE_TEXT[f])
                row.append(to_surface(g if side == 0 else flip_x(g), qc))
            self.winged.append(row)
        self.wings_item = to_surface(parse(WINGS_ITEM_FINE_TEXT), qc)
        # Nanitics: top and side sets per callow level, the last level in the normal colours.
        cal = wk["callow"]
        self.nanitic_top, self.nanitic_side = [], []
        for lv in range(C.CALLOW_LEVELS):
            t = lv / (C.CALLOW_LEVELS - 1)
            nc = {"B": mix(cal["body"], wk["body"], t), "T": mix(cal["thorax"], wk["thorax"], t),
                  "s": mix(cal["sheen"], wk["sheen"], t), "L": mix(cal["leg"], wk["leg"], t)}
            self.nanitic_top.append([[to_surface(g, nc) for g in eight(
                parse(NANITIC_E_FINE_TEXT[f]), parse(NANITIC_NE_FINE_TEXT[f]))] for f in (0, 1)])
            self.nanitic_side.append([{k: to_surface(g, nc) for k, g in
                                       side_views(parse(NANITIC_SIDE_FINE_TEXT[f])).items()}
                                      for f in (0, 1)])
        # Brood per light level (index round(light * LIGHT_LEVELS)), so the pile dims at night.
        br = sp["brood"]
        bc = {"E": br["egg"], "e": br["egg_shade"], "G": br["larva"], "g": br["larva_shade"],
              "k": br["gut"], "C": br["cocoon"], "c": br["cocoon_shade"], "M": br["meconium"]}
        grids = {"egg": parse(EGG_FINE_TEXT)}
        for i, t in enumerate(LARVA_FINE_TEXT):
            grids[("larva", i)] = parse(t)
            grids[("larva_up", i)] = parse(LARVA_UP_FINE_TEXT[i])
        self.brood_grids = grids
        self.brood = []
        for lv in range(C.LIGHT_LEVELS + 1):
            d = lv / C.LIGHT_LEVELS
            lc = {k: dim(v, d) for k, v in bc.items()}
            row = {k: to_surface(g, lc) for k, g in grids.items()}
            for k, g in list(grids.items()):
                if k != "egg":
                    row[(k[0], k[1], True)] = to_surface(flip_x(g), lc)
            for i in range(len(LARVA_FINE_TEXT)):
                row[("larva", i, False)] = row[("larva", i)]
                row[("larva_up", i, False)] = row[("larva_up", i)]
            for si, t in enumerate(COCOON_FINE_TEXT):
                g = parse(t)
                for fl in (False, True):
                    gg = flip_x(g) if fl else g
                    for ti, tone in enumerate(C.COCOON_TONES):
                        base = mix(br["cocoon"], br["cocoon_shade"], tone)
                        cc = {"C": base, "c": mix(br["cocoon_shade"], (120, 95, 65), tone * 0.5),
                              "h": mix(base, (255, 250, 235), 0.35), "M": br["meconium"]}
                        row[("pupa", si, fl, ti)] = to_surface(
                            gg, {k: dim(v, d) for k, v in cc.items()})
            queen = parse(QUEEN_COCOON_FINE_TEXT)
            for fl in (False, True):
                for ti, tone in enumerate(C.COCOON_TONES):
                    base = mix(br["cocoon"], br["cocoon_shade"], tone)
                    cc = {"C": base, "c": mix(br["cocoon_shade"], (120, 95, 65), tone * 0.5),
                          "h": mix(base, (255, 250, 235), 0.35), "M": br["meconium"]}
                    row[("pupa_queen", fl, ti)] = to_surface(
                        flip_x(queen) if fl else queen, {k: dim(v, d) for k, v in cc.items()})
            self.brood.append(row)
        # The cocoon an emerging callow leaves, at full light (the case is refuse["case"]).
        self.emerge_cocoon = to_surface(parse(COCOON_FINE_TEXT0), bc)
        self.emerge_case = None          # set below, once the refuse sprites exist
        self.pellet = []
        for c in palette.WORLD["spoil"]:
            p = pygame.Surface((3, 3))
            p.fill(c)
            self.pellet.append(p)
        # A forager's prey bit, per light level like the brood.
        self.prey = []
        for lv in range(C.LIGHT_LEVELS + 1):
            p = pygame.Surface((3, 3))
            p.fill(dim(palette.WORLD["prey"], lv / C.LIGHT_LEVELS))
            self.prey.append(p)

        self.pieces = {}            # drawn pieces of food, see piece()
        self.honeypots = {}         # {(belly radius, light level): (surface, middle column)}
        self.pot_gold = palette.WORLD["pot"]
        # Food on the surface and a carried seed, per light level.
        W_ = palette.WORLD
        fc = {"S": W_["seed"], "s": W_["seed_shade"], "h": W_["seed_hi"],
              "G": W_["grub"], "g": W_["grub_shade"], "k": W_["grub_dark"],
              "H": W_["honeydew"], "d": W_["honeydew_shade"], "w": W_["honeydew_hi"]}
        fgrids = {("seed", 0): parse(SEED_FINE_TEXT), ("drop", 0): parse(STORE_DROP_FINE_TEXT)}
        for i in range(3):
            fgrids[("insect", i)] = parse(INSECT_FINE_TEXT[i])
            fgrids[("honeydew", i)] = parse(HONEYDEW_FINE_TEXT[i])
        self.food = []
        self.seed_pellet = []
        self.share_drop = []        # 1 cell (2x2 px) of honeydew between two mouths (phase 9)
        self.water_drop = []        # the same size, at the mouth of a drinking ant
        for lv in range(C.LIGHT_LEVELS + 1):
            p = pygame.Surface((2, 2))
            p.fill(dim(palette.WATER["top"], lv / C.LIGHT_LEVELS))
            self.water_drop.append(p)
            lfc = {k: dim(v, lv / C.LIGHT_LEVELS) for k, v in fc.items()}
            self.food.append({k: to_surface(g, lfc) for k, g in fgrids.items()})
            p = pygame.Surface((3, 2))
            p.fill(lfc["S"])
            self.seed_pellet.append(p)
            p = pygame.Surface((2, 2))
            p.fill(lfc["H"])
            self.share_drop.append(p)

        # Refuse: fresh bodies in the ant colours (not dimmed, like ants), E and W, worker and
        # nanitic; dried bodies, cases and husks per light level like the brood.
        dead, cs, hk = sp["dead"], sp["case"], sp["husk"]
        dc = {"B": dead["body"], "T": dead["thorax"], "s": dead["sheen"], "L": dead["leg"]}
        rc = {"C": cs["case"], "c": cs["case_shade"], "R": hk["husk"], "r": hk["husk_shade"]}
        body = {False: parse(BODY_FINE_TEXT), True: parse(NANITIC_BODY_FINE_TEXT)}
        self.body_grids = body
        self.body_fresh = {(sm, d): to_surface(g if d == 0 else flip_x(g), wc)
                           for sm, g in body.items() for d in (0, 4)}
        qb = parse(QUEEN_BODY_FINE_TEXT)
        self.queen_body_fresh = {d: to_surface(qb if d == 0 else flip_x(qb), qc) for d in (0, 4)}
        qdc = {"Q": dead["body"], "D": dead["thorax"], "S": dead["sheen"], "L": dead["leg"]}
        self.refuse = []
        for lv in range(C.LIGHT_LEVELS + 1):
            k = lv / C.LIGHT_LEVELS
            ldc = {c: dim(v, k) for c, v in dc.items()}
            lqc = {c: dim(v, k) for c, v in qdc.items()}
            lrc = {c: dim(v, k) for c, v in rc.items()}
            level = {("dry", sm, d): to_surface(g if d == 0 else flip_x(g), ldc)
                     for sm, g in body.items() for d in (0, 4)}
            for d in (0, 4):
                level[("dry_queen", d)] = to_surface(qb if d == 0 else flip_x(qb), lqc)
            level["case"] = to_surface(parse(CASE_FINE_TEXT), lrc)
            level["husk"] = to_surface(parse(HUSK_FINE_TEXT), lrc)
            self.refuse.append(level)
        self.emerge_case = self.refuse[C.LIGHT_LEVELS]["case"]

    def refuse_sprite(self, item, light=1.0):
        lv = max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))
        k = item["kind"]
        if k == "body" and item.get("queen", False):
            d = 4 if item.get("dir", 0) == 4 else 0
            if item.get("t", 0.0) < C.DRY_D * C.LIFE_DAY_S:
                return self.queen_body_fresh[d]
            return self.refuse[lv][("dry_queen", d)]
        if k == "body":
            key = (bool(item.get("small", False)), 4 if item.get("dir", 0) == 4 else 0)
            if item.get("t", 0.0) < C.DRY_D * C.LIFE_DAY_S:
                return self.body_fresh[key]
            return self.refuse[lv][("dry",) + key]
        return self.refuse[lv][k]

    def food_sprite(self, item, light=1.0):
        lv = max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))
        k = item["kind"]
        return self.food[lv][(k, 0 if k == "seed" else food_size(item))]

    def honeypot(self, r, light=1.0):
        """(surface, middle column) of a hanging honeypot ant, head up, with a belly of
        radius r: the wall sprite without its gaster, the belly dimmed by the light."""
        lv = max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))
        hit = self.honeypots.get((r, lv))
        if hit is None:
            ant = self.worker_side[0][((-1, 0), 6)]
            w, h = ant.get_size()
            s = pygame.Surface((max(w, 2 * r + 1) + 2, h - 5 + 2 * r + 1), pygame.SRCALPHA)
            mid = s.get_width() // 2
            s.blit(ant, (mid - 3, 0), (0, 0, w, h - 5))
            s.blit(_belly(r, [dim(c, lv / C.LIGHT_LEVELS) for c in self.pot_gold]),
                   (mid - r, h - 5))
            hit = self.honeypots[(r, lv)] = (s, mid)
        return hit

    def honey_drop(self, light=1.0):
        """A drop of stored honeydew."""
        return self.food[max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))][("drop", 0)]

    def piece(self, piece, light=1.0):
        """What is left of a piece of seed or prey (store.py), the same lying and carried."""
        lv = max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))
        kind, cols = piece["kind"], ST.columns(piece)
        key = (kind, 0 if kind == "seed" else piece["look"], cols, lv)
        s = self.pieces.get(key)
        if s is None:
            if len(self.pieces) >= C.PIECE_SPRITES:
                del self.pieces[next(iter(self.pieces))]
            colours = {k: dim(v, lv / C.LIGHT_LEVELS) for k, v in palette.PIECES[kind].items()}
            s = self.pieces[key] = to_surface(ST.rows(kind, key[1], cols), colours)
        return s

    @staticmethod
    def brood_key(item, up=False):
        """Cache key of an item's sprite: its stage, shape, side and tone (look keys missing
        give today's sprite); up is the larva's wriggle frame."""
        st = item["stage"]
        if st == "larva":
            return ("larva_up" if up else "larva", larva_size(item), bool(item.get("flip", False)))
        if st == "pupa":
            if item.get("caste") == "queen":
                return ("pupa_queen", bool(item.get("flip", False)), item.get("tone", 0))
            return ("pupa", item.get("shape", 0), bool(item.get("flip", False)),
                    item.get("tone", 0))
        return st

    def brood_sprite(self, item, light=1.0, up=False):
        lv = max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))
        return self.brood[lv][self.brood_key(item, up)]

    def prey_sprite(self, light=1.0):
        return self.prey[max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))]

    def carried(self, ant, light=1.0):
        """The 3x3 pellet an ant carries, or None: an int is a spoil shade, "prey" the
        prey bit, "seed" a 3x2 seed pellet, "crop" (food in the crop) nothing."""
        c = ant.carrying
        if c is None or c == "crop" or c in ("body", "body_s", "pupa", "brood"):
            return None
        load = getattr(ant, "load", None)
        if c in ("seed", "prey") and load is not None:
            left = ant.prey_left if ant.prey_left > 0 else load["left"]
            return self.piece(dict(load, left=left), light)
        if c == "prey":
            return self.prey_sprite(light)
        if c == "seed":
            return self.seed_pellet[max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))]
        if c in ("case", "husk"):
            return self.refuse_sprite({"kind": c}, light)
        return self.pellet[c]

    def creature(self, kind, light=1.0, left=False, up=False, frame=None):
        key = (kind, round(light * C.LIGHT_LEVELS), left, up)
        if frame:
            key += (frame,)
        cache = self.__dict__.setdefault("_creature", {})
        if key not in cache:
            cache[key] = creature_sprite(kind, key[1] / C.LIGHT_LEVELS, left, up, frame)
        return cache[key]

    def spider_body(self, light, left, tilt):
        """The spider's body (spider_body_sprite), cached for the current light level only."""
        lv = round(light * C.LIGHT_LEVELS)
        if lv != self.__dict__.get("_spider_lv"):
            self._spider_lv, self._spider = lv, {}
        key = (left, tilt)
        if key not in self._spider:
            self._spider[key] = spider_body_sprite(lv / C.LIGHT_LEVELS, left, tilt)
        return self._spider[key]

    def intruder(self, light, left, step, tilt):
        """The beetle (beetle_sprite), tilted in steps of 15 degrees, cached for the current
        light level only."""
        lv = round(light * C.LIGHT_LEVELS)
        if lv != self.__dict__.get("_beetle_lv"):
            self._beetle_lv, self._beetle = lv, {}
        key = (left, step, round(tilt / 15) * 15)
        if key not in self._beetle:
            self._beetle[key] = beetle_sprite(lv / C.LIGHT_LEVELS, *key)
        return self._beetle[key]

    def prey_part(self, kind, i, dead, light):
        """One segment of a big prey, cached for the current light level only."""
        lv = round(light * C.LIGHT_LEVELS)
        if lv != self.__dict__.get("_prey_lv"):
            self._prey_lv, self._prey_parts = lv, {}
        key = (kind, i, dead)
        if key not in self._prey_parts:
            self._prey_parts[key] = prey_part_sprite(kind, i, dead, lv / C.LIGHT_LEVELS)
        return self._prey_parts[key]

    def flyer(self, kind, left, beat):
        """A winged ant in the air, built once per kind, side and beat."""
        key = (kind, left, beat)
        s = self._flyers.get(key)
        if s is None:
            text, colours = self.winged_text[kind]
            s = flyer_sprite(text[0], beat, colours)
            s = self._flyers[key] = pygame.transform.flip(s, True, False) if left else s
        return s

    def climb_sprite(self, ant, up):
        """A climber on the left of its stem: the wall sprite with the solid on its right,
        facing N going up (or milking) and S coming down."""
        kind = getattr(ant, "kind", None)
        if kind in WINGED_KINDS:
            side = self.winged_side[kind]
        elif getattr(ant, "small", False):
            side = self.nanitic_side[callow_level(ant.age)]
        else:
            side = self.worker_side
        return side[ant.frame % len(side)][((1, 0), 6 if up else 2)]

    def drop(self, ant, light=1.0):
        """The drop at the mouth: water while drinking, honeydew in a food share, else None."""
        lv = max(0, min(C.LIGHT_LEVELS, round(light * C.LIGHT_LEVELS)))
        if ant.sip > 0:
            return self.water_drop[lv]
        if ant.share_t <= 0 or not ant.share_food:
            return None
        return self.share_drop[lv]

    def carried_body(self, ant):
        """A fresh body (ant colours) facing the carrier's way, or None."""
        c = ant.carrying
        if c not in ("body", "body_s"):
            return None
        return self.body_fresh[(c == "body_s", 4 if self.facing(ant) == 4 else 0)]

    def carried_pupa(self, ant, light=1.0):
        """The cocoon at the light level when the ant carries a pupa, or None."""
        if ant.carrying == "pupa":
            return self.brood_sprite(ant.held if ant.held is not None else {"stage": "pupa"}, light)
        if ant.carrying == "brood" and ant.held is not None:
            return self.brood_sprite(ant.held, light)
        return None

    def facing(self, ant):
        """Direction the drawn sprite faces: E or W on floors and ceilings, N or S on walls,
        the ant's dir on the back wall. Call after sprite_for (which updates the facings)."""
        if ant.kind == "queen" and ant.winged:
            return 0 if ant.side > 0 else 4
        nx, ny = ant.normal
        if nx == 0 and ny == 0:
            return ant.dir
        if nx == 0:
            return 0 if getattr(ant, "hface", 1) > 0 else 4
        return 2 if getattr(ant, "vface", -1) > 0 else 6

    def callow_sprite(self, ant, name, face):
        """The callow frame (base, walk2, up) of a worker coming out, on a floor."""
        nx, ny = ant.normal
        grids = self.callow_small if getattr(ant, "small", False) else self.callow_side
        return grids[name][((-nx, -ny), face)]

    def sprite_for(self, ant, pose=None, face=None):
        """Side profile when touching a floor, wall or ceiling, top view on the back wall.

        pose names a worker pose grid (side views only); face 0 or 4 overrides the facing on
        a floor or ceiling."""
        override = face
        queen = ant.kind == "queen"
        if queen and ant.winged:
            return self.winged[0 if ant.side > 0 else 1][ant.wing_frame]
        nx, ny = ant.normal
        d = ant.dir
        if ant.kind in WINGED_KINDS:
            top, side = self.winged_top[ant.kind], self.winged_side[ant.kind]
            pose = None
        elif getattr(ant, "small", False):
            lv = callow_level(ant.age)
            top, side = self.nanitic_top[lv], self.nanitic_side[lv]
        else:
            top = self.queen_top if queen else self.worker_top
            side = self.queen_side if queen else self.worker_side
        if nx == 0 and ny == 0:
            return top[ant.frame][d]
        if nx == 0:
            h = DX[d]
            if h:
                ant.hface = h
            face = 0 if getattr(ant, "hface", 1) > 0 else 4
        else:
            v = DY[d]
            if v:
                ant.vface = v
            face = 2 if getattr(ant, "vface", -1) > 0 else 6
        if pose is not None and queen:
            grids = self.queen_pose.get(pose)
            if grids is not None:
                f = override if (override is not None and nx == 0) else face
                return grids[((-nx, -ny), f)]
        elif pose is not None and not getattr(ant, "small", False) and pose in self.worker_pose:
            f = override if (override is not None and nx == 0) else face
            return self.worker_pose[pose][((-nx, -ny), f)]
        if override is not None and nx == 0:
            face = override
        return side[ant.frame][((-nx, -ny), face)]
