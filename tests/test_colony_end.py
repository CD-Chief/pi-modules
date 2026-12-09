import gc
import json
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from modules.antfarm import AntFarm  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import render as R  # noqa: E402


@pytest.fixture
def screen():
    pygame.init()
    s = pygame.display.set_mode((800, 480))
    yield s
    pygame.quit()


@pytest.fixture
def short(monkeypatch):
    """The queen dies a few sim seconds after landing; the card shows for 120 s."""
    monkeypatch.setattr(C, "QUEEN_LIFE_D", (0.02, 0.02))
    monkeypatch.setattr(C, "END_S", 120.0)


def make(path=None, **kw):
    s = {"seed": 3, "save_path": path, "sky_at": "2026-12-07T12:00"}
    s.update(kw)
    m = AntFarm(s)
    m.start()
    return m


def run_to_end(m, limit=4000):
    for _ in range(limit):
        m.update(0.5)
        if m.summary is not None:
            return
    raise AssertionError("never ended")


def run_to_new(m):
    n = m.colony.number
    run_to_end(m)
    for _ in range(int(C.END_S / 0.5) + 2):
        m.update(0.5)
        if m.colony.number != n:
            return
    raise AssertionError("no new world")


def test_card_then_new_world(tmp_path, screen, short):
    p = str(tmp_path / "antfarm" / "save.json")
    m = make(p)
    run_to_end(m)
    assert m.end_left == C.END_S and m.summary["colony"] == 1
    assert m.colony.queen.phase == "dead"
    m.draw(screen)
    assert m.renderer.card is not None
    t = m.colony.t
    seed = m.seed
    m.update(0.5)
    assert m.colony.t == t                 # the simulation stops while the card shows
    while m.summary is not None:
        m.update(0.5)
    assert m.colony.number == 2 and m.seed != seed
    assert m.colony.queen.phase == "flying" and m.renderer.colony is m.colony
    assert m.colony.start_t == pytest.approx(m.sim_time)
    m.draw(screen)
    assert m.renderer.card is None
    assert os.path.exists(p)               # saved at once


def test_history_lines(tmp_path, screen, short, monkeypatch):
    monkeypatch.setattr(C, "HISTORY_MAX", 2)
    p = str(tmp_path / "save.json")
    m = make(p)
    for _ in range(3):
        run_to_new(m)
    with open(tmp_path / "colonies.jsonl") as f:
        lines = [json.loads(ln) for ln in f]
    assert [d["colony"] for d in lines] == [2, 3]
    assert {"seed", "start_t", "end_t", "queen_cause", "born", "peak", "laid", "rooms",
            "finds", "deaths_age", "deaths_hunger"} <= set(lines[0])


def test_no_history_without_save(tmp_path, screen, short, monkeypatch):
    monkeypatch.chdir(tmp_path)
    m = make(None)
    run_to_new(m)
    assert m.colony.number == 2
    assert not os.listdir(tmp_path)


def test_three_cycles_keep_object_count(screen, short):
    m = make(None, test_workers=5)
    counts = []
    for _ in range(3):
        run_to_new(m)
        m.draw(pygame.display.get_surface())
        gc.collect()
        counts.append(len(gc.get_objects()))
    assert abs(counts[2] - counts[0]) <= 0.05 * counts[0], counts


def test_card_text_old_summary():
    s = {"colony": 1, "queen_cause": "alone", "queen_life_y": 0.5, "screen_days": 1.0,
         "born": 1, "peak": 1, "laid": 1, "rooms": 0, "finds": 0, "deaths_age": 1,
         "deaths_hunger": 0}
    _, cause, rows, _ = R.card_lines(s, 1)
    assert "died alone" in cause and rows[-1] == ("Brood lost", "0")
    s["queen_cause"] = "starved"
    assert R.card_lines(s, 1)[1].startswith("The queen starved after")


def test_eggs_left_rot_then_the_colony_ends(monkeypatch):
    from modules.antfarm import brood as B
    from test_opening import fast, opened_colony
    fast(monkeypatch)
    w, col = opened_colony(1)
    col.kill_queen("age")
    for a in list(col.workers):
        col.kill(a, "age")
    col.brood = [B.new_egg() for _ in range(4)]
    assert not col.ended()
    t = 0.0
    while not col.ended():
        col.update(0.5)
        t += 0.5
        assert t <= 30 * C.LIFE_DAY_S
    assert col.dead_eggs >= 4 and col.summary()["brood_lost"] >= 4


def test_card_text():
    s = {"colony": 3, "queen_cause": "age", "queen_life_y": 1.42, "screen_days": 5.1,
         "born": 212, "peak": 81, "laid": 264, "rooms": 5, "finds": 1024,
         "deaths_age": 190, "deaths_hunger": 22, "brood_lost": 1300}
    title, cause, rows, foot = R.card_lines(s, 52)
    assert title == "Colony 3 has ended"
    assert cause == ("The queen died of old age after 1.4 colony years; "
                     "the colony ran 5.1 days on screen.")
    assert rows == [("Workers raised", "212"), ("Most workers at once", "81"),
                    ("Eggs laid", "264"), ("Chambers dug", "5"),
                    ("Food brought in", "1,024 loads"), ("Died of old age", "190"),
                    ("Died of hunger", "22"), ("Brood lost", "1,300")]
    assert foot == "New world in 52 minutes"
    assert R.end_minutes(3600) == 60 and R.end_minutes(59) == 1
