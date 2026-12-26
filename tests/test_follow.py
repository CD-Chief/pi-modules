"""The director follows one ant, with a caption (phase 13 block 1)."""
import random
from types import SimpleNamespace as NS

import pytest

from modules.antfarm import captions
from modules.antfarm import config as C
from modules.antfarm.ants import Ant
from modules.antfarm.director import Director, ant_point
from modules.antfarm.events import Events


def ant(role="forage", task="out", x=10, y=50, **kw):
    a = Ant("worker", x, y, 0, 10.0, random.Random(1))
    a.role, a.task = role, task
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def colony(hungry=False, workers=None):
    brood = [{"stage": "larva", "fed": 0.0}] if hungry else []
    return NS(brood=brood, workers=workers or [], stems=[], nest=None,
              queen=NS(phase="colony", x=10, y=90),
              world=NS(surface=[60] * C.GRID_W))


FOOD = C.SHARE_MIN * 2
ROWS = [
    (dict(task="feed", share_t=1.0), "feeding the larvae"),
    (dict(task="queen", share_t=1.0, share_food=True), "feeding the queen"),
    (dict(task="home", share_t=1.0, share_food=True), "sharing food with a nestmate"),
    (dict(task="eat", share_t=1.0), "asking a nestmate for food"),
    (dict(task="home", share_t=1.0), "meeting a nestmate"),
    (dict(task="eat"), "going for a meal"),
    (dict(task="plug"), "closing the entrance"),
    (dict(task="unplug"), "opening the entrance again"),
    (dict(task="home", carrying="seed"), "carrying a seed home"),
    (dict(task="home", carrying="prey"), "carrying prey home"),
    (dict(task="home", carrying="crop"), "carrying honeydew home"),
    (dict(task="home", y=59), "heading home"),
    (dict(task="home", y=80), "going for a rest"),
    (dict(task="settle"), "going for a rest"),
    (dict(task="rest"), "resting"),
    (dict(task="go"), "heading for the blocked entrance"),
    (dict(task="dig"), "digging the entrance open"),
    (dict(task="face"), "heading for the dig"),
    (dict(task="cut"), "digging"),
    (dict(task="carry"), "carrying soil out"),
    (dict(task="pack"), "filling in an old tunnel"),
    (dict(task="fill"), "fetching food from the store"),
    (dict(task="pile", crop=FOOD, hungry=True), "taking food to the larvae"),
    (dict(task="pile", crop=FOOD), "going to the brood"),
    (dict(task="pile", hungry=True), "going to the brood"),
    (dict(task="feed"), "feeding the larvae"),
    (dict(task="queen"), "taking food to the queen"),
    (dict(task="court"), "grooming the queen"),
    (dict(task="tend"), "tending the brood"),
    (dict(task="move", held={"stage": "egg"}), "moving an egg"),
    (dict(task="move", held={"stage": "larva"}), "moving a larva"),
    (dict(task="move", held={"stage": "pupa"}), "moving a cocoon"),
    (dict(task="out", role="clean", carrying="body"), "carrying out a dead nestmate"),
    (dict(task="dump", carrying="body_s"), "carrying out a dead nestmate"),
    (dict(task="out", role="clean", carrying="case"), "carrying out waste"),
    (dict(task="dump", carrying="case"), "carrying out waste"),
    (dict(task="out"), "heading out to search"),
    (dict(task="search", far=40.0), "scouting far out"),
    (dict(task="search"), "searching for food"),
    (dict(task="trail"), "following a trail"),
    (dict(task="climb", climb_to=20.0), "climbing a stem"),
    (dict(task="climb", carrying="crop"), "carrying honeydew down"),
    (dict(task="climb"), "climbing back down"),
    (dict(task="milk"), "milking aphids"),
    (dict(task="prey", share_food=True), "feeding prey to the larvae"),
    (dict(task="prey"), "taking prey to the larvae"),
    (dict(task="fetch"), "fetching waste"),
    (dict(task="corner"), "putting waste in a corner"),
]


@pytest.mark.parametrize("kw,step", ROWS, ids=[f"{i}-{r[1]}" for i, r in enumerate(ROWS)])
def test_step_words(kw, step):
    kw = dict(kw)
    col = colony(kw.pop("hungry", False))
    assert captions.caption(ant(**kw), col) == (captions.ROLE_WORDS[kw.get("role", "forage")], step)


def test_role_words_and_between_tasks():
    col = colony()
    for role, word in (("nurse", "Nurse"), ("dig", "Digger"), ("forage", "Forager"),
                       ("clean", "Cleaner"), ("idle", "Worker")):
        assert captions.caption(ant(role, "rest"), col) == (word, "resting")
    assert captions.caption(ant(task=""), col) is None
    assert captions.caption(ant(task="nonsense"), col) is None


