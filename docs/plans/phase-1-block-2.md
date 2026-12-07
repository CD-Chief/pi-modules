# Phase 1, block 2: Sky, day cycle, clouds and dimming

## Goal

The sky follows the real sun at the owner's location: a gradient that runs from night through twilight, sunrise and day to sunset, stars at night, slowly drifting clouds, slightly darker ground at night, and the backlight dimmed after dark. A weather hook is ready for phase 6. The runner stops redrawing the screen when nothing changed, to keep CPU low.

## Done when

- `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --at 2026-12-07T12:00 --screenshot .screenshots/phase-1-block-2/noon.png` shows a blue day sky with clouds; the same with `T23:00` shows a dark sky with stars and slightly darker ground; `T08:00` and `T16:00` (near sunrise and sunset in December at UK latitudes; if the local settings give other times, use about 10 minutes after the local sunrise and 10 minutes before the local sunset, from `sun.sun_times`, without writing the times or the location into any committed file) show warm dawn and dusk colours. All three are 800x480 and match the demo's look.
- `sun.sun_times` gives sunrise and sunset at Greenwich (51.48 N, 0.0) within 4 minutes of the published times on 2026-06-21 and 2026-12-21 (see step 1).
- Live fullscreen: the backlight file goes to the night level when the sun is below -6 degrees, back to full by +3 degrees, and is restored to its starting value on exit. A tap while dimmed brings full brightness for 60 seconds and does not reach the module.
- With `--sky-speed 720` a full day passes on screen in 2 minutes with smooth colour changes and no jumps.
- Frames that did not change are not flipped; the stats file shows `flips` well below `fps * 60` per record when only clouds move.
- Fullscreen CPU under 10 percent with the sky and clouds running (check with `top`, browser closed).
- `python3 -m pytest -q tests` passes; `python3 -m pyflakes main.py runner modules tests tools` is clean.

## Design reference

`docs/design/phase-1-block-2.html`. Build: the sky keyframes, stars, cloud style A (flat blocks), ground dimming "slight" (20 percent). Cloud style B and the other dimming levels are alternatives shown for the owner; not built. Cloud drift in the demo is not animated; the speed is set in step 5.

## Steps

Each step is one commit on `dev`. After each step run pyflakes and pytest for the files it touched.

1. **Sun position and the sky clock.**
   - `runner/sun.py`, standard library only:
     - `solar_elevation(when, lat, lon) -> float` degrees, `when` an aware `datetime`. NOAA formulas, no refraction: convert to UTC; `jd` Julian day (with the fraction of the day); `jc = (jd - 2451545) / 36525`; `L = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360`; `M = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)`; `e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)`; `C = sin(M) * (1.914602 - jc * (0.004817 + 0.000014 * jc)) + sin(2M) * (0.019993 - 0.000101 * jc) + sin(3M) * 0.000289`; `app = L + C - 0.00569 - 0.00478 * sin(125.04 - 1934.136 * jc)`; `eps0 = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60`; `eps = eps0 + 0.00256 * cos(125.04 - 1934.136 * jc)`; `decl = asin(sin(eps) * sin(app))`; `y = tan(eps / 2) ** 2`; `eqt = 4 * degrees(y * sin(2L) - 2e * sin(M) + 4e * y * sin(M) * cos(2L) - 0.5 * y * y * sin(4L) - 1.25 * e * e * sin(2M))` minutes; `tst = (utc_minutes_of_day + eqt + 4 * lon) % 1440`; hour angle `ha = tst / 4 - 180`; `zenith = acos(sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(ha))`, clamped argument; return `90 - zenith`. Angles in degrees where written, converted with `radians` inside the trig calls.
     - `is_morning(when, lon) -> bool`: true when the local solar time (`tst` above) is before noon (720 minutes). Used to choose sunrise or sunset colours.
     - `sun_times(day, lat, lon, tz) -> (sunrise, sunset)`: aware datetimes in `tz` for the local calendar `day` (a `date`), where the elevation crosses -0.833 degrees. Scan the local day in 10 minute steps, then bisect each crossing to under 10 seconds. Either value is `None` when there is no crossing (polar day or night).
     - `default_location(tz_offset_hours) -> (lat, lon)`: `(0.0, 15.0 * tz_offset_hours)`, used when `settings["location"]` is None, so a box with no location still gets sunrise near 06:00 and sunset near 18:00 local.
     - `class SkyClock(at=None, speed=1.0, wall=None, mono=time.monotonic)`: `now() -> aware datetime`. With `at is None` and `speed == 1` it returns the real local time on every call (`datetime.now().astimezone()`), so a clock corrected by NTP after boot is followed at once. Otherwise it returns `start + (mono() - mono0) * speed`, where `start` is `at` (naive values taken as local time) or the real time at creation. `wall` is injectable for tests.
   - `main.py`: new options `--at ISO` (fixed start time for the sky, for screenshots and checks) and `--sky-speed FLOAT` (default 1). Stored in settings as `settings["sky_at"]` (ISO string or None) and `settings["sky_speed"]`, so the runner and the module each build their own `SkyClock` from the same values. Invalid `--at` exits with a clear argparse error.
   - Tests `tests/test_sun.py`: Greenwich (51.48, 0.0) on 2026-06-21: sunrise 03:43 UTC and sunset 20:21 UTC within 4 minutes; on 2026-12-21: sunrise 08:04 UTC and sunset 15:54 UTC within 4 minutes; noon elevation on 2026-06-21 between 61 and 63 degrees; elevation below -30 at 00:00 UTC on 2026-12-21; equator (0, 0) on 2026-03-20 near 12:07 UTC above 88 degrees; polar night at (78.2, 15.6) on 2026-12-21 gives `(None, None)`; `is_morning` true at 09:00 and false at 15:00 UTC for lon 0; `SkyClock` with an injected `mono` advances `speed` times faster; naive `at` is read as local time. Never use the owner's location in tests or output.

