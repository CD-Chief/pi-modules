# Phase 11 block 4: wind

## Goal

Grass and shrubs sway with the live wind, and in wind a few leaves and seed fluff drift across the view and settle; settled leaves fade (roadmap phase 11, owner 2026-12-22; look W in `docs/design/phase-11.png`, sway as in `docs/design/phase-11-block-4.html`, option B and 8 leaves built).

All of it is drawing only: no sim change, no save change, no colony random draws. The wind value is the one the weather already gives the sky (`sky.weather.wind`, 0..1; the wind state 0.5 to 1.0, rain only 0.15 times its strength). Wind blows east, as the clouds and the rain slant already do (the builder checks the cloud direction in `sky.py` and matches it).

Load rule (owner 2026-12-22): up to 10 percent more CPU or draw time than before the phase; moving things use cached frames and update only near the camera. Sway starts at wind 0.3, so rain (wind at most 0.15) draws exactly as today; the cost shows only in the wind state.

## Done when

- At wind under `SWAY_MIN` (0.3) the flora layer and compose path are the same as today (no extra surfaces, no extra composes); a test checks that `draw` returns False on a still frame with wind 0.2.
- At wind at or over `SWAY_MIN`, the renderer keeps `SWAY_FRAMES` (4) cached flora frames for the painted span, built lazily (one per draw at most), and shows frame `int(now / SWAY_STEP_S) % 4`; each blade's lean and each shrub point's offset follow `bend = amp * wind_step * (0.6 + 0.4 * sin(2 pi k / 4 + phase))` (downwind only, never upwind), with `amp` `SWAY_PX` (6 frame px at the tip) for blades and half that for shrubs, scaled by the square of the point's height over the plant's height; `phase` per plant from its x (fixed, no random draw).
- Sway frames are dropped (freed) when wind falls under `SWAY_MIN`, and rebuilt when the wind step (wind rounded to `SWAY_WIND_STEP` 0.25), the tone, the surface under a plant or the painted span changes (the same triggers `_paint_flora` has today).
- At wind at or over `DRIFT_MIN` (0.5), leaves (green, yellow, brown) and seed fluff enter at the upwind (west) edge of the view, drift east with a small wobble, at most `DRIFT_MAX` (8) in the air; leaves settle on the surface row and stay `LEAF_STAY_S`, then fade in 4 alpha steps over `LEAF_FADE_S`, at most `SETTLED_MAX` (12) settled (oldest dropped); fluff never settles and leaves at the east edge. Positions are frame px of the world (they stay put when the camera moves), on real time like the rain, on the drift's own random stream.
- Leaves and fluff are drawn after the view's ground and before the ants (as the rain), only those in the view; a frame with leaves in the air redraws without rebuilding the blit list.
- Stats in the renderer block of `_edge_stats`: `sway_ms` (build time since the last record), `sway_builds`, `leaves` (in the air plus settled now); zeros when there is no renderer.
- pyflakes clean; `tests/test_wind.py` passes on the Pi; perf with `--weather wind` within 10 percent of the base commit on draw1, draw2 and CPU, RSS within 10 MB; `--weather rain` unchanged within noise; CI push run green.

## Steps

### 1. Sway maths and drift model (`modules/antfarm/wind.py` new, `config.py`)

