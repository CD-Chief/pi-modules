import os
import types

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from modules.antfarm import palette  # noqa: E402
from tools import sprite_preview as sp  # noqa: E402


def setup_module():
    pygame.init()


def test_loop_walked_both_ways_uses_all_eight_directions():
    segs = sp.segments(sp.LOOP)
    total = sum(s[2] for s in segs)
    seen = set()
    for back in (False, True):
        for dist in range(0, total, 2):
            seen.add(sp.on_loop(segs, dist, back)[2])
    assert seen == set(range(8))


def test_loop_stays_inside_the_scene():
    for x, y in sp.LOOP:
        assert 0 <= x < sp.SCREEN[0] // 2
        assert sp.TUNNEL_W <= y < sp.SCENE_ROWS - 8 - sp.TUNNEL_W   # clear of the status line


def test_walk_pauses_and_resumes():
    d1, moving = sp.walked(sp.WALK_S + 0.1, 6.0, 0.0)
    assert not moving
    d2, _ = sp.walked(sp.WALK_S + sp.PAUSE_S - 0.1, 6.0, 0.0)
    assert d1 == d2 == sp.WALK_S * 6.0
    d3, moving = sp.walked(sp.WALK_S + sp.PAUSE_S + 1.0, 6.0, 0.0)
    assert moving and d3 > d2


def test_load_bank_reports_a_broken_grid_without_raising():
    def broken():
        raise KeyError("x")
    bank, error = sp.load_bank(types.SimpleNamespace(SpriteBank=broken))
    assert bank is None
    assert error.startswith("KeyError")


def test_load_bank_reads_the_real_sprites():
    bank, error = sp.load_bank()
    assert error is None
    assert len(bank.worker) == 2 and len(bank.worker[0]) == 8


def test_render_draws_zoomed_worker_and_scene():
    bank, _ = sp.load_bank()
    font = pygame.font.SysFont("monospace", 13)
    screen = pygame.Surface(sp.SCREEN)
    sp.render(screen, bank, 1.0, None, font, sp.build_scene(), "test")
    body = palette.SPECIES[palette.ACTIVE_SPECIES]["worker"]["body"]
    zoom_area = [screen.get_at((x, y))[:3] for x in range(6, 70) for y in range(18, 80)]
    assert tuple(body) in zoom_area
    tunnel = tuple(palette.WORLD["tunnel"])
    scene_area = [screen.get_at((x, sp.SCENE_TOP + 2 * 36))[:3] for x in range(100, 600, 4)]
    assert tunnel in scene_area


def test_render_shows_the_error_and_keeps_going():
    font = pygame.font.SysFont("monospace", 13)
    screen = pygame.Surface(sp.SCREEN)
    sp.render(screen, None, 0.0, "KeyError: 'x'", font, sp.build_scene())
    red = [screen.get_at((x, y))[:3] for x in range(4, 200) for y in range(sp.SCREEN[1] - 16, sp.SCREEN[1])]
    assert any(r > 200 and g < 120 for r, g, _ in red)


def test_png_mode_writes_a_picture(tmp_path):
    out = tmp_path / "p.png"
    assert sp.main(["--png", str(out)]) == 0
    assert out.stat().st_size > 1000


def test_fine_worker_is_built_for_all_directions_and_frames():
    bank, _ = sp.load_bank()
    assert len(bank.worker_fine) == 2
    assert all(len(row) == 8 for row in bank.worker_fine)
    e, n = bank.worker_fine[0][0], bank.worker_fine[0][6]
    assert (e.get_width(), e.get_height()) == (n.get_height(), n.get_width())   # N is E turned


def test_compare_mode_writes_a_picture(tmp_path):
    out = tmp_path / "c.png"
    assert sp.main(["--compare", "--png", str(out)]) == 0
    assert out.stat().st_size > 1000


def test_half_loops_stay_in_their_half():
    for x, y in sp.HALF_LOOP:
        assert 0 <= x < sp.SCREEN[0] // 4 - sp.TUNNEL_W
        assert sp.TUNNEL_W <= y < sp.SCENE_ROWS - 8 - sp.TUNNEL_W


def test_watch_mode_stops_on_kill(tmp_path):
    import signal
    import subprocess
    import sys
    import time
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, SDL_VIDEODRIVER="dummy")
    p = subprocess.Popen([sys.executable, "tools/sprite_preview.py", "--png", str(tmp_path / "w.png"), "--watch"],
                         cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 20
        while not (tmp_path / "w.png").exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        p.send_signal(signal.SIGTERM)
        assert p.wait(timeout=5) == 0
    finally:
        if p.poll() is None:
            p.kill()


def test_views_pick_side_profile_on_surfaces_and_top_view_on_the_back_wall():
    bank, _ = sp.load_bank()
    floor = sp.view_sprite(bank, 0, 0, (0, 1))
    assert floor is bank.worker_side_fine[0][((0, 1), 0)]
    assert sp.view_sprite(bank, 0, 1, (0, 1)) is floor          # a diagonal step on a floor stays side on
    wall = sp.view_sprite(bank, 1, 6, (1, 0))
    assert wall.get_height() > wall.get_width()                 # climbing: turned upright
    assert sp.view_sprite(bank, 0, 3, None) is bank.worker_fine[0][3]


def test_fine_sprite_feet_touch_the_floor():
    bank, _ = sp.load_bank()
    s = bank.worker_side_fine[0][((0, 1), 0)]
    px, py = sp.place_fine(s, 100, 82, (0, 1))
    assert py + s.get_height() == 2 * 82 + 2 == 2 * (sp.ROOM[3] + 1)


def test_views_use_the_farm_choice_for_the_queen():
    bank, _ = sp.load_bank()
    assert sp.view_sprite(bank, 0, 0, (0, 1), "queen") is bank.queen_side[0][((0, 1), 0)]
    assert sp.view_sprite(bank, 1, 7, None, "queen") is bank.queen_top[1][7]
    assert sp.view_sprite(bank, 0, 6, (1, 0)) is bank.worker_side[0][((1, 0), 6)]


def test_views_mode_writes_a_picture(tmp_path):
    out = tmp_path / "v.png"
    assert sp.main(["--views", "--png", str(out)]) == 0
    assert out.stat().st_size > 1000
