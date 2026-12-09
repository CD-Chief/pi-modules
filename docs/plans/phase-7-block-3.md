# Phase 7 block 3: rain washes the spoil mound, mound wear removed

Light plan.

Phase 7 (weather) in four blocks:
- Block 1 (done, reviewed): simulated weather in the sky, rain drops, wet soil, `--weather`.
- Block 2 (done, reviewed): ants shelter in rain, storm plug, weather events for the director.
- Block 3 (this plan): rain washes the spoil mound down (grains slide off steep steps, then wash away); the phase 3 mound wear (`Colony.wear_step`, `SPOIL_WEAR_S`) is removed.
- Block 4: real local weather from Open-Meteo, mapped onto the same states; offline falls back to the simulated weather.

## Why

- Goal: roadmap phase 7 "Rain washes the spoil mound down; this replaces the phase 3 wear, which is then removed" (owner, 2026-12-08, decisions row "phase 6 rain washes it down instead").
- Evidence: `Colony.wear_step` removes one grain every 120 sim s, rain or not. Block 2 gives the colony `col.wx["rain"]` every update through `set_weather`, so the colony can read rain without new wiring.
- Alternative: keep the wear and make it faster in rain. The owner asked for the wear to go; a dry mound that never shrinks also shows the digging history between showers.
- Risk: without wear a long dry spell (or `--weather clear`) lets the mound grow; it is bounded already, as `drop_x` moves the drop point outward once a column is `MOUND_MAX_H` high, and total spoil is bounded by the dug cells. In fast-forward a real-clock shower is hundreds of sim hours, so the mound washes flat; that is the intended end state, not a fault.
- How we will know: unit tests on rate, slide, wash, keep, busy columns, no change when dry, save round trip; screenshots of the mound before and after a `--weather rain` run.

## Goal

In rain the spoil mound slumps and thins back toward the old ground; when dry it stays as it is.

## Done when

- `wear_step`, `SPOIL_WEAR_S`, `Colony.worn`, `Colony.wear_acc` and `tests/test_wear.py` are gone; stats no longer carry `worn`.
- While eased rain `>= WASH_RAIN`, the wash timer runs at `dt * rain`; every `WASH_S` of it one spoil grain moves: the top grain of the highest spoil column (same column rule as the old wear: SPOIL above `nest.ground`, outside the keep, no ant, item or food in the column, no grain falling). If a neighbour column (outside the keep, not busy, within 1 to `GRID_W - 2`) has its landing cell `SLIDE_STEP` or more rows lower, the grain slides there (lower side first, ties by rng); else it is washed away.
- Dry (rain below `WASH_RAIN`): nothing moves and the timer does not run.
- Stats carry `washed` and `slid`. The save keeps `washed`, `slid`, `wash_acc` (additive); an old save with `worn` and `wear_acc` loads (keys ignored).
- Screenshots in `.screenshots/phase-7-block-3/` show a lower, wider mound after rain than before.
- Light checks pass (pyflakes, py_compile, the named tests).

## Steps

1. Wash replaces wear (`modules/antfarm/config.py`, `modules/antfarm/colony.py`, `modules/antfarm/state.py`, `modules/antfarm/__init__.py`, delete `tests/test_wear.py`, new `tests/test_wash.py`, `tests/test_colony.py`).
   - Config: remove `SPOIL_WEAR_S`; add (with comments) `WASH_RAIN = 0.2` (eased rain from which the mound washes; same as `SHELTER_RAIN`), `WASH_S = 15.0` (sim s of full rain per moved grain; rain 0.5 takes 30 s), `SLIDE_STEP = 2` (a grain slides to a neighbour whose landing cell is at least this many rows lower).
   - Colony: remove `worn`, `wear_acc`, `wear_step`; add `washed = 0`, `slid = 0`, `wash_acc = 0.0` and `wash_step(dt)`, called where `wear_step` was. Helper `_mound_top(x, nest)`: first non-air row of column x above `nest.ground[x]` when it is SPOIL, else None (from the old loop). `busy` = x of queen, workers, `items` and `foods`. Pick the highest column (ties by `self.rng.choice`, one candidate skips the rng). Remove the cell (`w.set_cell(x, y, W.AIR)`) and set `surface[x]` to the next solid row below, as the old wear did. Slide: for `nx` in `(x - 1, x + 1)` (order shuffled by rng) allowed as above, landing `ly = first solid row of nx - 1`; take the one with the largest `ly` when `ly - y >= SLIDE_STEP`; place `w.set_cell(nx, ly, W.SPOIL, shade)` with the moved cell's shade (`int(w.shade[y, x])`, read before the cell is cleared), `surface[nx] = min(surface[nx], ly)`, `slid += 1`. Else `washed += 1`. Bump `w.surface_rev` once. At most one grain per step: a timer more than one period behind drops the extra periods (as the wear did). No nest yet: return False and leave the timer.
   - Timer: rain from `self.wx["rain"]`; below `WASH_RAIN` return False with the timer kept; else `wash_acc += dt * rain`.
   - Stats: `Colony.stats` drops `worn`, adds `washed`, `slid`; `AntFarm.stats` the same with `c.get(..., 0)`. `tests/test_colony.py` key set updated.
   - Save: `colony_to_dict` drops `worn`, `wear_acc`, writes `washed`, `slid`, `wash_acc`; `colony_from_dict` reads them with `.get` (0, 0, 0.0) and ignores the old keys.
   - Tests (`tests/test_wash.py`, reuse `make` and `run` from `test_spoil.py` and the `mound` helper from the old wear test): dry (rain 0) moves nothing over 100 `WASH_S`; rain 1 moves one grain per `WASH_S`, rain 0.5 one per `2 * WASH_S`, rain 0.1 none; a tall narrow pile slides first (`slid > 0`, spoil cell count unchanged) and a one-high layer washes (`washed` grows, cells drop); a long rain takes every spoil cell above ground and `surface` ends equal to the old surface; keep columns and cells below `nest.ground` untouched; columns with an ant, item or food are left; nothing moves while a grain falls; same seed, same order; no nest, no change; save round trip keeps the three keys, and a dict with `worn`, `wear_acc` and without the new keys loads with zeros.
   - Check: `python3 -m pytest -q tests/test_wash.py tests/test_spoil.py tests/test_colony.py tests/test_state.py tests/test_resume.py tests/test_trails.py`, pyflakes on `modules/antfarm tests/test_wash.py`.

