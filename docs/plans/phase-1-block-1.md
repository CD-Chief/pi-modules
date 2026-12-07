# Phase 1, block 1: Runner, terrain and tuning data

## Goal

A fullscreen runner that hosts a module through a small interface, and the ant farm module drawing a fresh random terrain on the 400x240 grid scaled 2x. From this block on, every run (live or headless fast-forward) writes tuning data.

## Done when

- `python3 main.py` shows a new random terrain fullscreen on the touchscreen; `--seed 42` shows the same terrain every time.
- `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --screenshot .screenshots/phase-1-block-1/terrain.png` writes an 800x480 PNG and exits.
- `SDL_VIDEODRIVER=dummy python3 main.py --ticks 100000 --speed 1000` finishes, and `data/antfarm/stats.jsonl` has one line per stats interval with sim time, tick and draw timings, and memory.
- Escape or closing the window exits cleanly; a tap reaches the module's `handle_touch` with grid coordinates.
- Fullscreen on the Pi uses under 10 percent CPU (check with `top`).
- `python3 -m pytest -q tests` passes; `python3 -m pyflakes main.py runner modules tests` is clean.

## Design reference

`docs/design/phase-1-block-1.html` (approved by the owner). This block takes only the terrain from it: uneven surface, grass edge, topsoil, dirt, clay, stones, and the colours. The sky in this block is one flat day colour; the real sky, clouds and day cycle come in block 2. Ants, tunnels and the queen in the demo are for later phases, but their colours go into the palette now.

## Steps

Each step is one commit on `dev`. After each step run pyflakes and pytest for the files it touched.

1. **Settings and module interface.**
   - `runner/__init__.py` (empty), `runner/settings.py`: `load_settings(path="settings.local.json") -> dict`. Defaults merged under the file's values (deep merge for nested dicts). Missing file means defaults only. Invalid JSON raises a clear error naming the file. Defaults: `{"location": None, "data_dir": "data"}`.
   - `settings.example.json` (committed): `{"location": {"lat": 0.0, "lon": 0.0}}` with nothing personal. The real `settings.local.json` already exists on the Pi and is git-ignored; never commit it or print its values.
   - `modules/__init__.py` with `load_module(name, settings) -> Module`: imports `modules.<name>` and calls its `create(settings)`. Unknown name raises `ValueError` listing the available module folders.
   - `modules/base.py`: class `Module` with `start()`, `update(dt)` (dt is sim seconds for one tick), `draw(surface)` (surface is the 800x480 screen), `handle_touch(x, y)` (screen pixels), `stats() -> dict` (default `{}`), `stop()`. All default to no-ops.
   - Tests: `tests/test_settings.py` (defaults, merge, missing file, bad JSON), `tests/test_modules.py` (unknown name error).

2. **Runner loop and CLI.**
   - `runner/loop.py`: class `Clock` for the fixed timestep. `ticks_due(real_dt)` adds `real_dt * speed` to an accumulator and returns how many ticks of `1 / tps` are due, capped at `max_ticks_per_frame` (config, default 5000) so a slow frame can never spiral; the remainder carries over, the excess beyond the cap is dropped.
   - `main.py`: argparse with `--module` (default `antfarm`), `--speed` (float, default 1), `--tps` (default 10), `--fps` (default 15), `--seed` (int, default random), `--windowed`, `--ticks N`, `--screenshot PATH`, `--settings PATH`, `--data-dir PATH`.
   - Display: 800x480, `pygame.FULLSCREEN` unless `--windowed`; mouse cursor hidden in fullscreen. Under `SDL_VIDEODRIVER=dummy` the same code path runs without a screen.
   - Live loop: events (QUIT and Escape exit; `MOUSEBUTTONDOWN` calls `module.handle_touch(x, y)`; the DSI touch arrives as mouse events, no FINGER handling needed), then the due ticks of `module.update(1 / tps)`, then `module.draw(screen)`, `pygame.display.flip()`, `clock.tick(fps)`.
   - `--ticks N`: run N ticks as fast as possible with no drawing, then exit (or take the screenshot if also given). `--screenshot PATH`: draw one frame after any `--ticks`, save it with `pygame.image.save`, create parent folders, exit.
   - `module.stop()` and `pygame.quit()` always run on exit, also on an exception (try/finally).
   - Tests: `tests/test_loop.py` (speed 1 at 10 tps gives 10 ticks per real second; speed 100 gives 1000; cap respected; remainder carried).

