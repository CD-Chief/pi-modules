# Phase 5 block 3: the food store and tap to drop food

Roadmap: `docs/roadmap.md`, "Phase 5: Foraging and pheromones". Phase 5 is split in three blocks; this is the last.

- Block 1 (done, reviewed): food items on the surface, found only by touch.
- Block 2 (done, reviewed): trail pheromone grid, foragers lay trail home, searchers choose to follow, trails fade.
- Block 3 (this plan): the two minor fixes from the block 2 review; a drawn food store heap in the founding chamber that rises and falls with `colony.food`; counters that show the colony eats in proportion to its size; a tap on the surface drops a food item there; director events "trail" and "drop"; the phase "Done when" check.

After this block phase 5 is fully planned. Closing the phase (push `dev`, CI green, lifecycle run, merge) is the owner's.

## Goal

The owner can see the colony's food: a small heap of seeds and honeydew drops on the founding chamber floor, at the end the ants come in from, that grows when foragers bring loads home and shrinks as workers, larvae and the queen eat. The owner can feed the colony: a tap on the ground or sky above it drops one food item on the surface under the tap, and ants find it the normal way (by touch, then by trail). The auto director cuts to a dropped item and, now and then, follows an ant that takes up a trail. Counters show that what the colony eats grows with its size and that the store never goes below 0.

## Done when

