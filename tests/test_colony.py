import random

import pytest

from modules.antfarm import config as C
from modules.antfarm import world as W
from modules.antfarm.ants import walkable
from modules.antfarm.colony import Colony, good_site

ORDER = ["flying", "landed", "shedding", "searching", "chosen"]


@pytest.mark.parametrize("seed", range(1, 21))
def test_queen_sequence(seed):
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    q = col.queen
    seen = [q.phase]
    versions = []
    for _ in range(4000):
        col.update(0.1)
        if q.phase != seen[-1]:
            seen.append(q.phase)
        if q.phase == "flying" and 0 <= q.x < C.GRID_W:
            assert q.y < w.surface[q.x]
        versions.append((q.phase, col.version))
        if q.phase == "chosen":
            break
    assert seen == ORDER
    assert len(col.items) == 1
    assert col.items[0]["x"] == q.lx and col.items[0]["y"] == q.ly
    assert good_site(w, *q.site) or q.extra <= 0
    chosen_versions = [v for p, v in versions if p == "chosen"]
    for _ in range(15):          # the pause is CHOSEN_S = 2.0 s
        col.update(0.1)
    assert q.phase == "chosen"
    assert col.version == chosen_versions[-1]
    flying = [v for p, v in versions if p == "flying"]
    assert flying[-1] > flying[0]


def test_workers():
    w = W.World(3)
    col = Colony(w, random.Random(3), test_workers=5)
    assert len(col.workers) == 5
    assert all(walkable(w, a.x, a.y) for a in col.workers)
    assert len(Colony(w, random.Random(3), test_workers=999).workers) == 200


def test_stats():
    w = W.World(3)
    col = Colony(w, random.Random(3), test_workers=2)
    s = col.stats()
    assert set(s) == {"season", "season_d", "year", "warm", "home", "home_moves", "brood_carried", "brood_up", "ants", "walking", "queen", "items", "dug", "spoil", "grains",
                      "nav_builds", "nav_ms", "eggs", "larvae", "pupae", "nanitics",
                      "reserve", "laid", "eaten", "nurses", "diggers", "foragers", "idle",
                      "food", "finds", "pieces", "honey", "food_rooms", "store_cap", "pots", "pot_honey", "pot_fills", "pot_drinks", "opened", "deaths_age", "deaths_hunger", "cleaners",
                      "refuse_in", "midden", "hunger", "rooms", "room_cells", "room_need",
                      "room_work", "room_fails", "pupae_moved", "crowd", "room_grow", "pantry", "pantry_cells", "exits", "exit_fails", "climb_ends", "mouth_n", "spurs", "backfills", "keen_dig", "colony_n", "queen_age_d",
                      "queen_life_d", "peak", "ended", "dead_eggs", "dead_larvae",
                      "dead_pupae", "food_back", "larva_hunger", "food_items", "food_loads",
                      "food_spawned", "food_expired", "born", "workers", "washed", "slid", "laying_ok",
                      "followers", "food_dropped", "food_in", "food_over", "food_used",
                      "food_in_d", "food_use_d", "food_need_d",
                      "plugged", "plugs", "shelter", "shelters", "trail_cells",
                      "trail_follows", "trail_ignores", "trail_max", "trail_ms",
                      "rest_stack", "forage_range", "pose_flips", "relaxed",
                      "scouts", "climbs", "milks", "climbing", "aphid_dew", "creatures", "creature", "spiders", "spider", "raids", "routs", "defenders", "alarms_n", "deaths_spider", "deaths_beetle", "big_n", "big_kills", "big_away", "biters", "beetles", "beetle", "burrow", "beetle_ate", "rescued", "flights", "flyers", "mated", "winged", "winged_brood", "winged_out", "winged_lost", "queens", "queens_back", "queens_lost", "heirs", "caught", "chased", "avoids", "far_loads", "reach_max", "forage_far", "out_n",
            "shares", "share_food", "share_others", "asks", "crop_food", "sharing",
            "nurse_feeds", "flood", "floods", "flood_wet", "flood_carried", "hollows", "hollows_open", "hollow_rooms", "hollow_in", "worms", "worm", "worm_tunnels", "worm_open", "sips", "drinking", "puddles", "dew", "queen_feeds", "nurse_food", "feed_cover", "prey_fed", "prey_food", "queen_walks", "court_n"}
    assert s["ants"] == 3 and s["queen"] == "flying" and s["items"] == 0


def test_hollow_flag_stats_and_tool():
    import os
    import sys
    from modules.antfarm import hollows as HO
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    import hollows as tool
    col = Colony(W.World(3), random.Random(3), test_workers=2)
    assert col.hollow_demo is None
    HO.demo(col)
    assert col.hollow_demo["wall"] is None
    assert col.stats()["hollows"] == col.stats()["hollow_in"] == 0
    save = os.path.join(os.path.dirname(__file__), "data", "save-400x240.json.gz")
    assert tool.run(save, limit=0.5) is None
