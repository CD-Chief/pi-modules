"""The event sign (owner, 2027-01-02): what comes next, and what happened. It only reads the
colony: no random draws, nothing in the simulation changes. No pygame. Times are sim s, which
are real seconds at speed 1; the news is stamped with the wall clock."""
import math
import time

from . import config as C
from . import flight as FL
from . import intruder as IN
from . import seasons as SE
from . import spider as SP

CALM, QUIET, CLOSE, THREAT = range(4)       # how loud the board is
QUIET_LINE = (QUIET, "", "It's gone quiet in the grass...")
CLOSE_LINE = (CLOSE, "", "The ants are uneasy...")
PREY = {"caterpillar": "Caterpillar", "grub": "Beetle grub", "worm": "Big worm"}


def span(s):
    """A time to go in words, minutes rounded up."""
    m = math.ceil(s / 60.0)
    if m <= 1:
        return "a minute"
    if m < 60:
        return f"{m} min"
    h, m = divmod(m, 60)
    return f"{h} h {m} min" if m and h < 10 else f"{h} h"


def hint(col):
    """CALM, QUIET or CLOSE: how near the next threat is. One that is held up (rain, winter,
    another visitor) gives no hint, since its timer stands still."""
    s, b = col.spider, col.intruder
    if s is not None:
        return CLOSE if not s.near and s.state != "flee" else CALM
    if b is not None:
        return CLOSE if b.state not in ("dig", "in", "flee") else CALM
    waits = []
    if SP.allowed(col):
        waits.append(col.spider_wait)
    if IN.allowed(col):
        waits.append(col.beetle_wait)
    left = min(waits, default=math.inf)
    return CLOSE if left <= C.SIGN_CLOSE_S else QUIET if left <= C.SIGN_QUIET_S else CALM


def _season(col):
    """(sim s to the next season, its name)."""
    name, day, _ = SE.at(col.t)
    names = [n for n, _ in C.SEASON_DAYS]
    left = (dict(C.SEASON_DAYS)[name] - day) * C.LIFE_DAY_S
    return left, names[(names.index(name) + 1) % len(names)]


def _flight(col):
    """(sim s until it may start, words) for the mating flight, or None when none is due."""
    season, day, _ = SE.at(col.t)
    if not C.FLIGHT_ON or not col.winged or season not in ("spring", "summer"):
        return None
    wait = max(0.0, col.flight_wait)
    to_go = C.FLIGHT_FROM_D - day
    if season == "spring":
        to_go += dict(C.SEASON_DAYS)["spring"]
    if to_go > 0:
        left = to_go * C.LIFE_DAY_S + wait
        return left, f"in {span(left)} at the earliest"
    if FL.allowed(col):
        return wait, f"in {span(wait)}"
    if col.wx["rain"] > 0 or col.rain_plug or SE.indoors(col):
        return 0.0, "waiting for dry weather"
    if col.day is not None and col.day < C.FLIGHT_DAY:
        return 0.0, "waiting for daylight"
    if day < C.FLIGHT_LATE_D and FL._winged_brood(col):
        return 0.0, "waiting for the last winged ants"
    return 0.0, "waiting for a quiet moment"


def coming(col):
    """The line for what comes next: the flight or the next season, the sooner one."""
    flight = _flight(col)
    left, name = _season(col) if C.SEASONS_ON else (math.inf, None)
    if flight is not None and flight[0] <= left:
        return (CALM, "Mating flight", flight[1])
    return (CALM, name.capitalize(), f"in {span(left)}") if name else None


def _count(n, one, many):
    return f"{n} {one if n == 1 else many}"


def _counts(col):
    return {"dead": col.queen.phase == "dead", "heirs": col.heirs, "lost": col.queens_lost,
            "back": col.queens_back, "spider": col.deaths_spider, "routs": col.routs,
            "beetle": col.deaths_beetle, "ate": col.beetle_ate, "kills": col.big_kills,
            "season": SE.at(col.t)[0],
            "hollows": sum(1 for h in col.world.hollows
                           if h["open"] and h["kind"] != "worm")}   # not a worm's tunnel


def under_way(col, known=()):
    """{kind: (level, name, what it does, news text)} of the events going on now; known: the
    kinds already on the board. A spider counts from its first hunt or its walk past the nest."""
    out = {}
    s, b = col.spider, col.intruder
    if s is not None and (s.near or s.state in ("stalk", "leap", "eat") or "spider" in known):
        out["spider"] = (THREAT, "Spider", "is out hunting", "Spider out hunting")
    if b is not None and b.state in ("dig", "in"):
        what = "is inside the nest" if b.state == "in" else "is digging into the nest"
        out["beetle"] = (THREAT, "Beetle", what, "Beetle in the nest")
    if col.flood is not None:
        out["flood"] = (CALM, "Flood", "in the lowest room", "Flood in the lowest room")
    if col.flight is not None:
        out["flight"] = (CALM, "Mating flight", "has begun", "Mating flight")
    if col.quarry is not None:
        name = PREY[col.quarry.kind]
        out["prey"] = (CALM, name, "near the nest", f"{name} near the nest")
    if col.worm is not None:
        out["worm"] = (CALM, "Earthworm", "is digging past", "An earthworm dug past")
    return out


