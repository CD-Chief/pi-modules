"""ants.moves keeps its answers per cell; they stay right while cells change."""
import random

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.ants import MOVES, find_moves, moves


def check(w, x0, y0, x1, y1):
    for y in range(max(0, y0), min(C.GRID_H, y1)):
        for x in range(max(0, x0), min(C.GRID_W, x1)):
            assert moves(w, x, y) == MOVES[find_moves(w, x, y)], (x, y)


def test_right_after_every_change():
    w = W.World(5)
    rng = random.Random(5)
    for cx, cy in ((200, w.surface[200]), (0, w.surface[0]),
                   (C.GRID_W - 1, C.GRID_H - 1), (300, 0)):
        for _ in range(150):
            x = min(max(cx + rng.randrange(-6, 7), 0), C.GRID_W - 1)
            y = min(max(cy + rng.randrange(-6, 7), 0), C.GRID_H - 1)
            w.set_cell(x, y, rng.choice((W.AIR, W.TUNNEL, W.TUNNEL, W.DIRT, W.SPOIL)))
            check(w, cx - 10, cy - 10, cx + 11, cy + 11)


def test_a_loaded_world_starts_fresh():
    w = W.World(5)
    x, y = 200, w.surface[200]
    moves(w, x, y - 1)
    w.dig(x, y)
    w2 = W.World.from_state(w.to_state())
    check(w2, x - 5, y - 5, x + 6, y + 6)
    assert len(w2.move_mask) == C.GRID_W * C.GRID_H
