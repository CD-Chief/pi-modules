# Phase 7 block 1: simulated weather in the sky

Phase 7 (weather) in four blocks:
- Block 1 (this plan): a weather model (clear, cloudy, rain, wind) on simulated weather, shown in the sky: cloud cover, darker clouds before and during rain, faster clouds in wind, rain drops, wet soil. `--weather STATE` for checks. Ants do not react yet.
- Block 2: ants in rain: they stay inside, foraging pauses, some plug the entrance (and unplug after); weather events for the auto director (rain starts, storm, strong wind, plugging).
- Block 3: rain washes the spoil mound down; the phase 3 mound wear (`Colony.wear_step`, `SPOIL_WEAR_S`) is removed.
- Block 4: real local weather from Open-Meteo (no key, rounded coordinates from `settings.local.json`), fetched off the frame loop, mapped onto the same states; falls back to the simulated weather of this block when offline.

## Why

- Goal: the sky shows weather that changes over hours, with rain building up and wet soil after, as the base every later weather block reads from.
- Evidence: `Sky.set_weather(cover, gloom)` exists as a hook since phase 1 and is unused outside tests; cloud count, gloom and drift are already cheap (scene cached, rebuilt only when a cloud changes cell). The roadmap orders states then behaviour then real data; a simulated model first gives block 2 and 3 something to test against without the network.
- Alternative: start with Open-Meteo. It needs a network, a thread and a mapping before anything shows, and the offline fallback has to exist anyway; doing the simulated model first makes block 4 a mapping onto it.
- Risk: rain drops force a redraw every frame (the composed frame plus ants, not the scene) and wet soil recolours the whole ground layer. Kept small: at most 90 drops as 1 by 4 pixel fills, wetness in 4 steps (at most 8 recolours per shower). Device check in `docs/owner-todo.md`.
- How we will know: unit tests on the day plan (deterministic, rain share, rain only after cloudy), easing, pre-rain build-up, wetness, sky and renderer hooks; four screenshots (`--weather` clear, cloudy, rain, wind); the device check of CPU in rain.

## Done when

- `modules/antfarm/weather.py` gives a deterministic simulated weather for any local time from the seed: the same seed and time give the same state on every run and after a restart.
- In rain the sky is darker with full cloud cover, drops fall to the ground and stop at the surface, and grass, topsoil and spoil darken as the soil gets wet, then dry over hours. Clouds thicken and darken in the 20 minutes before rain. In wind clouds drift 4 times faster and drops slant.
- `python3 main.py --weather rain` (also clear, cloudy, wind) holds that state; screenshots of all four in `.screenshots/phase-7-block-1/`.
- Stats records carry `weather`, `weather_src`, `rain`, `wind`, `cover`, `wet`.
- Light checks pass (pyflakes, py_compile, the named tests).

## Steps