2. **Backlight.**
   - `runner/settings.py` defaults gain `"backlight": {"enabled": true, "path": "/sys/class/backlight/10-0045/brightness", "day": 255, "night": 40, "wake_seconds": 60}` (deep merge keeps a partial local override working).
   - `runner/backlight.py`:
     - `level_for(elev, day, night)`: `day` at or above +3 degrees, `night` at or below -6, linear between, rounded to int.
     - `class Backlight(path, day, night, wake_seconds, mono=time.monotonic)`. `open()` reads the current value (kept as `original`) and checks that the file is writable; on any `OSError` or bad value it prints one line to stderr naming the path and the reason, and the object stays disabled (every later call is a no-op). `update(elev)` is called by the runner at most once every 10 real seconds; it computes the target (`day` while a wake is active, else `level_for`) and writes only when the value differs from the last one written. `wake() -> bool`: returns True and starts a wake of `wake_seconds` if the current level is below `day`, else False. `restore()` writes `original` back. `level` attribute: last value written, or None when disabled.
     - Writes are `open(path, "w")`, write the int as text, close. No file handle held.
   - `main.py`: the backlight runs only in a live fullscreen run (not `--windowed`, not under `SDL_VIDEODRIVER=dummy`, not with `--ticks` or `--screenshot`) and only when `backlight.enabled`. The runner builds its own `SkyClock` and computes the elevation from `settings["location"]` (or `default_location` from the local UTC offset). In `live_loop`, on `MOUSEBUTTONDOWN`: if `backlight.wake()` returns True the tap is used up and not passed to the module; otherwise `module.handle_touch(x, y)` as before. On exit (the existing `finally`) call `restore()` before `pygame.quit()`.
   - Tests `tests/test_backlight.py` with a temp file: `level_for` at +10, +3, -1.5, -6, -20; writes only on change; a missing or read-only path disables it with one stderr line and no exception; `wake()` holds `day` for `wake_seconds` with an injected `mono`, then returns to the schedule; `wake()` at full day returns False; `restore()` writes the original value.