3. **Palette and terrain.**
   - `modules/antfarm/config.py`: `GRID_W = 400`, `GRID_H = 240`, `SCALE = 2`, terrain values (surface band 0.18 to 0.30 of the height, max surface step of 1 cell per column so ants can walk it, topsoil depth, clay depth, stone count and size range), `STATS_INTERVAL = 60.0` (sim seconds).
   - `modules/antfarm/palette.py` (the design tokens): `WORLD` (sky day colour for this block, grass x2, topsoil x2, dirt x3, clay x2, stone x2, tunnel, tunnel edge, food) and `SPECIES = {"lasius_niger": {...}}` with worker (gaster/head, thorax, sheen, leg), queen (body, dark, sheen), wing. Leg colour: the demo's `P.leg`; the sprite design itself is open. Colour values exactly from the demo's `P` object. `ACTIVE_SPECIES = "lasius_niger"`.
   - `modules/antfarm/world.py`: cell materials as small ints in one place (`AIR, GRASS, TOPSOIL, DIRT, CLAY, STONE, TUNNEL`). `World(seed)` builds:
     - `surface`: list of 400 ints, the first solid row per column. Built from a few summed sine waves with random phases (as in the demo), then limited to the band, then smoothed so neighbouring columns differ by at most `MAX_STEP`.
     - `cells`: numpy `uint8` array (240, 400) of materials: AIR above the surface, GRASS on the surface row, TOPSOIL, DIRT, CLAY by depth with gently wavy boundaries, STONE blobs placed in DIRT and CLAY only.
     - `shade`: numpy `uint8` array (240, 400), a per-cell colour variant index from the seed, so texture is stable between frames and runs.
     - `dirty`: a set of `(x, y)` cells changed since the last render.
     - Methods: `material(x, y)`, `is_open(x, y)` (AIR or TUNNEL), `dig(x, y)` (soil to TUNNEL, returns the old material, refuses STONE, GRASS and AIR, marks dirty), `in_bounds(x, y)`.
     - All randomness from one `random.Random(seed)`; no global random.
   - Tests: `tests/test_world.py`: same seed gives identical arrays, different seeds differ; surface inside the band and steps at most `MAX_STEP`; material order down each column (AIR, GRASS, TOPSOIL, then DIRT or STONE, CLAY or STONE at the bottom); `dig` opens a dirt cell, marks it dirty, refuses stone and air.

4. **Renderer and the ant farm module.**
   - `modules/antfarm/render.py`: `Renderer(world, palette)`. Builds a lookup table `(material, shade) -> RGB` as a numpy array and draws the whole world once into a 400x240 base surface with `pygame.surfarray.blit_array` (measured: about 4 ms on the Pi). AIR is drawn in a colorkey colour so the sky shows through. Later, only `world.dirty` cells are redrawn with `set_at`, then `dirty` is cleared; a full redraw happens only on start or a new world.
   - `draw(screen)`: fill a 400x240 frame surface with the sky colour, blit the base, then `pygame.transform.scale(frame, (800, 480), screen)` (nearest neighbour, measured under 1 ms). No `smoothscale` anywhere.
   - `modules/antfarm/__init__.py`: `create(settings)` returns `AntFarm(Module)`. `start()` builds `World(seed)` and `Renderer`; the seed comes from the runner (`settings["seed"]`, set by main from `--seed` or random). `update(dt)` advances `sim_time` only. `handle_touch(x, y)` converts screen pixels to grid cells (`x // SCALE`, `y // SCALE`) and stores the last tap for now (used in phase 4). `stats()` returns `{"sim_time", "seed", "dirty_cells"}`.
   - Tests: `tests/test_render.py` with `SDL_VIDEODRIVER=dummy`: a dug cell shows the tunnel colour after a draw; an AIR cell shows the sky colour; the output is 800x480 and each grid cell is a 2x2 block of one colour.
   - Take the screenshot from "Done when" into `.screenshots/phase-1-block-1/`.