1. Weather model (`modules/antfarm/weather.py`, `modules/antfarm/config.py`, `tests/test_weather.py`).
   - Config constants (with comments): `WEATHER_STATES = ("clear", "cloudy", "rain", "wind")`; `WEATHER_START = {"clear": 0.5, "cloudy": 0.3, "wind": 0.2}` (state at local midnight, never rain); `WEATHER_NEXT = {"clear": {"cloudy": 0.65, "wind": 0.35}, "cloudy": {"rain": 0.45, "clear": 0.4, "wind": 0.15}, "rain": {"cloudy": 0.75, "wind": 0.25}, "wind": {"clear": 0.5, "cloudy": 0.5}}` (rain only after cloudy); `WEATHER_DUR_H = {"clear": (1.0, 5.0), "cloudy": (1.0, 3.0), "rain": (0.3, 1.5), "wind": (0.5, 2.0)}`; `WEATHER_STRENGTH = {"rain": (0.3, 1.0), "wind": (0.5, 1.0)}` (others 0); `WEATHER_LOOK = {"clear": (0.2, 0.0), "cloudy": (0.75, 0.25), "rain": (1.0, 0.7), "wind": (0.45, 0.1)}` (cover, gloom); `WEATHER_EASE_S = 600.0` (sky-clock seconds for a full 0 to 1 change of cover, gloom, rain, wind); `PRE_RAIN_S = 1200.0`; `WET_UP_S = 1800.0` (full rain soaks the soil in this long), `WET_DRY_S = 10800.0` (dries from 1 to 0); `WEATHER_FIXED_STRENGTH = {"rain": 0.8, "wind": 1.0}`; `WIND_SLANT = 0.5` (screen px sideways per px fallen at wind 1).
   - `day_plan(seed, day)`: `day` a `datetime.date`; `rng = random.Random(f"{seed}:{day.isoformat()}")` (string seeds are stable across runs); start state from `WEATHER_START`, then segments `(state, start_h, end_h, strength)` with durations from `WEATHER_DUR_H` until 24 h; the last segment is cut at 24; next state drawn from `WEATHER_NEXT`; strength from `WEATHER_STRENGTH` (0.0 otherwise), rounded to 2. Cached per day (keep the last two days only).
   - `segment_at(seed, when)` returns `(segment, next_segment)` for a local `datetime` (the next may be the next day's first).
   - `class Weather(seed, fixed=None)`: fields `state`, `strength`, `src` (`"sim"` or `"fixed"`), `cover`, `gloom`, `rain`, `wind`, `wet` (all 0..1), `last` (datetime of the last update or None).
     - `targets(when)`: from the segment: cover and gloom from `WEATHER_LOOK`; rain = strength in rain, else 0; wind = strength in wind, else `0.15 * strength` in rain (a little slant), else 0. Pre-rain: in cloudy with the next segment rain starting within `PRE_RAIN_S`, cover and gloom move linearly from the cloudy look to the rain look by `1 - left / PRE_RAIN_S` (no drops). Fixed: the fixed state with `WEATHER_FIXED_STRENGTH`, no pre-rain.
     - `update(when)`: first call (or fixed) sets every value to its target, `wet` to 1.0 when it rains, else 0.0. Later calls ease by `dt = clamp((when - last).total_seconds(), 0, 3600)`: each of cover, gloom, rain, wind moves toward its target by at most `dt / WEATHER_EASE_S`; `wet` rises by `rain * dt / WET_UP_S` while `rain > 0.05`, else falls by `dt / WET_DRY_S`, clamped 0..1. Returns True when any value changed.
     - `stats()`: `{"weather": state, "weather_src": src, "rain", "wind", "cover", "wet"}` rounded to 2.
   - Tests: same seed and day give the same plan, another seed differs; segments cover 0 to 24 with no gap; rain is only ever preceded by cloudy inside a day and never first; over 60 days the rain share of hours is between 5 and 25 percent; pre-rain cover rises in the last 20 minutes of a cloudy segment before rain; easing moves at most `dt / WEATHER_EASE_S`; wet rises in rain and falls after; fixed "rain" gives rain 0.8 and wet 1 at once; a time jump back gives dt 0.
   - Check: `python3 -m pytest -q tests/test_weather.py`, pyflakes on `modules/antfarm/weather.py tests/test_weather.py`.

2. Sky follows the weather (`modules/antfarm/sky.py`, `modules/antfarm/palette.py`, `modules/antfarm/config.py`, `tests/test_sky.py`).
   - `MAX_CLOUDS = 12` (full cover needs more clouds; clear 0.2 gives 2). `WIND_CLOUD_K = 3.0` (clouds drift `1 + 3 * wind` times faster). `GLOOM_STEP = 0.05` (gloom is rounded to this so easing rebuilds the gradient at most 20 times).
   - Palette `SKY` gains `"rain_cloud": #5d636c` and `"drop": #c8d4e0` (from the demo).
   - `Sky(seed, location, clock, mono=..., weather=None)`. In `refresh`, after the sun: when `weather` is set, `weather.update(when)` and apply `cover`, `gloom` (rounded to `GLOOM_STEP`), `wind` through a new `_apply(cover, gloom, wind)` that sets `cloud_count`, `gloom`, `wind` without calling `refresh`. `set_weather(cover, gloom, wind=0.0)` keeps its signature and calls `_apply` then `refresh(force=True)` as today. The cache key gains `cloud_count`, so a cover change rebuilds the scene.
   - Clouds darken with gloom: cloud colour mixed toward `SKY["rain_cloud"]` by `0.8 * gloom` (under-line from it as today).
   - `move()`: `c.speed * dt * (1 + WIND_CLOUD_K * self.wind)`.
   - Tests: a sky with a fixed "rain" weather has 12 visible clouds and darker clouds than clear at noon; wind moves a cloud 4 times as far in the same time; `set_weather(0)` still gives 0 clouds (render test uses it); an existing test that counts clouds from `MAX_CLOUDS` still passes.
   - Check: `python3 -m pytest -q tests/test_sky.py tests/test_render.py`, pyflakes on `modules/antfarm`.

3. Rain drops and wet soil in the renderer (`modules/antfarm/render.py`, `modules/antfarm/config.py`, `tests/test_render.py`).
   - Config: `RAIN_DROPS_MAX = 90`, `RAIN_FALL_PX_S = 300.0` (screen pixels a real second), `RAIN_DROP = (1, 4)` (w, h in screen pixels, look A), `WET_DARK = {"grass": 0.30, "topsoil": 0.30, "spoil": 0.30}` (look A; deep dirt and clay stay), `WET_STEPS = 4`.
   - `build_lut(palette, light=1.0, wet=0.0)`: materials named in `WET_DARK` multiplied by `1 - k * wet` before the light step.
   - Renderer keys its colour table on `(light, wet step)` (`round(sky.weather.wet * WET_STEPS) / WET_STEPS`, 0 with no weather); `set_light` becomes `set_tone(light, wet)` and recolours only when the pair changes. Sprites keep using `light` only.
   - `Rain` helper in `render.py`: `RAIN_DROPS_MAX` drops `[x, y]` in frame pixels from its own `random.Random(seed ^ 0x8A1)`, stepped by real time (`mono`, injectable) with dt clamped to 0.2 s; the first `round(rain * RAIN_DROPS_MAX)` are active; each falls `RAIN_FALL_PX_S * dt` and moves sideways `WIND_SLANT * wind` times that, wraps in x, and restarts at a random x with y in -20..0 when it reaches `world.surface[x // SCALE] * SCALE`. Drawn with `target.fill(color, (x, y, w, h))` after the frame blit and before the sprite blits, so ants on the surface are in front. Colour: `mix(sky.low, SKY["drop"], 0.7)`.
   - While any drop is active, `draw` treats the frame as changed for the ants path (compose plus sprites), not the scene: no scene rebuild for drops.
   - Tests: `build_lut` with wet 1 darkens grass by 30 percent and leaves dirt; a renderer with fixed "rain" weather returns True from two draws in a row with nothing else changed, and some screen pixels above the ground carry the drop colour; with "clear" the second draw returns False; drops never sit below the surface row of their column.
   - Check: `python3 -m pytest -q tests/test_render.py tests/test_sky.py tests/test_edges.py`, pyflakes on `modules/antfarm`.

4. Wiring, flag and stats (`modules/antfarm/__init__.py`, `main.py`, `tests/test_modules.py`, `tests/test_telemetry.py` if it lists keys).
   - `main.py`: `--weather {clear,cloudy,rain,wind}` (default None): "hold this weather (checks, screenshots)"; `settings["weather_fixed"] = args.weather`.
   - `AntFarm.start`: `self.weather = Weather(self.seed, self.settings.get("weather_fixed"))`, passed to `Sky(..., weather=self.weather)`. Weather is not saved (the plan is deterministic from seed and date; `wet` restarts from the state at start). A new world keeps the weather and the sky. Note: the seed is the world seed, so a new world changes the plan from then on; fine for simulated weather.
   - `stats()` adds `**self.weather.stats()` (or the clear defaults when None).
   - Tests: `parse_args(["--weather", "rain"]).weather == "rain"`, a bad value exits; a module started with `weather_fixed="rain"` reports `weather == "rain"`, `weather_src == "fixed"`, `rain == 0.8`.
   - Screenshots, noon so it is day: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --at 2026-06-21T12:00 --test-workers 10 --weather STATE --screenshot .screenshots/phase-7-block-1/STATE.png` for clear, cloudy, rain, wind. Look at each (Read the image): rain dark with drops and darker topsoil, wind and clear with few clouds.
   - Check: `python3 -m pytest -q tests/test_modules.py tests/test_weather.py tests/test_sky.py tests/test_render.py tests/test_telemetry.py tests/test_recorder.py`, pyflakes on `main.py modules runner`.

5. Docs (`docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/live-farm.md` if it lists stats or flags).
   - Decisions rows: the weather model and numbers, looks A and A, weather on the sky clock and not saved, drops do not rebuild the scene.
   - Owner to-do: device check "Phase 7 block 1": `python3 main.py --weather rain` fullscreen with the browser closed, `top` for 30 s (target under 15 percent CPU, note the number), and look at the rain and wet soil at arm's length; pick drops B or C and wet soil B or C from `docs/design/phase-7-block-1.html` if A looks wrong.
   - Status: block built, light checks, not run (full suite, soak, device check).

## Data model

- No save change. Weather lives in memory and is rebuilt from seed and clock.
- Stats records gain `weather` (str), `weather_src` (`"sim"` or `"fixed"`; block 4 adds `"live"`), `rain`, `wind`, `cover`, `wet` (floats 0..1, 2 places). Additive.
- Settings: none in `settings.local.json` yet (block 4 adds a `weather` section). Module settings key `weather_fixed` (from the flag only).

## Effects on other areas

- Runner: none beyond the new flag in `main.py`.
- Performance: in rain the frame is composed every frame (as when ants move) plus up to 90 small fills; wet steps cost up to 8 full recolours per shower; clouds 12 instead of 8 (sprites built once per colour change). Device check named above.
- Screenshots and tests that count clouds or compare the default sky change (more clouds); fixed by the builder, not by keeping 8.
- The weather timeline follows the sky clock, so `--at` and `--sky-speed` move it too; headless fast-forward (`--speed`) does not (block 2 uses `--weather rain` for its checks).
- `Colony` untouched; mound wear stays until block 3.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (no em dashes, light checks only, commit plainly with no attribution, work on `dev`).
- Ground rules in `docs/roadmap.md` (only changed cells redrawn, light CPU, no memory growth): the drop list is fixed size, no new surfaces per frame.
- The demo `docs/design/phase-7-block-1.html` for colours and looks (A, A).

## Out of scope

- Ants reacting to rain, plugging the entrance, director weather events (block 2).
- Rain washing the mound, removing mound wear (block 3).
- Open-Meteo, network, location rounding, offline fallback switch (block 4).
- Splashes, puddles, lightning, sound.

## Left out on purpose

- Saving the weather: the simulated plan is a pure function of seed and date; only `wet` restarts, which is a few minutes of look.
- Weather on sim time: weather follows the real outside (block 4), so it runs on the sky clock like the sun.
- A separate storm state: a strong rain (strength above 0.7, block 2 names it a storm for the director) keeps four states as the roadmap lists.
- Wet soil by depth (a soaked band under the surface): needs a per-pixel mask and a rebuild of the edge layer; darkening by material is one colour-table change.
- Slanted drop shapes: a vertical 1 by 4 fill moved sideways reads as slant at this size and stays one fill call.

## Decisions

Provisional (overnight); see `docs/owner-review.md`, "Plan phase 7 block 1".
- Looks: rain drops A (short pale streaks), wet soil A (grass, topsoil, spoil darken up to 30 percent). Demo `docs/design/phase-7-block-1.html` shows A, B, C of each. Provisional (overnight).
- Simulated weather numbers: start, next-state weights, durations, strengths, cover and gloom per state, 10 minute easing, 20 minute build-up before rain, soil wet in 30 minutes of full rain and dry in 3 hours (step 1). Provisional (overnight).
- Weather runs on the sky clock, is deterministic from seed and local date, and is not saved. Provisional (overnight).
- Block split: model and sky, then ants, then mound wash, then Open-Meteo. Provisional (overnight).

## Next steps

Review round 1: no blocking findings. Next: plan phase 7 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 7
```
```
pwsh scripts/run-block.ps1 -Phase "phase 7" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 7" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-7.log 2>&1 &
```
