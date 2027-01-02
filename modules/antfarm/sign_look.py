"""The look of the event sign: a wooden board hanging from the top edge on two roots (owner,
2027-01-02, look B of docs/design/event-sign.png). Drawn in cells of 2 px, text on top."""
import math
import random

import pygame

from .palette import SIGN, WORLD
from .sign import CLOSE

AT = (14, 0)                # the board's place on the screen
HANG = 16                   # px of root above the board
BOARD_H = 30
PAD = 20
LIST_DROP = 10              # px of root between the board and the list
ROW_H = 20
SWING = (0.0, 1.2, 2.2, 1.2, 0.0, -1.2, -2.2, -1.2)     # degrees, one swing
SWING_FPS = 5
SWING_S = 6.0               # it swings this long ...
SWING_EVERY_S = 30.0        # ... once in this
TOUCH = 10                  # px round the board that still count as it


def _font(size):
    if not pygame.font.get_init():
        pygame.font.init()
    return pygame.font.Font(None, size)


def plank(w, h, seed, cols):
    """A weathered board w x h px, drawn in cells."""
    rng = random.Random(seed)
    wc, hc = w // 2, h // 2
    s = pygame.Surface((wc, hc), pygame.SRCALPHA)
    for y in range(hc):
        if y % 2 == 0:
            a, b = rng.randint(0, 2), wc - rng.randint(0, 2)
        for x in range(a, b):
            s.set_at((x, y), cols["edge"] if y in (0, hc - 1) else cols["wood"])
        if 0 < y < hc - 1:
            for _ in range(wc // 16):
                x, n = rng.randrange(3, max(4, wc - 12)), rng.randint(3, 9)
                for k in range(n):
                    s.set_at((x + k, y), cols["grain"][y % 2])
    for x in (4, wc - 5):
        s.set_at((x, 3), SIGN["nail"])
    return pygame.transform.scale(s, (wc * 2, hc * 2))


def _roots(s, xs, y, h):
    for x in xs:
        pygame.draw.rect(s, WORLD["dirt"][0], (x, y, 2, h))


def board(line):
    """The sign for (level, name, words)."""
    level, name, words = line
    cols = SIGN["warn" if level >= CLOSE else "calm"]
    font = _font(20)
    parts = [font.render(t, True, c) for t, c in ((name, cols["name"]), (words, cols["text"])) if t]
    w = (sum(p.get_width() for p in parts) + 6 * (len(parts) - 1) + 2 * PAD + 1) // 2 * 2
    s = pygame.Surface((w, HANG + BOARD_H), pygame.SRCALPHA)
    _roots(s, (16, w - 18), 0, HANG + 4)
    s.blit(plank(w, BOARD_H, 5, cols), (0, HANG))
    x = PAD
    for p in parts:
        s.blit(p, (x, HANG + (BOARD_H - p.get_height()) // 2 + 1))
        x += p.get_width() + 6
    return s


def news_board(rows):
    """The list that hangs under the sign."""
    cols = SIGN["calm"]
    font, head = _font(20), _font(22)
    title = head.render("While you were away", True, cols["name"])
    lines = [(font.render(t, True, cols["name"]), font.render(w, True, cols["text"]))
             for t, w in rows] or [(font.render("Nothing yet", True, cols["text"]), None)]
    left = max(a.get_width() for a, _ in lines) + 8
    wide = max(left + (b.get_width() if b else 0) for _, b in lines)
    w = (max(wide, title.get_width()) + 2 * PAD + 1) // 2 * 2
    h = 44 + ROW_H * len(lines)
    s = pygame.Surface((w, LIST_DROP + h), pygame.SRCALPHA)
    _roots(s, (16, min(w - 18, 90)), 0, LIST_DROP + 4)
    s.blit(plank(w, h, 9, cols), (0, LIST_DROP))
    s.blit(title, (PAD, LIST_DROP + 10))
    for i, (a, b) in enumerate(lines):
        y = LIST_DROP + 34 + i * ROW_H
        s.blit(a, (PAD, y))
        if b:
            s.blit(b, (PAD + left, y))
    return s


class Board:
    """The board on the screen: cached pictures, the swing and the open list. mono: a real
    clock."""

    def __init__(self, mono):
        self.mono = mono
        self.line = None
        self.poses = []             # [(picture, place)], the swing; 0 hangs still
        self.since = 0.0            # when it got this loud
        self.opened = None          # when the list was opened, or None
        self.rows = None
        self.list = None
        self.box = None             # the board's rect, for taps

    def _set(self, line):
        loud = line[0] >= CLOSE
        if self.line is None or line[0] != self.line[0]:
            self.since = self.mono()
        self.line = line
        still = board(line)
        self.box = still.get_rect(topleft=AT)
        self.poses = []
        for a in SWING if loud else SWING[:1]:
            p = pygame.transform.rotate(still, a) if a else still
            self.poses.append((p, p.get_rect(midtop=(self.box.centerx, AT[1] - (3 if a else 0))).topleft))

    def blits(self, line, rows):
        """What to draw now, as [(surface, place)]; rows is called only for an open list."""
        if line is None:
            self.line = self.box = self.opened = None
            return []
        if line != self.line:
            self._set(line)
        t = self.mono() - self.since
        k = math.floor(t * SWING_FPS) % len(self.poses) if t % SWING_EVERY_S < SWING_S else 0
        out = [self.poses[k]]
        if self.opened is not None and self.mono() - self.opened >= SIGN["open_s"]:
            self.opened = None
        if self.opened is not None:
            now = rows()
            if self.list is None or now != self.rows:
                self.rows, self.list = now, news_board(now)
            out.append((self.list, (AT[0], self.box.bottom - 2)))
        return out

    def hit(self, x, y):
        """Whether a tap is for the sign: on the board, or anywhere while the list is open."""
        return self.box is not None and (
            self.opened is not None or self.box.inflate(2 * TOUCH, 2 * TOUCH).collidepoint(x, y))

    def tap(self):
        self.opened = self.mono() if self.opened is None else None