2. Module test and screenshots (`tests/test_modules.py` if it lists stats keys, `tests/test_telemetry.py` if it lists keys).
   - Grep the tests and `tools/` for `worn` and update any that remain.
   - Screenshots: with `--seed 42 --new-world --weather clear` run to a tick count with a visible mound (use the block 2 screenshot count, 73500 ticks with `--brood-speed 200`, or find one with a short headless script on `spoil`) and save `before.png`; then a run that keeps the same world but rains for the second part. Simplest: a short headless script that builds the module, runs T ticks clear, saves a frame, sets `weather_fixed` (or calls `colony.set_weather("rain", 0.8, 0.8, 0.0)` before each update) for another 3000 sim s and saves `after.png`. Keep the script in the scratchpad, not the repo. Read both: lower, wider mound, keep untouched.
   - Check: `python3 -m pytest -q tests/test_modules.py tests/test_telemetry.py tests/test_recorder.py`, pyflakes on `main.py modules runner`.

3. Docs (`docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`).
   - Decisions rows: wear removed (replaces the phase 3 block 7 rows); wash rule and numbers (`WASH_RAIN`, `WASH_S`, `SLIDE_STEP`, highest column first, slide then wash); save keys `washed`, `slid`, `wash_acc`, old `worn`, `wear_acc` ignored.
   - Owner to-do: device check "Phase 7 block 3": after a shower (or with `--weather rain` for half an hour) the mound is lower and wider; dry days leave it alone.
   - Status: block built, light checks, screenshots; not run: full suite, soak, device check.

## Data model

- Save (colony, additive, read with `.get`): `washed` (int), `slid` (int), `wash_acc` (float). `worn` and `wear_acc` are no longer written; old saves that carry them load and ignore them. Save format stays 1.
- Stats records: `worn` removed; `washed`, `slid` added.
- World: unchanged structures; spoil cells move or turn to air, `surface` follows, `surface_rev` bumps (trails rebuild their band as they do after settling).

## Effects on other areas

- Runner, autostart: none.
- Performance: one scan of the farm width per moved grain, at most one every `WASH_S` sim s (about 7 a minute at `--speed 1` in heavy rain); the same scan the wear did every 120 s. In fast-forward the per-update cap of one grain bounds the cost.
- Trails: `surface_rev` bumps rebuild the trail band, as after mound settle.
- Soak and lifecycle runs: mound size now depends on real-clock rain; `stats.jsonl` loses `worn`. `tools/soak.py` and `tools/health.py` do not read it.
- Block 4 reads the same `col.wx`; real rain drives the wash with no change here.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (no em dashes, light checks only, plain commits with no attribution, work on `dev`).
- Ground rules in `docs/roadmap.md` (light CPU, no memory growth, only changed cells redrawn: use `set_cell`).
- Existing patterns: the old `wear_step` column rule, `.get` defaults in `state.py`, `surface_rev` bump after a surface change.

## Out of scope

- Open-Meteo (block 4).
- Water as flowing cells, flooded tunnels, soaking into the nest (parked "later" idea).
- Washing refuse, food or the storm plug.
- A director event for the wash (the `rain` event already films the surface).

## Left out on purpose

- Keeping a slow dry wear: the owner asked for rain to replace it.
- Animating slides through the falling-grain list: one grain every 15 s or more moves one cell sideways; a fall animation would be invisible and would count in `spoil` twice.
- Washing faster with wet soil (`Weather.wet`): rain alone is simpler and close enough; wet lags rain by at most half an hour.

## Decisions

Provisional (overnight); see `docs/owner-review.md`, "Plan phase 7 block 3".
- Wash look B: slide then wash (demo `docs/design/phase-7-block-3.html`, options A wash from the top, B slide then wash, C slide only). Provisional (overnight).
- Numbers: washes from rain 0.2, one grain per 15 sim s of full rain, slides on a step of 2 rows. Provisional (overnight).
- Stats `worn` removed (not kept as an alias). Provisional (overnight).

## Next steps

Review round 2: no blocking findings. Next: plan phase 7 block 4.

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