- Config (one line each, comments say provisional overnight): `SWAY_MIN = 0.3`, `SWAY_WIND_STEP = 0.25`, `SWAY_FRAMES = 4`, `SWAY_STEP_S = 0.4` (real s per frame), `SWAY_PX = 6.0` (blade tip at wind 1, frame px), `SWAY_SHRUB_K = 0.5`, `DRIFT_MIN = 0.5`, `DRIFT_MAX = 8`, `DRIFT_GAP_S = 2.4` (real s between two at wind 1, times 0.5 to 1.5, divided by the wind), `FLUFF_SHARE = 0.33`, `LEAF_PX_S = (22.0, 5.0)` and `FLUFF_PX_S = (30.0, 1.5)` (east, down, frame px per real s at wind 1; down speed does not scale), `LEAF_STAY_S = 40.0`, `LEAF_FADE_S = 20.0`, `SETTLED_MAX = 12`.
- `wind.py`:
  - `wind_step(wind)`: 0.0 under `SWAY_MIN`, else wind rounded to `SWAY_WIND_STEP` (at least `SWAY_MIN`).
  - `phase(x)`: a fixed phase in 0..2 pi from a plant's column (for example `(x * 2654435761 % 1000) / 1000 * 2 pi`); no random stream.
  - `bend(amp, ph, k)`: `amp * (0.6 + 0.4 * sin(2 pi k / SWAY_FRAMES + ph))`.
  - `class Drift` (same shape as `render.Rain`: `__init__(seed, mono)`, `step(world, wind, view)`, `draw(target, view, light)`): own `random.Random(seed ^ 0xD71F)`; items `[x, y, kind, colour index, wobble phase, t]` in frame px; kind `"leaf"`, `"fluff"`, `"settled"`. `step` returns True when anything in the air or a fade step changed (the frame must redraw). Spawn only while wind >= `DRIFT_MIN` and the view shows sky over the surface (some surface row in the view's x span lies inside the view's y range), at x = view left minus 6, y between the highest surface row in view minus 150 frame px and that row minus 20 (clamped into the view). A leaf whose y reaches the surface row at its x (`2 * world.surface[x // 2]`) becomes settled there with its time; anything past the world's east edge or more than one view width east of the view is dropped. Settled leaves count toward `SETTLED_MAX`, oldest dropped first; a settled leaf past `LEAF_STAY_S + LEAF_FADE_S` is dropped.
  - Sprites per light level, built once and cached (as the bank does with `dim`): leaf 7x4 ellipse in `palette.WIND["leaf"]` (3 colours), fluff the 5x5 star (`(226, 226, 218)` arms, `(250, 250, 244)` centre), settled 7x3 ellipse `palette.WIND["settled"]`, the settled one in 4 alpha copies (255, 191, 128, 64) for the fade.
- Palette: `WIND = {"leaf": _rgbs("#8a9a3a", "#b08a3a", "#5fa046"), "settled": ..."#7a7a3a", "fluff": ...}` from the sheet (`docs/design/phases-9-11-sheets.py` lines 548 to 560).
- Tests (`tests/test_wind.py`, new): `wind_step` 0 under 0.3, 0.5 at 0.55, 1.0 at 1.0; `bend` stays in `[0.2 amp, amp]` (downwind only); `phase` same for the same x; a Drift with a fake clock: nothing spawns at wind 0.4, spawns at wind 1 up to `DRIFT_MAX` in the air; a leaf reaches the surface and settles at its row; a settled leaf fades through 4 steps and is gone after stay plus fade; never more than `SETTLED_MAX` settled; fluff never settles; the Drift's stream does not touch `random` module state.
- Check: `python3 -m pyflakes modules/antfarm/wind.py modules/antfarm/config.py modules/antfarm/palette.py tests/test_wind.py`, `timeout 300 python3 -m pytest -q tests/test_wind.py`.

### 2. Sway frames in the renderer (`render.py`, `plants.py` if needed)