3. **Skip unchanged frames; exact stats times.**
   - `modules/base.py`: `draw(surface)` may return False to say the surface did not change since the last call; any other return (including None) means it changed. Document this in the docstring. Additive: modules that return nothing keep working.
   - `main.py` `live_loop`: call `pygame.display.flip()` only when `draw` did not return False. Still call `draw` every frame (the module decides what changed) and keep `fps_clock.tick(args.fps)`.
   - `Recorder`: count `flips` since the last record; compute `sim_time` as `total_ticks * dt` from an integer tick counter instead of summing `dt` (review round 1 note 3), so records fall on exact `stats_interval` boundaries. The record gains `flips` (int) and `brightness` (the backlight's `level`, or None).
   - `runner/telemetry.py`: `build_record` takes an optional `extra` dict merged in before the module keys (no prefix), used for `flips` and `brightness`.
   - Tests: `tests/test_telemetry.py` gains a check that `extra` keys appear unprefixed; a new test in `tests/test_loop.py` or `tests/test_recorder.py` runs `Recorder.run_ticks` with a stub module at `tps=10` for 1800 ticks and checks the stats records have `sim_time` exactly 60.0, 120.0, 180.0.

4. **Sky colours and stars.**
   - `modules/antfarm/palette.py`: `SKY` with keyframes taken from the demo: `"night": ("#0b1030", "#1a2350")`, `"twilight": ("#1a2350", "#3a3d6a")`, `"sunrise": ("#e3906a", "#f2c48a")`, `"sunset": ("#d9785a", "#f0b27a")`, `"day": ("#6fa8dc", "#a9d0ef")` as RGB tuples (top, low), plus `"star": "#e8ecff"`, `"cloud": "#ffffff"`, `"gloom": "#7a8088"`. `WORLD["sky"]` stays (the day top colour) for code that still reads it.
   - `modules/antfarm/config.py`: `SKY_H = 72` (rows of gradient, equal to `ceil(SURFACE_MAX * GRID_H)`; rows below are always ground), `STAR_COUNT = 40`, `NIGHT_GROUND_DIM = 0.2`, `LIGHT_LEVELS = 8`, `SKY_UPDATE_S = 1.0` (real seconds between sun recomputes).
   - `modules/antfarm/sky.py`, pure functions first:
     - `sky_colors(elev, morning) -> (top, low)`: keyframes at -18 (night), -6 (twilight), 0 (sunrise if `morning` else sunset), +8 (day); night below -18, day above +8, linear RGB mix between neighbours, rounded to ints.
     - `daylight(elev) = clamp((elev + 6) / 14, 0, 1)`; `star_amount(elev) = clamp((-4 - elev) / 8, 0, 1)`; `ground_light(elev)`: `1 - NIGHT_GROUND_DIM * (1 - daylight(elev))`, rounded to the nearest `1 / LIGHT_LEVELS`.
     - `class Sky(seed, location, clock)`: `location` a `(lat, lon)` pair (the module resolves None with `sun.default_location`), `clock` a `SkyClock`. Stars: `STAR_COUNT` positions from `random.Random(seed)` in rows 0 to `SKY_H - 7`, each with brightness 1.0 (30 percent) or 0.6. `surface`: a 400 x `SKY_H` pygame surface. `refresh(force=False) -> bool`: at most once per `SKY_UPDATE_S` of real time (or when forced) recompute elevation and morning flag; rebuild `surface` only when the `(top, low)` pair or the star amount changed: one `fill` per row for the gradient (row y gets `mix(top, low, y / SKY_H)`), then each star with `set_at`, coloured `mix(row colour, star, star_amount * brightness)` when `star_amount > 0`. Returns True when the surface was rebuilt. Attributes `elev`, `light` (`ground_light`).
   - Tests `tests/test_sky.py` with `SDL_VIDEODRIVER=dummy`: `sky_colors` returns exactly the keyframe colours at -18, -6, 0 (both flags) and +8, and day at +40, night at -40; values between keyframes lie between them; `star_amount` 0 at -4 and 1 at -12; `ground_light` 1.0 by day and 0.8 at night; `Sky.refresh` with a fake clock at night puts star pixels brighter than their row, and at noon has none; a second `refresh` within `SKY_UPDATE_S` returns False; same seed gives the same stars.

5. **Clouds and the weather hook.**
   - `modules/antfarm/config.py`: `MAX_CLOUDS = 8`, `CLOUD_W = (24, 60)` cells, `CLOUD_Y = (3, 29)`, `CLOUD_SPEED = (0.2, 0.6)` cells per real second (a cloud crosses the screen in 11 to 33 minutes), `DEFAULT_CLOUD_COVER = 0.4`.
   - `sky.py`: `MAX_CLOUDS` clouds made at start from the same seeded rng: width, row, speed, start x. Visible clouds: the first `round(cover * MAX_CLOUDS)`. Sprite style A from the demo: with `u = max(2, round(w / 8))`, a body `w` by `2u` at row `u`, and a top bump `0.45w` by `u` at x offset `0.2w`, drawn opaque in the cloud colour on a colorkey background, one sprite per cloud, rebuilt only when the cloud colour changes. Cloud colour: `mix(low, SKY["cloud"], 0.35 + 0.5 * daylight(elev))`.
   - Drift uses real time from the injected `mono` (not sim time and not `--sky-speed`), so a faster colony clock never makes clouds race: `x += speed * real_dt`, wrapping from `GRID_W` to `-w`. `move() -> bool` returns True when any visible cloud's integer x changed.
   - Weather hook: `set_weather(cover=DEFAULT_CLOUD_COVER, gloom=0.0)`, both clamped to 0..1. `cover` sets the visible count; `gloom` mixes both sky colours toward `SKY["gloom"]` by `0.6 * gloom` before the gradient is drawn and forces a rebuild. Phase 6 calls it; nothing in this block changes it from the default.
   - Tests in `tests/test_sky.py`: cover 0 shows no clouds and cover 1 shows `MAX_CLOUDS`; `move` with a fake `mono` advanced by 10 s moves each cloud by `speed * 10` and wraps; clouds are darker at night than at noon; `gloom=1` makes the day top colour greyer; `set_weather(2, -1)` clamps.

6. **Renderer and module wiring.**
   - `render.py`: `Renderer(world, palette, sky)`. `set_light(light)`: when the light level changed, rebuild the LUT scaled by `light` (soil, grass, stone and tunnel colours times `light`, rounded) and do a full redraw of the base (about 4 ms, at most a few times per twilight). `draw(screen) -> bool`: call `sky.refresh()` and `sky.move()`; apply `set_light(sky.light)`; if nothing changed (sky not rebuilt, no cloud moved, no light change, `world.dirty` empty, frame already drawn once at this screen size) return False without touching the screen. Otherwise compose the 400x240 frame: blit `sky.surface` at (0, 0), blit the visible cloud sprites at their integer positions, blit the base (AIR stays colorkeyed), scale to the screen as now, return True. No fill of the whole frame is needed any more (rows from `SKY_H` down are always ground).
   - `modules/antfarm/__init__.py`: `start()` builds `SkyClock` from `settings["sky_at"]` and `settings["sky_speed"]`, the location from `settings["location"]` (a dict with `lat` and `lon`) or `sun.default_location` from the local UTC offset, then `Sky(seed, location, clock)` and the renderer. `draw` returns the renderer's result. `stats()` adds `sun_elev` (one decimal) and `light`. Never put the location itself in stats or logs.
   - Tests: update `tests/test_render.py` for the new constructor; the "air is sky" test pins the clock to a noon time and checks the top row is the day top colour; new tests: a second `draw` with nothing changed returns False and leaves the screen untouched; after `world.dig` the next `draw` returns True; at night the dirt colour on screen is darker than by day (by the 0.8 factor, within rounding).
   - Take screenshots into `.screenshots/phase-1-block-2/`: `noon.png` (`--at 2026-12-07T12:00`), `dawn.png` (`T08:00`), `dusk.png` (`T16:00`), `night.png` (`T23:00`), all with `--seed 42`. Compare with the demo panels; list any difference in the build notes.

7. **On the device, docs.**
   - Close the owner's browser if it is still on screen (`pkill -x chromium`). From a desktop session: `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 main.py`. Check CPU with `top` for at least 30 seconds (target under 10 percent).
   - Dimming check: run fullscreen with `--at` set to 30 minutes after today's local sunset and `--sky-speed 60` for about 2 minutes; read `/sys/class/backlight/10-0045/brightness` while it runs (it should fall to 40) and after Escape (back to the starting value). Run once with `--sky-speed 720` and watch a day pass.
   - Short headless run: `SDL_VIDEODRIVER=dummy python3 main.py --ticks 100000 --speed 1000`, then `python3 tools/stats.py data/antfarm/stats.jsonl`: `sim_time` on exact 60 s steps, `rss_mb` flat.
   - README: `--at`, `--sky-speed`, the `backlight` settings (with the default values and how to turn it off with `"enabled": false`), what a tap does when dimmed. `settings.example.json` gains the `backlight` block with the defaults.

## Data model

- `settings.local.json` (git-ignored), additive: optional `"backlight": {"enabled": bool, "path": str, "day": int, "night": int, "wake_seconds": number}`. Defaults as in step 2. `location` unchanged.
- Settings dict at run time also carries `sky_at` (ISO string or None) and `sky_speed` (float), from the CLI.
- Stats records, additive: runner keys `flips` (int), `brightness` (int or None); module keys `m_sun_elev` (float), `m_light` (float).
- Module interface, additive: `draw` may return False for "unchanged".
- No save files.

## Effects on other areas

- Runner: reads the sun and owns the backlight (device-level, no ant knowledge). `runner/sun.py` is a general helper that modules may import.
- Other modules: none exist; the `draw` return value is optional.
- Performance: per frame, at most one sky blit, up to 8 small cloud blits, the base blit and the scale; most frames skip the flip entirely because clouds move about one cell every 2 to 5 seconds. Sun recompute once a real second (microseconds). LUT rebuild and full base redraw only when the ground light level changes (8 levels).
- Autostart (phase 5): the sky clock follows the wall clock live, so a boot before NTP sync corrects itself.
- Backlight: a crash could leave the screen dim until the next start; phase 5's restart handles that.

## Skills and rules for the builder

- CLAUDE.md rules: work on `dev`, one commit per step, plain messages, no attribution, no em dashes in docs or comments.
- No new dependencies: standard library, pygame 2.1.2 and numpy 1.24 from the system. No astronomy library.
- Never commit, print or log `settings.local.json` values or the computed location. Tests use Greenwich, the equator and Svalbard only.
- No per-frame allocations: surfaces and sprites are made once and rebuilt only on a colour or level change.
- No `smoothscale`; the scale stays nearest neighbour.

## Out of scope

- Rain, wind, real weather data (phase 6; only the hook now).
- Ants, digging, save and resume (phase 2).
- Autostart and crash restart (phase 5).

## Left out on purpose

- Moon and moon phases: nice to have, not in the roadmap; parked.
- Twinkling stars: would force a redraw every frame at night for little gain.
- Per-pixel alpha clouds: opaque tinted sprites look the same on a flat gradient and cost less.
- Sun disc in the sky: the sun is low or absent in winter here and would need its own position mapping; the colours already carry the time of day.
- Turning the backlight fully off at night: set `"night": 0` in local settings if wanted; the default keeps the farm visible.

## Decisions

- Sky colours follow the sun's elevation (NOAA formulas, computed locally), not fixed clock hours, so the cycle matches the season. Keyframe colours from the approved block 1 demo.
- Runner owns the backlight; module owns the sky. Both build their own sky clock from the same settings.
- Cloud style A (flat blocks, as in the approved demo): provisional (overnight). Style B shown in `docs/design/phase-1-block-2.html`.
- Night backlight level 40 of 255, full from +3 degrees, night from -6 degrees, wake for 60 s on a tap: provisional (overnight). All in local settings, so the owner can change them without code.
- Ground 20 percent darker at full night ("slight"): provisional (overnight). One constant, `NIGHT_GROUND_DIM`.
- Cloud drift 0.2 to 0.6 cells per real second, default cover 0.4: provisional (overnight). Constants in `config.py`.
- No location set: sunrise near 06:00 and sunset near 18:00 local from the UTC offset.

## Next blocks

- Phase 1 is complete after this block (runner, terrain, sky, dimming). Phase 2 block 1 starts with the ant sprite demo, the ant entity and stop-start walking.

## Next steps

Review round 1: no blocking findings. Phase 1 is complete. Do the device checks in docs/owner-todo.md first, then merge:

```
git checkout main
```
```
git merge --no-ff dev -m "Merge dev into main"
```
```
git checkout dev
```
```
/clear
```
```
/model opus
```
```
/plan-next phase 2
```