5. **Tuning data.**
   - `runner/telemetry.py`: `StatsWriter(path, max_bytes=5_000_000, keep=3)`. `write(record: dict)` appends one JSON line (`json.dumps` with `separators=(",", ":")`, values must be numbers, strings, bools or None). When the file passes `max_bytes` it rotates (`stats.jsonl` to `stats.1.jsonl` up to `keep`, oldest deleted). Opens, appends and closes each write: no file handle held for days.
   - Runner: every `STATS_INTERVAL` sim seconds (read from the module's `stats_interval` attribute, default 60) write one record: `wall_time` (ISO, local, seconds), `sim_time`, `speed`, `tps`, `ticks`, runner numbers `tick_ms_avg` and `draw_ms_avg` (averages since the last record), `fps` (0 in headless runs), `rss_mb` (from `/proc/self/statm`, page size from `os.sysconf`), then the module's `stats()` keys with a `m_` prefix. Path: `<data_dir>/<module>/stats.jsonl`.
   - `tools/stats.py`: prints a short summary of a stats file: number of records, time covered, and first, last, min and max of each numeric column. Plain text, standard library only.
   - Tests: `tests/test_telemetry.py`: lines are valid JSON, rotation keeps at most `keep` old files, a module stats key gets the `m_` prefix.

6. **On the device, docs.**
   - Run `python3 main.py` fullscreen on the touchscreen (from a desktop session: `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 main.py`), check CPU with `top`, tap the screen, press Escape. Stop the owner's browser demo first if it is still on screen (`pkill -x chromium`).
   - Run the headless 100000 tick run and `python3 tools/stats.py data/antfarm/stats.jsonl`; `rss_mb` must not grow across records.
   - README: how to run (fullscreen, windowed, seed, speed, headless, screenshot, stats summary) and the local settings file.

## Data model

- `settings.local.json` (git-ignored): `{"location": {"lat": float, "lon": float}}`. `settings.example.json` committed with zeros.
- `World`: `cells` uint8 (240, 400), `shade` uint8 (240, 400), `surface` list[int] of 400, `dirty` set of (x, y). Materials: `AIR=0, GRASS=1, TOPSOIL=2, DIRT=3, CLAY=4, STONE=5, TUNNEL=6`.
- Stats file: JSON Lines, one object per line, keys as in step 5, module keys prefixed `m_`. New keys may be added later; readers must tolerate missing keys.
- No save files yet (save and resume is phase 2).

## Effects on other areas

- Runner: this block creates it; later modules use the same interface.
- Autostart: none yet (phase 5).
- Performance: draw is a fill, one blit and one scale per frame at 15 fps; the world base is redrawn only for dirty cells.

## Skills and rules for the builder

- CLAUDE.md rules: work on `dev`, one commit per step, plain messages, no attribution, no em dashes in docs or comments.
- numpy for whole-grid work (terrain, rendering). For per-cell loops and later pathfinding use plain Python lists or bytearrays: per-element numpy indexing measured about 11 times slower for BFS on this Pi.
- No new dependencies: standard library, pygame 2.1.2 and numpy 1.24 from the system only.
- Never commit or print `settings.local.json` values.

## Out of scope

- Sky gradient, day and night, clouds, stars, backlight dimming (block 2).
- Ants, tunnels from digging, the queen, save and resume (phase 2).
- Autostart (phase 5), weather (phase 6).

## Left out on purpose

- Ant sprites: not drawn in this block. The thin dash in the demo was hard to recognise; the sprite is chosen from an on-screen sprite demo before phase 2.
- FINGERDOWN touch events: the DSI touch already arrives as mouse events under labwc, so one code path is enough.
- A CSV stats format: JSON Lines tolerates new keys as phases add numbers.

## Decisions

- Grid 400x240 at 2x (owner, after the on-screen demo).
- Lasius niger colours; tunnels paler than soil so dark ants read; sprites turn with direction (owner). The exact ant sprite (size, segment gaps, moving legs, stop-start motion) is open and is settled with an on-screen sprite demo before phase 2.
- Sunrise and sunset from the owner's location, stored only in the git-ignored local settings (owner).
- On restart the colony resumes; a new world comes when the colony dies or on request (owner).
- Tuning data recorded from the start, in live and fast-forward runs (owner).
- Weather follows the real local weather loosely, with a simulated fallback (owner; phase 6).

## Next blocks

- Phase 1 block 2: sky gradient from real sunrise and sunset for the local settings location, stars, drifting clouds, backlight dimming on the same cycle, a weather hook for phase 6.

## Next steps

Review round 1: no blocking findings (`docs/plans/phase-1-block-1-review.md`). Next, plan phase 1 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 1
```