def test_trip():
    assert captions.trip(ant("forage", "search")) == "forage"
    assert captions.trip(ant("forage", "home", carrying="seed")) == "forage"
    assert captions.trip(ant("forage", "home")) is None
    assert captions.trip(ant("dig", "cut")) == "dig"
    assert captions.trip(ant("nurse", "move")) == "nurse"
    assert captions.trip(ant("forage", "rest")) is None
    assert captions.trip(ant("test", "out")) is None
    assert captions.trip(ant("forage", "out", emerge=1.0)) is None


# The follow shot

def stub(*ants):
    return colony(workers=list(ants))


class Run:
    """A director stepped over a stub colony."""

    def __init__(self, *ants, seed=1):
        self.d, self.e, self.col = Director(seed), Events(), stub(*ants)
        self.t = 0.0

    def step(self):
        self.d.step(self.t, self.e, lambda a: a in self.col.workers, self.col)
        self.t += C.CAM_DIRECT_S

    def to(self, t):
        while self.t <= t:
            self.step()

    def until_kind(self, kind, limit=2000.0):
        end = self.t + limit
        while self.d.kind != kind:
            assert self.t < end, kind
            self.step()
        return self.t - C.CAM_DIRECT_S

    def while_following(self):
        while self.d.kind == "follow":
            self.step()
        return self.t - C.CAM_DIRECT_S


def test_first_follow_length_and_gap():
    r = Run(ant())
    r.to(C.CAM_FOLLOW_FIRST_S - 1)
    assert r.d.follows == 0
    start = r.until_kind("follow")
    assert C.CAM_FOLLOW_FIRST_S <= start <= C.CAM_FOLLOW_FIRST_S + 1
    assert r.d.zoom == C.CAM_FOLLOW_ZOOM and r.d.caption == ("Forager", "heading out to search")
    end = r.while_following()
    assert C.CAM_FOLLOW_S[0] <= end - start <= C.CAM_FOLLOW_S[1] + 1
    assert r.d.caption is None and r.d.kind == "wide"
    again = r.until_kind("follow")
    assert again - end >= C.CAM_FOLLOW_GAP_S


def test_dead_ant_ends_it():
    r = Run(ant())
    r.until_kind("follow")
    r.to(r.t + 5)
    r.col.workers.clear()
    t = r.t
    end = r.while_following()
    assert end - t <= C.CAM_FOLLOW_LOST_S + C.CAM_DIRECT_S
    assert r.d.caption is None


def test_resting_ant_ends_it_unless_it_gets_up():
    a = ant()
    r = Run(a)
    r.until_kind("follow")
    a.task = "rest"
    t = r.t
    assert C.CAM_FOLLOW_REST_S <= r.while_following() - t <= C.CAM_FOLLOW_REST_S + 1
    a = ant()
    r = Run(a)
    start = r.until_kind("follow")
    full = r.d.full_until
    a.task = "rest"
    r.to(r.t + C.CAM_FOLLOW_REST_S / 2)
    a.task = "out"
    assert r.while_following() >= full and full - start >= C.CAM_FOLLOW_S[0]


def test_only_some_events_cut():
    r = Run(ant())
    r.until_kind("follow")
    r.e.t = r.t
    r.e.emit("hatch", 100, 100)
    r.step()
    assert r.d.kind == "follow"
    r.e.emit("drop", 300, 100)
    r.step()
    assert r.d.kind == "drop" and r.d.caption is None
    assert r.d.next_follow >= r.t + C.CAM_FOLLOW_GAP_S - 1


def test_kind_changes_between_follows():
    r = Run(ant(), ant("dig", "cut"))
    r.until_kind("follow")
    first = r.d.last_trip
    r.while_following()
    r.until_kind("follow")
    assert r.d.last_trip != first


def test_climbing_ant_target_above_its_foot():
    a = ant(task="climb", climb=20.0, perch=0, climb_to=30.0, y=59)
    col = stub(a)
    col.stems = [{"x": 10, "bx": 1, "len": 40.0, "pts": [(0, 0), (0, -40)]}]
    assert ant_point(a, col) == (21, 101.0)


def test_caption_holds_two_seconds():
    a = ant()
    r = Run(a)
    start = r.until_kind("follow")
    a.task = "trail"
    r.to(start + C.CAPTION_MIN_S - C.CAM_DIRECT_S)
    assert r.d.caption[1] == "heading out to search"
    r.to(start + C.CAPTION_MIN_S)
    assert r.d.caption[1] == "following a trail"