- Review fixes (step 1): a `Trails` built on a world whose `surface` is later lowered still steps, decays and clears the uncovered cells (test: build, lower one column's `surface`, lay on an uncovered cell, run `fade_s()` plus a step: `trail_cells` 0 and `empty` True); a follower that leaves `FORAGE_RANGE` gets `trail_wait = PHER_RECHECK_S` (test).
- Store heap (step 2): `food.store_count(food)` is `ceil(STORE_PELLETS * food / FOOD_MAX)` clamped to 0..`STORE_PELLETS`, 0 only at food 0; `food.store_layout(nest, n)` gives n pellets `(kind, left, top)` in screen pixels, rows of `STORE_ROWS` (5, 4, 3), packed from the near end of the founding chamber floor (the end opposite `pile_anchor(nest, 0)`), every pellet inside the chamber (top row at or below the chamber top, bottom on the floor); the kinds follow a fixed pattern (same n, same heap). The renderer draws the heap behind the brood pile and rebuilds it only when the count or the light changes (test: a pixel in the heap area differs from the tunnel colour at food 1 and equals it at food 0).
- Eating (step 3): stats carry `food_in` (food stored from loads, cumulative) and `food_used` (food taken out by worker meals, nurse feeding and the queen, cumulative), both saved and read with `.get`. Test: with the store held full, the food used per colony day by 2N hungry workers is 1.6 to 2.4 times that of N (meals only, nurses off); over a seeded run `colony.food` never goes below 0 and `food_in - food_used` matches the change in `colony.food` within 0.01 (losses from clamping at `FOOD_MAX` counted as `food_over`, also a stat).
- Tap to drop (step 4): `AntFarm.handle_touch(sx, sy)` maps the screen point through the camera view (zoom and pan) to a cell; after `FOOD_TAP_WAIT_S` of real time with no double tap, one item is dropped on the surface of that column if the tap was in the sky or at most `FOOD_TAP_BELOW` cells under the surface; a double tap in that time cancels it (camera gesture only). Rules: no drop while the end card shows or before a nest exists; a column in the nest's keep moves to the nearest column outside it; a column within `FOOD_GAP` of an item drops nothing; at most `FOOD_DROP_MAX` dropped items on the surface at once. The item has `dropped: True`, a kind drawn with the spawn weights, full loads; `food_dropped` counts drops (stat, saved). Tests for each rule, the mapping at zoom 1 and zoom 3 panned, and that the block 1 touch test still passes for a dropped item (found only by touch).
- Director (step 5): `CAM_EVENTS` gains `"drop"` (weight 8, decay 60, zoom 2, in `CAM_PREEMPT`) and `"trail"` (weight 5, decay 90, zoom 2); a drop emits `"drop"` at the item; an ant that chooses to follow emits `"trail"` with itself as the ant. Tests: a drop while the director holds a close-up cuts to it at the next director step; a follow emits one event per ant (merged).
- Phase check and tuning (step 6): seed 42 to colony day 60 as in blocks 1 and 2: peak workers within 25 percent of 6, `deaths_hunger` at most 2, `food` in `stats.jsonl` never below 0 and both rising and falling between records (counts written down), `food_in`, `food_used`, `food_over` written in one decisions row. The phase "Done when" lines each named with the test or run that shows them, in the build notes.
- Screenshot: `.screenshots/phase-5-block-3/store.png`, the founding chamber zoomed (`--camera 4,X,Y` on the chamber) with a heap visible.
- Light checks pass: `python3 -m pyflakes modules/antfarm tests main.py` and `python3 -m pytest -q` on the changed and new test files.

## Steps

### 1. Two trail fixes from the block 2 review

Files: `modules/antfarm/world.py`, `modules/antfarm/colony.py`, `modules/antfarm/trails.py`, `modules/antfarm/workers.py`, `tests/test_trails.py`.

- `World` gains `surface_rev` (int, in memory, 0); bump it wherever `surface` is written after the world is built (today `colony.py` near lines 692, the mound settle, and 741, `wear_step`; grep `surface\[x\] =` to be sure). `Trails` keeps the rev it built its band and above-ground mask from and rebuilds both at the start of `step` when it differs (the band is `max(surface) + 1` then). Cells that were in the old band and are not in the new one are zeroed, so nothing is left outside the stepped rows. No change in cost when nothing changed.
- `workers.py`: a follower that turns back at `FORAGE_RANGE` gets `a.trail_wait = C.PHER_RECHECK_S` (the `_lost` path). Update the decisions row of 2026-12-09 that says "with no wait" by a new row (do not edit the old one).
- Tests as in "Done when".
- Check: `python3 -m pyflakes modules/antfarm tests/test_trails.py`, `python3 -m pytest -q tests/test_trails.py tests/test_wear.py tests/test_forage.py`.
- Commit: "Trail mask follows the surface; range turn-back waits before a new choice".

### 2. The store heap

Files: `modules/antfarm/config.py`, `modules/antfarm/food.py`, `modules/antfarm/sprites.py`, `modules/antfarm/render.py`, `tests/test_food.py`, `tests/test_render.py`.

- Config, under the food group: `STORE_PELLETS = 12`, `STORE_ROWS = (5, 4, 3)`, `STORE_PATTERN = "SHSSHSHSSHSH"` (S seed, H honeydew drop, pellet i takes letter i), `STORE_STEP = 4` (screen pixels between pellets in a row; each row starts `STORE_STEP // 2` further in and 2 pixels higher), `STORE_IN = 2` (screen pixels from the floor's near end to the first pellet).
- `food.store_count(food)` and `food.store_layout(nest, n)` (no pygame), as in "Done when". The near end is the floor cell with the smallest `x * side` (`side` from `B.pile_floor(nest, 0)`); a pellet's left is mirrored for `side < 0` as `_layout_one` does for the brood. A heap wider than the floor is cut to what fits (rows dropped from the top first), so nothing leaves the chamber.
- Sprites: the seed pellet is the existing seed grid (`("seed", 0)`); the drop is a new 3x2 grid `"w H .", "H H d"` in the honeydew colours (option A of the demo). Both per light level like the other food sprites: `bank.store_sprite(kind, light)`.
- Render: in `_build_blits`, before the brood pile, the heap blits from `store_layout(col.nest, store_count(col.food))` when a nest exists, cached on `(count, light)` like `pile_key`. In `draw`, a changed count also marks the sprites changed (`ants_changed`), so the heap updates when food changes with no ant moving.
- Tests: count rule at 0, a tiny amount, half and full; layout inside the chamber for a left and a right `side`; same n gives the same heap; the render pixel test of "Done when".
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_food.py tests/test_render.py tests/test_sprites.py`.
- Commit: "Food store heap in the founding chamber".

### 3. Eating in proportion to size, and store counters

Files: `modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/brood.py`, `modules/antfarm/state.py`, `modules/antfarm/__init__.py`, `tests/test_hunger.py` (or a new `tests/test_store.py`).

- Colony counters (floats, 0.0): `food_in`, `food_used`, `food_over`. Add to `food_in` the load stored at the chamber (`workers.py`, where `FOOD_LOAD` is added; the part that does not fit under `FOOD_MAX` goes to `food_over` instead) and the starved-larva food in `brood._eat_starved` (to `food_in`, it is food coming back). Add to `food_used` every take from `colony.food`: `workers.eat` (open nest), `brood.feed_open` (larvae and queen; the difference between the food before and after).
- `stats()` gains the three, rounded 3; the module's `stats()` passes them (headless keys like the others). Saved and read with `.get` (0.0).
- No change to how much anyone eats: this step measures. If the proportion test fails, write the numbers in decisions and stop for the review (do not retune hunger in this block).
- Tests as in "Done when" (`test_store.py`): the N versus 2N meals test on the opened fixture (nurses off by role, `colony.food` reset to `FOOD_MAX` each step, `EAT_AT` reached by setting hunger); the balance test over a seeded opened run of a few colony days.
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_store.py tests/test_hunger.py tests/test_nursing.py tests/test_state.py tests/test_resume.py tests/test_telemetry.py`.
- Commit: "Store counters: food in, used and over".

### 4. Tap to drop food

Files: `modules/antfarm/config.py`, `modules/antfarm/food.py`, `modules/antfarm/__init__.py`, `modules/antfarm/camera.py` (a `to_frame(sx, sy)` helper if it reads better there), `modules/antfarm/colony.py`, `modules/antfarm/state.py`, `tests/test_food.py`, `tests/test_touch_wiring.py`.

- Config: `FOOD_TAP_WAIT_S = 0.45` (real s; just over the gesture recognizer's `DOUBLE_S` of 0.40, so a double tap never drops food), `FOOD_TAP_BELOW = 2` (cells), `FOOD_DROP_MAX = 4`.
- Mapping: frame pixel = view x + sx / zoom (same for y) from `camera.view()` and `camera.zoom`, cell = frame pixel // `C.SCALE`. Screen size is 800x480, the frame size, so no other scale.
- `AntFarm`: `self.drop_at = None` (`(cx, cy, t)`), a `mono` like the camera's (injectable for tests). `handle_touch` sets it (a new tap replaces an older pending one); `handle_gesture("double_tap", ...)` clears it before the camera handles it. `update` (and nothing else) checks it: when `mono() - t >= FOOD_TAP_WAIT_S`, calls `FD.drop(colony, cx, cy)` and clears it. Keep `last_tap` as it is (tests may read it).
- `food.drop(col, x, y)`: the rules of "Done when"; uses `col.rng` for the kind (taps never happen in seeded runs, so they stay the same); falls the item with `nest.fall` like `spawn`; needs a walkable rest cell, else nothing; sets `dropped: True`; `col.food_dropped += 1`; bumps `col.version` so it is drawn at once. Returns the item or None.
- Dropped items count toward nothing else: spawning keeps its own cap of `FOOD_ITEMS_MAX` on items without `dropped`, so a tap never stops natural food (change the cap check in `food.step` to count only spawned items).
- `food_dropped` saved and read with `.get` (0), in both stats.
- Tests: mapping at zoom 1 and at zoom 3 panned; each rule (end card, no nest, keep, gap, cap, underground tap far below the surface, a tap in the sky lands on the ground); double tap cancels; wait not passed yet drops nothing; a dropped item is taken only by touch (reuse the block 1 touch test shape); natural spawns go on with 4 dropped items on the surface.
- Check: `python3 -m pyflakes modules/antfarm tests main.py`, `python3 -m pytest -q tests/test_food.py tests/test_touch_wiring.py tests/test_gestures.py tests/test_camera.py tests/test_state.py tests/test_modules.py`.
- Commit: "Tap on the surface drops food".

### 5. Director events for a drop and a trail

Files: `modules/antfarm/config.py`, `modules/antfarm/food.py` (emit in `drop`), `modules/antfarm/workers.py` (emit where `trail_follows` is counted), `tests/test_director.py`, `tests/test_event_hooks.py`.

- `CAM_EVENTS["drop"] = (8.0, 60.0, 2)`, `CAM_EVENTS["trail"] = (5.0, 90.0, 2)`; `CAM_PREEMPT = ("end", "arrive", "drop")`.
- Tests as in "Done when"; the existing director tests pass unchanged.
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_director.py tests/test_event_hooks.py tests/test_events.py tests/test_trails.py`.
- Commit: "Director cuts to dropped food and follows trail recruits".

### 6. Phase check, tuning run, screenshot and docs

Files: `docs/decisions.md`, `docs/status.md`, this plan (build notes).

- Run: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks 518400 --speed 1000 --data-dir /tmp/claude-1000/pf5b3-tune` (the block 2 length). From `antfarm/stats.jsonl`: peak, workers, food (min, max, last), records where food rose and where it fell, finds, deaths_hunger, `food_in`, `food_used`, `food_over`, spoiled share, `trail_follows`, `trail_ignores`. One decisions row, compared with block 2's row.
- If peak or `deaths_hunger` fail the bounds: write it down and stop for the review; no retuning in this block.
- Screenshot: read the founding chamber's place from the save (`nest` in `antfarm/save.json` of the run, the floor cells) or from a short script that builds the run's colony; then `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --ticks 200000 --speed 1000 --camera 4,PX,PY --screenshot .screenshots/phase-5-block-3/store.png` with PX, PY the chamber's frame pixels (cell times 2). Look at it: the heap sits on the floor at the near end, the brood at the far end.
- Build notes: the phase "Done when" lines with the test or run that shows each: food found by chance (block 1 touch test), a trail builds up and fades after the food is gone (block 2 fade test and the tuning run's `trail_cells`), some ants ignore the trail (`trail_ignores`), stored food rises and falls without going negative (step 3 tests and this run).
- Commit: "Docs for phase 5 block 3" with decisions, status and the plan's build notes.

## Data model

Additive, save format stays 1.

- colony `food_in`, `food_used`, `food_over`: float, default 0.0. colony `food_dropped`: int, default 0.
- food item: optional `dropped: True` (absent on spawned items; read with `.get`).
- Stats keys: `food_in`, `food_used`, `food_over`, `food_dropped`.
- In memory only: `AntFarm.drop_at`; `World.surface_rev` and the rev `Trails` built from.
- Config: `STORE_*`, `FOOD_TAP_WAIT_S`, `FOOD_TAP_BELOW`, `FOOD_DROP_MAX`, two `CAM_EVENTS` entries.

## Effects on other areas

- Runner: none (taps already reach `handle_touch`; a tap that wakes a dimmed screen is used up in `main.dispatch` and never drops food).
- Other modules: none. Autostart: none.
- Performance: the heap is at most 12 small blits, rebuilt only when its count or the light changes. The trail mask check is one compare per grid step.
- Director: two new event kinds; "drop" cuts in at once.
- Seeded runs: unchanged by the heap, counters and director entries; step 1's mask fix can change trail values after wear on a restored save only; the spawn cap now ignores dropped items (none in seeded runs).
- Lifecycle check on CI: no change to eating or food intake.

## Skills and rules the builder must keep

- No project topic skills exist; keep CLAUDE.md rules: work on `dev`, plain commit messages with no attribution, no em dashes, light checks only (no full suite, no soak).
- `food.py` and `trails.py` import no pygame. Every new saved field read with `.get`.
- Ants sense only what is next to them: a dropped item is found by touch like any other; nothing steers ants to it.
- The look of the heap is option A of `docs/design/phase-5-block-3.html`; colours come from `palette.WORLD` (no new colours).

## Out of scope

- Retuning hunger, meal sizes, food amounts or `FOOD_MAX` (this block measures only).
- A store that grows with the colony (cap per worker), food kinds in the store, repletes. Weather and threats (phases 7, 8).
- Closing phase 5 (push, CI, lifecycle run, merge): the owner's.

## Left out on purpose

- A store cap that scales with colony size: the day 60 colony has 6 workers and food near 0.6; the counters of step 3 show whether a grown colony needs it, for a later block.
- Separate seed and honeydew amounts in the store: `colony.food` is one number; the heap's mix is for looks only.
- A visible marker or sound on tap: the dropped item and the director's cut are the feedback.
- Long-press or drag to place food: a tap is enough and does not clash with pan.

## Decisions

- Store look: option A (mixed heap of seeds and drops, rows 5, 4, 3, at the near end of the founding chamber floor), provisional (overnight), see `docs/owner-review.md`; demo `docs/design/phase-5-block-3.html` (B: a row of drops; C: seeds only).
- Tap rules: one item of a kind drawn by the spawn weights, at most 4 dropped items at once, wait 0.45 s so a double tap never drops food, taps under the ground (more than 2 cells) do nothing, provisional (overnight), see `docs/owner-review.md`.
- Director: "drop" cuts in at once (zoom 2); "trail" follows a recruit (zoom 2), provisional (overnight), part of the tap rules entry.
- The two minor block 2 review findings are fixed here (small, in files this block touches).

## Build notes

- Steps 1 and 2 committed on their own; steps 3, 4 and 5 in one commit (same files).
- Phase "Done when": food found by chance: `tests/test_forage.py::test_foragers_bring_food` and `tests/test_food.py::test_dropped_found_by_touch`; a trail builds up and fades after the food is gone: `tests/test_trails.py::test_trail_fades_when_food_gone`, tuning run max `trail_cells` 78; some ants ignore the trail: `trail_ignores` 24 in the tuning run, `tests/test_trails.py::test_follows_and_ignores`; stored food rises and falls without going negative: `tests/test_store.py::test_balance_and_never_negative`, tuning run food 0.0 to 0.68, 37 rises and 28 falls, `food_in - food_used` = last food.
- Tuning run in `docs/decisions.md` (peak 6, deaths_hunger 0, in bounds; no retuning).
- Screenshot: `.screenshots/phase-5-block-3/store.png`, retaken in the round 1 fix: `--ticks 494400` (sim 49440 s, food about 0.65 in the tuning run) with `--at 2026-06-21T12:00:00` for daylight (the sky follows `--at` or the wall clock, not sim time, so the tuning run was night throughout), `--camera 4,606,174`. The heap of several pellets sits at the near (tunnel) end of the floor, clear of ants; queen and brood at the far end. Matches option A of the demo.

## Next steps

Review round 2: no blocking findings. Phase 5 is fully built and reviewed on `dev`. Closing it is the owner's: push `dev`, check CI, run the lifecycle check, then merge (phases 3 and 4 close the same way).

```
git push origin dev
```
```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```
```
git checkout main && git merge --no-ff dev -m "Merge dev into main" && git push origin main && git checkout dev
```

Then the next phase:

```
/clear
```
```
/model opus
```
```
/plan-next phase 6
```
```
pwsh scripts/run-block.ps1 -Phase "phase 6" -MaxBlocks 1 -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 6" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-6-block-1.log 2>&1 &
```