def _outcome(kind, text, was, now):
    """The news text once the event is over."""
    d = {k: now[k] - was[k] for k in ("spider", "routs", "beetle", "ate", "back", "kills")}
    if kind == "spider":
        if d["spider"] > 0:
            return f"Spider: caught {_count(d['spider'], 'ant', 'ants')}"
        return "Spider: driven off" if d["routs"] > 0 else "Spider: left with nothing"
    if kind == "beetle":
        got = [_count(d["beetle"], "ant", "ants")] if d["beetle"] > 0 else []
        if d["ate"] > 0:
            got.append(f"{d['ate']} of the brood")
        return f"Beetle: took {' and '.join(got)}" if got else "Beetle: left with nothing"
    if kind == "flight" and d["back"] > 0:
        return f"Mating flight: {_count(d['back'], 'queen', 'queens')} came back"
    if kind == "prey":
        return text.replace(" near the nest", ": " + ("brought down" if d["kills"] > 0
                                                      else "got away"))
    return text


class Sign:
    def __init__(self, news=(), wall=time.time):
        self.wall = wall
        self.news = [dict(n) for n in news]
        self.line = None            # (level, name, words) on the board, or None
        self.was = None             # the counts at the last look
        self.open = {}              # kind -> (news entry, counts at its start)
        self.flash = None           # (line, colony time it goes)
        self.next_t = None          # colony time of the next look

    def note(self, text):
        entry = {"t": round(self.wall()), "text": text}
        self.news.append(entry)
        del self.news[:-C.NEWS_MAX]
        return entry

    def reset(self):
        """Another colony: what it has been through so far is no news."""
        self.was = self.flash = self.line = self.next_t = None
        self.open = {}

    def _flash(self, col, name, words):
        self.flash = ((CALM, name, words), col.t + C.SIGN_FLASH_S)

    def _changes(self, col, was, now):
        if now["dead"] and not was["dead"]:
            self.note("The queen died")
            self._flash(col, "The queen", "has died")
        if now["lost"] > was["lost"]:
            self.note("One of the other queens died")
        if now["heirs"] > was["heirs"]:
            self.note("A new queen took over")
            self._flash(col, "A new queen", "has taken over")
        if now["hollows"] > was["hollows"]:
            self.note("The ants broke into an old hollow")
            self._flash(col, "Old hollow", "the ants broke in")
        if now["season"] != was["season"]:
            self.note(f"{now['season'].capitalize()} began")

    def step(self, col):
        """Look at the colony once a sim second."""
        if self.next_t is not None and self.next_t - C.SIGN_LOOK_S <= col.t < self.next_t:
            return
        self.next_t = col.t + C.SIGN_LOOK_S
        now = _counts(col)
        if self.was is not None:
            self._changes(col, self.was, now)
        busy = under_way(col, self.open)
        for kind, (_, _, _, text) in busy.items():
            if kind not in self.open:
                # the first look after a restart: what is going on may be in the list already
                old = None if self.was else next(
                    (n for n in reversed(self.news) if n["text"] == text), None)
                self.open[kind] = (old or self.note(text), self.was or now)
        for kind in [k for k in self.open if k not in busy]:
            entry, was = self.open.pop(kind)
            entry["text"] = _outcome(kind, entry["text"], was, now)
        self.was = now
        if self.flash is not None and col.t >= self.flash[1]:
            self.flash = None
        self.line = self._line(col, busy)

    def _line(self, col, busy):
        threats = [e[:3] for e in busy.values() if e[0] == THREAT]
        if threats:
            return threats[0]
        near = hint(col)
        if near == CLOSE:
            return CLOSE_LINE
        if self.flash is not None:
            return self.flash[0]
        if near == QUIET:          # a flood stands for hours: it must not hide the hint
            return QUIET_LINE
        return next(iter(busy.values()))[:3] if busy else coming(col)

    def rows(self):
        """[(when, text)] of the last news, oldest first."""
        today = time.localtime(self.wall())[:3]
        out = []
        for n in self.news[-C.NEWS_ROWS:]:
            at = time.localtime(n["t"])
            when = f"{at.tm_hour}:{at.tm_min:02d}"
            out.append((when if at[:3] == today else time.strftime("%a ", at) + when, n["text"]))
        return out
