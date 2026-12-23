import pytest

from modules import load_module


def test_unknown_module_lists_available():
    with pytest.raises(ValueError, match="nope"):
        load_module("nope", {})


def test_antfarm_colony_stats():
    from main import parse_args
    mod = load_module("antfarm", {"seed": 4, "test_workers": 3, "weather_fixed": "clear"})
    mod.start()
    for _ in range(100):
        mod.update(0.1)
    s = mod.stats()
    assert s["ants"] == 4
    assert {"walking", "queen", "items", "dug", "spoil", "nav_builds", "nav_ms"} <= set(s)
    assert parse_args(["--test-workers", "7"]).test_workers == 7
    assert {"eggs", "larvae", "pupae", "nanitics", "reserve", "laid", "eaten", "rest_stack", "forage_range",
            "scouts", "far_loads", "reach_max", "forage_far", "out_n",
            "shares", "share_food", "share_others", "asks", "crop_food", "sharing",
            "nurse_feeds", "queen_feeds", "nurse_food", "feed_cover"} <= set(s)
    assert parse_args([]).brood_speed == 1.0
    assert parse_args(["--brood-speed", "50"]).brood_speed == 50.0


def test_brood_speed_setting():
    from modules.antfarm import config as C
    try:
        load_module("antfarm", {"seed": 4, "brood_speed": 50, "weather_fixed": "clear"})
        assert C.LIFE_DAY_S == C.LIFE_DAY_BASE / 50
    finally:
        C.LIFE_DAY_S = C.LIFE_DAY_BASE


def test_drag_makes_camera_manual():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    try:
        screen = pygame.display.set_mode((800, 480))
        mod = load_module("antfarm", {"seed": 4, "touch": {"gestures": "fallback"}, "weather_fixed": "clear"})
        mod.start()
        assert mod.stats()["cam_mode"] == "auto"
        mod.handle_gesture("double_tap", 400, 240)
        mod.handle_gesture("drag", 30, 10)
        mod.handle_gesture("release")
        mod.draw(screen)
        s = mod.stats()
        assert s["cam_mode"] == "manual" and s["cam_zoom"] == 2 and s["cam_touches"] == 2
        assert s["cam_back"] == 0 and s["cam_zoom_ms"] > 0
        assert mod.stats()["cam_touches"] == 0
    finally:
        pygame.quit()


def test_camera_arg():
    from main import parse_args
    assert parse_args(["--camera", "2,400,300"]).camera_at == (2, 400.0, 300.0)
    with pytest.raises(SystemExit):
        parse_args(["--camera", "5,1,1"])


def test_edge_stats():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    try:
        screen = pygame.display.set_mode((800, 480))
        mod = load_module("antfarm", {"seed": 4, "weather_fixed": "clear"})
        mod.start()
        mod.draw(screen)
        mod.stats()
        s = mod.stats()
        assert s["edge_ms"] == 0.0 and s["edge_tiles"] == 0
        w = mod.world
        w.dig(200, 200)
        mod.draw(screen)
        s = mod.stats()
        assert s["edge_tiles"] >= 1 and s["edge_ms"] > 0
        assert mod.stats()["edge_tiles"] == 0
    finally:
        pygame.quit()


def test_weather_arg():
    import pytest
    from main import parse_args
    assert parse_args(["--weather", "rain"]).weather == "rain"
    assert parse_args([]).weather is None
    with pytest.raises(SystemExit):
        parse_args(["--weather", "snow"])


def test_weather_fixed_stats():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    try:
        mod = load_module("antfarm", {"seed": 4, "weather_fixed": "rain"})
        mod.start()
        s = mod.stats()
        assert s["weather"] == "rain" and s["weather_src"] == "fixed" and s["rain"] == 0.8
    finally:
        pygame.quit()


def _shelter_after(fixed):
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    try:
        mod = load_module("antfarm", {"seed": 4, "weather_fixed": fixed})
        mod.start()
        mod.colony.nest = mod.colony.nest or __import__(
            "modules.antfarm.nest", fromlist=["Nest"]).Nest()
        mod.colony.nest.opened = True
        mod.colony.food = 1.0
        for _ in range(4):
            mod.update(0.5)
        s = mod.stats()
        for k in ("shelter", "plugged", "plugs", "shelters"):
            assert k in s
        return s["shelter"]
    finally:
        pygame.quit()


def test_weather_shelter_stats():
    assert _shelter_after("rain") == 1
    assert _shelter_after("clear") == 0
