"""The director follows one ant, with a caption (phase 13 block 1)."""
import random
from types import SimpleNamespace as NS

import pytest

from modules.antfarm import captions
from modules.antfarm import config as C
from modules.antfarm.ants import Ant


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