- Split the painting in `_paint_flora` into a helper that paints the span into a given surface with a sway frame index `k` (None for still): blades get `lean + bend(SWAY_PX * ws, phase(2 * plant x + blade dx), k)` (pass a shallow copy of the blade dict with the new lean to `PL.blade_outline`; no change to `plants.py` tables); shrub stem points and leaf circles get `dx + bend(SWAY_PX * SWAY_SHRUB_K * ws, phase(2 * sh x + 1), k) * (max(0, -dy) / sh["h"]) ** 2`; clover and rosettes stay still (low).
- Things on a stem follow it: climbable stems are every clump's tallest blade and one stem per shrub (`AP.stems`, key `src`), and climbers can be on any of them. Add `wind.stem_dx(stem, h_px, ws, k)`: the sideways offset in frame px of the point `h_px` above the stem's foot in frame `k`, with the same amplitude and phase as the painter uses for that blade or shrub (blade: the tip offset scaled as the blade outline moves its midrib, which the builder works out from `blade_outline`'s control point at `0.25 * lean` and tip at `lean`, or approximates as `bend * (h_px / stem height) ** 2`; shrub: the shrub rule above). Use it for the aphid dots in each sway frame, for climbers and milkers (`_build_blits`, where `AP.point` places them) and for a ladybird on a stem. When the sway frame index changes and a climber, milker or stem ladybird is in view, rebuild the blit list (set `ants_changed`). The builder checks one shot that a climber sits on its blade in two different frames.
- The still layer `self.flora` stays as today (world width). Sway frames are span-sized surfaces (`span[1] - span[0]` wide, band height), colorkeyed, in `self.sway = [None] * SWAY_FRAMES`, with `self.sway_key = (wind step, light, wet, flora_key, flora_span)`. In `draw`: `ws = wind_step(wx.wind)` (0 without weather); if `ws` is 0, free `self.sway` (set to Nones) if any; else if the key changed, set all to None; the frame wanted is `int(self.mono() / SWAY_STEP_S) % SWAY_FRAMES`; when it differs from the one last composed, mark `changed` (compose); `_compose_big` blits that sway frame instead of the still layer when it is built, else builds it first (one build per draw at most; a frame not yet built shows the still layer). Count `sway_builds`, add the paint time to `sway_ms`.
- The renderer takes its clock from the existing `mono` argument (store it as `self.mono` if not already; the Rain already gets it), so tests drive frames with a fake clock.
- Stats: `_edge_stats` in `modules/antfarm/__init__.py` adds `sway_ms`, `sway_builds`, `leaves` (leaves from step 3; 0 until then) to both branches and resets `sway_ms`; add the keys wherever a test lists the edge stat keys (grep `root_ms` and `flora_builds` in `tests/`).
- Tests (`tests/test_wind.py`; a renderer on seed 42 as `tests/test_shrubs.py` builds one, with a fake `mono` and a sky whose weather has a settable `wind`): at wind 0.2 a second `draw` with nothing changed returns False and `r.sway` holds no surface; at wind 1 the frame index moves with the clock and `draw` returns True on a step, at most one sway frame built per draw, all 4 after 4 steps; two sway frames differ in pixels in a blade's top part and match near the ground row; wind back to 0.2 frees them; a tone change (set_tone) clears the built frames; `stem_dx` at the stem foot is 0 and at the top matches the painted tip offset within 1 px for a blade stem and a shrub stem; an ant with task `climb` on a stem gets a blit whose x moves with the frame by `stem_dx`.
- Check: pyflakes on `render.py`, `__init__.py`, the test; `timeout 300 python3 -m pytest -q tests/test_wind.py tests/test_shrubs.py`.

### 3. Leaves and fluff in the renderer (`render.py`)

- `self.drift = wind.Drift(seed, mono)` next to `self.rain`. In `draw`, after the rain step: `drifting = self.drift.step(w, wx.wind if wx else 0.0, rect)`; a frame with `drifting` true is drawn (add it to the early `return False` check) but does not set `ants_changed` (no blit rebuild). Draw the drift right after `target.blit(self.big, ...)` and the rain, before the ant blits, with the current light.
- `leaves` stat from `len(self.drift.items)`.
- Tests (`tests/test_wind.py`): at wind 1 with a fake clock the renderer draws frames with leaves (a pixel in a leaf colour appears in the view after some steps); at wind 0.4 no leaf; a still frame at wind 0.4 with no settled leaves returns False; settled leaves in view force a redraw only on a fade step.
- Check: pyflakes on `render.py`, the test; `timeout 300 python3 -m pytest -q tests/test_wind.py`.

### 4. Perf, screenshots, docs

- Perf (the block changes drawing): `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather wind --json .screenshots/phase-11-block-4/perf-wind.json` on the new code and the same on the base commit (7f1b118, in a `git worktree` under the scratchpad, removed after), then one `--weather rain` run on the new code against block 3's numbers (tick 1.347, draw1 3.20, draw2 4.14, CPU 13.2, RSS 157.2). Record all three in `docs/decisions.md`. Over 10 percent on draw or CPU in wind: first try `SWAY_STEP_S` 0.6, then `SWAY_FRAMES` 2 (record which); do not cut leaves.
- Screenshots (`.screenshots/phase-11-block-4/`, git-ignored): `main.py --screenshot` with `--weather wind` (and `--at` noon) at the default view; if a leaf or sway does not show in one shot, a short script drawing two sway frames side by side is enough. No new-world run.
- Docs: `docs/decisions.md` rows (numbers chosen, perf, the cluster blade rule), `docs/status.md`, `docs/owner-todo.md` device check (sway and leaves in a real wind spell; CPU in wind on the device).
- Push `dev`, wait once for the CI push run, fix failing tests at most twice.

## Live-save check

None: no balance change (drawing only).

## Time budget

About 30 minutes. No headless grow run. Three short `tools/perf.py` runs (wind base, wind new, rain new). No CI lifecycle run (no balance change).

## Data model

None saved. Runtime only: `Renderer.sway` (list of 4 surfaces or None), `sway_key`, `sway_shown`, `sway_builds`, `sway_ms`, `drift` (a `wind.Drift`: items list, own random stream, last clock). New config constants as listed; palette `WIND`. Stat keys `sway_ms`, `sway_builds`, `leaves` added (additive).

## Effects on other areas

- Runner: none. Other modules: none.
- Performance: in the wind state a compose every `SWAY_STEP_S` (about 2.5 a second) and 4 span-sized surfaces (about 1600 x 300 x 4 bytes each, about 8 MB in all, freed when the wind drops); leaves are at most 20 small blits. Rain and calm draw as today.
- Director: none (the `wind` camera event exists since phase 7).

## Skills and rules the builder must load and keep

- CLAUDE.md rules (light checks only, push `dev`, no attribution, no em dashes).
- No sim change: nothing in `colony.py`, `workers.py`, `state.py`; no `col.rng` draws; no save keys.
- Cached frames only; nothing repainted per frame; drift on real time like `Rain`.
- Never pin another seed to make a test pass.

## Out of scope

- Wind direction from the live forecast (Open-Meteo direction is not fetched; wind blows east).
- Leaves falling from the shrubs themselves, leaves piling up, ants carrying leaves.
- Sway of clover and rosettes; sway frames at finer steps than 4.
- The phase check (block 5).

## Left out on purpose

- Per-frame repaint of plants: too costly (42 ms a repaint); 4 cached frames instead.
- Wind from the live direction: the weather code has no direction; east matches clouds and rain.
- Swaying in rain: rain is the heaviest case already and its wind is 0.15 at most.
- Saving leaves: decoration on real time; a reload starts clear.

## Decisions

- Sway amplitude B (6 frame px at the tip at wind 1, shrubs half), 4 frames at 0.4 s, from wind 0.3; leaves from wind 0.5, at most 8 in the air and 12 settled, stay 40 s then fade over 20 s; fluff one in three; wind blows east; climbers, ladybirds and aphid dots move with their stem (`stem_dx`). Provisional (overnight); options side by side in `docs/design/phase-11-block-4.html`; see `docs/owner-review.md`.

## Next blocks

- Block 5: phase check (lifecycle and soak on CI, perf against the pre-phase numbers, merge readiness for the owner).

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-11-block-4.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-11-block-4.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-11-block-4.md -OpusEffort medium -NoQuestions > .run-block/phase-11-block-4.log 2>&1 &
```
