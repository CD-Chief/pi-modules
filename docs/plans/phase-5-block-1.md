# Phase 5 block 1: food on the surface, found by touch

Roadmap: `docs/roadmap.md`, "Phase 5: Foraging and pheromones". Phase 5 is split in three blocks; this is the first.

- Block 1 (this plan): real food items on the surface (seeds, dead insects, honeydew spots) on a timer with a cap; foragers find them only by touching them and take one load at a time; the chance stopgap of phase 3 block 2 (`FIND_P`, `FINDS_PER_DAY`, `supply`) goes.
- Block 2: pheromones. A numpy trail grid that fades (one array operation every few ticks); a forager with food lays trail on the way home, weaker with time since it left the food; ants that meet a trail choose to follow it or not (Deneubourg weight, role, hunger, a per-ant liberty), and an unconfirmed trail erodes once its food is gone. Stats: trail strength, followers. A trail overlay for checks only (not drawn by default).
- Block 3: the food store and touch. A visible store pile in the founding chamber that rises and falls with `colony.food`; the colony's eating checked in proportion to its size; a tap on the surface (screen awake, camera on auto or manual) drops a food item there; director events for a new trail and a food drop; the phase "Done when" check.

## Goal

Food is a thing in the world, not a dice roll. Seeds, dead insects and honeydew spots appear on the surface within reach of the nest, on a random timer and with a cap, and lie there (drawn) until foragers take them or they spoil. A forager searching the surface finds food only when it walks into it: it takes one load (a seed whole, a piece of an insect, a crop of honeydew), goes home with it as today, and the item shrinks and is gone when its last load is taken. The colony's food intake over a lifetime stays close to today's, so the grown colony and the lifecycle check still hold.

## Done when

- `modules/antfarm/food.py` in tests: items appear only on open cells resting on the ground (`fall` from row 0), within `FOOD_RANGE` of the entrance and outside `nest.keep`, at least `FOOD_GAP` cells from another item; the number of items never passes `FOOD_ITEMS_MAX`; an item older than `FOOD_LIFE_D` colony days is removed and counted in `food_expired`; spawning runs on the sim clock (same seed, same items), also before the nest opens.
- Foragers (tests on the opened colony fixture): every new food carry starts with the ant within `FOOD_TOUCH` cells (both axes) of an item that lost one load in the same update; an item with `left` 0 is removed; a forager never carries food while no item is on the surface (all items cleared and spawning stopped: no finds over 10 colony days); the carried kind follows the item kind (`seed` from a seed, `prey` from an insect, `crop` from honeydew); `prey` events are emitted on an insect find; food stays within `[0, FOOD_MAX]`.
- A forager at the far end of `FORAGE_RANGE` still has a path home (`chamber_field` distance >= 0 at the surface cells `entrance +- FORAGE_RANGE`, on the opened fixture of seeds 1 and 2).
- Drawing: items drawn with option B sprites (demo `docs/design/phase-5-block-1.html`), insect and honeydew in three sizes by `left / loads`, dimmed with the light; a carried seed drawn as a seed pellet. A spawn, a take and an expiry bump `colony.version`. Render tests pass, plus one new: an item's sprite appears at its place and is gone after it is taken.
- Saves: `foods`, `food_next`, `food_spawned`, `food_expired` saved and restored; a save without them (today's) loads with no items and spawning restarts; `supply` no longer written and ignored when read.
- Stats carry `food_items`, `food_loads`, `food_spawned`, `food_expired`, also in headless `--ticks` runs.
- Tuning run (step 6): with seed 42 at the real pace to colony day 60, peak workers within 25 percent of the same run before this block (both numbers in decisions), `deaths_hunger` no more than 2 above it.
- Screenshots: `.screenshots/phase-5-block-1/1x.png` (whole farm with items on the surface) and `4x.png` (`--camera 4,X,Y` on an item).
- Light checks pass: `python3 -m pyflakes modules/antfarm tests` and `python3 -m pytest -q` on the changed and new test files.

## Steps

### 1. Baseline numbers

Files: `docs/decisions.md` (one row).

- Before any code change, run the tuning run of step 6 on the current code and write peak workers, `workers`, `food`, `finds`, `deaths_hunger` at colony day 60 into a decisions row ("Baseline for phase 5 block 1"). The run: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks T --speed 1000 --data-dir /tmp/claude-1000/pf5b1-before` with `T` the ticks for 60 colony days (60 * 864 sim s; read the tick length from `main.py`), then read the last line of `antfarm/stats.jsonl`. About 2 to 3 minutes. Use a scratch dir, never the live data dir.
- Commit: "Baseline numbers before surface food".

### 2. Food items: kinds, spawning, expiry, saves

Files: `modules/antfarm/food.py` (new, no pygame), `modules/antfarm/config.py`, `modules/antfarm/colony.py`, `modules/antfarm/state.py`, `tests/test_food.py` (new), `tests/test_state.py`.

- Config (replacing `FIND_P`, `FINDS_PER_DAY`; `FOOD_LOAD` stays the food per load):
  - `FOOD_KINDS = {"seed": (1, 0.40, "seed"), "insect": (6, 0.25, "prey"), "honeydew": (8, 0.35, "crop")}`: loads, spawn weight, what a forager carries. Mean 4.7 loads an item.
  - `FOOD_EVERY_S = 200.0`: mean sim s between spawns (exponential), about 4.3 items and 20 loads per colony day at the base day, as today's `FINDS_PER_DAY`. Divide by nothing: the brood speed does not change it (like hunger).
  - `FOOD_ITEMS_MAX = 8`, `FOOD_RANGE = 80` (cells from the entrance), `FOOD_GAP = 4` (cells between items), `FOOD_TOUCH = 1` (cells, both axes, between an ant and an item's cell), `FOOD_LIFE_D = 3.0` (base colony days before an untouched item spoils), `FOOD_TRIES = 12`.
  - `FORAGE_RANGE` 40 to 90; `SEARCH_S` (60, 180) to (120, 300); `NAV_MAX_DIST` 160 to 240 (the far surface must stay reachable; step 3 tests it).
- `food.py`:
  - `step(col, dt)`: before the nest exists, the entrance is the queen's landing x (or skip spawning until a nest exists; builder picks the simpler, writes it in Decisions); counts down `col.food_next`; at 0 spawns one item if under the cap and draws the next wait from `rng.expovariate(1 / FOOD_EVERY_S)`; ages items (`t` += dt) and removes those past `FOOD_LIFE_D * LIFE_DAY_BASE` (`food_expired` += 1). Returns True when items changed.
  - `spawn(col)`: kind by weight; x uniform in `entrance +- FOOD_RANGE` clamped to the grid edge margin 3, not inside `nest.keep`, not within `FOOD_GAP` of another item; y from `nest.fall(world, x, 0)`, and the cell must be walkable (else try again, up to `FOOD_TRIES`; then skip this spawn). Item: `{"kind", "x", "y", "left", "t"}`.
  - `touching(col, x, y)`: the first item within `FOOD_TOUCH` on both axes, or None.
  - `take(col, item)`: `left` -= 1, removed at 0, returns the carried kind.
  - `lift(col)`: items whose cell turned solid move up like `Colony.lift` does for `items`; a dug cell below makes them `fall`. Call it where `lift` is called.
- Colony: `self.foods = []`, `self.food_next = FOOD_EVERY_S`, `self.food_spawned = 0`, `self.food_expired = 0`; `update` calls `food.step` in place of the `supply` line (any change sets `changed`); `supply` goes.
- State: save the four new keys; read with `.get` (empty list, `FOOD_EVERY_S`, 0, 0); stop writing `supply`, ignore it on read.
- Tests (`tests/test_food.py`): spawn place rules (range, keep, gap, resting on ground, walkable) over 200 spawns on seeds 1 to 3; cap; expiry; same seed same items; a save without the four keys but with `supply` (today's shape) loads with no items, `food_next` at its default, and does not fail on `supply`. `tests/test_state.py`: the food round trip asserts `foods` etc. in place of `supply`.
- Check: `python3 -m pyflakes modules/antfarm tests/test_food.py tests/test_state.py`, `python3 -m pytest -q tests/test_food.py tests/test_state.py`.
- Commit: "Food items on the surface: kinds, spawning, spoiling, saved".

### 3. Foragers find food by touch

Files: `modules/antfarm/workers.py`, `tests/test_forage.py`, `tests/test_hunger.py`, `tests/test_midden.py` (only if the wider range breaks an assertion).

- `_run_forage`, task `search`: after the walk step, when above ground, `food.touching(col, a.x, a.y)`; on an item: `a.carrying = food.take(col, item)`; emit `prey` for an insect (as today); `go_home`. The `FIND_P` roll and `supply` go. Everything after (delivery, husk for prey, `finds`, eating) stays. A seed delivered adds `FOOD_LOAD` like the others and leaves no husk.
- The turn-back rule at `FORAGE_RANGE` stays (now 90).
- Tests (`tests/test_forage.py`, reworked from today's): the touch rule of "Done when" (record items before each update and check each new carry against an item within `FOOD_TOUCH` whose `left` dropped); no items and spawning off (`FOOD_EVERY_S` huge, `foods` cleared): no finds; carried kind follows the item kind; prey events; `test_supply_caps_finds` becomes a cap test on items; `test_prey_share` becomes: over 200 finds, every carry is in `{"seed", "prey", "crop"}` and each kind appears; the range test uses the new `FORAGE_RANGE`. Path home test of "Done when". `tests/test_hunger.py`: the starve test stops food by clearing `foods` and setting `FOOD_EVERY_S` huge (monkeypatch) in place of `FINDS_PER_DAY = 0`; `test_supply_keeps_workers_fed` keeps its intent with spawning on (rename to `test_food_keeps_workers_fed`); if it now fails, stop and tune in step 6, not by weakening the test.
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_forage.py tests/test_hunger.py tests/test_midden.py tests/test_food.py tests/test_event_hooks.py`.
- Commit: "Foragers find food only by touching it".

### 4. Draw the food

Files: `modules/antfarm/palette.py`, `modules/antfarm/sprites.py`, `modules/antfarm/render.py`, `tests/test_render.py` (or `tests/test_sprites.py`, whichever holds the item sprite tests).

- Palette `WORLD`, option B of the demo: `seed #c9a66b`, `seed_shade #8f6d3e`, `seed_hi #ecd6a2`, `grub #e6d7a8`, `grub_shade #bfae80`, `grub_dark #7a6a4a`, `honeydew #e8c45a`, `honeydew_shade #b98f2a`, `honeydew_hi #fff3c0`. The unused `food #5ecb4a` goes if nothing reads it (grep first).
- Sprites: the option B grids of the demo as `*_FINE_TEXT` (seed 4x2; insect 8x4, 6x4, 4x3; honeydew 4x4, 3x3, 2x2), facing E only, built per light level like the refuse. `food_sprite(item, light)`: size step for insect and honeydew from `left / loads` (above 2/3: full, above 1/3: middle, else small). A carried `seed` is a 3x2 pellet in `seed` (`carried()` gains it).
- Render `_build_blits`: food items after `col.items`, placed with `place_fine(w, h, x, y, (0, -1))` so they rest on the ground like dropped refuse.
- Tests: an item's sprite at its place (a pixel of its colour at the expected spot) and gone after its last load is taken; the three sizes differ in width; a carried seed draws a pellet.
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_render.py tests/test_food.py`.
- Commit: "Draw seeds, insects and honeydew on the surface".

### 5. Stats

Files: `modules/antfarm/colony.py`, `modules/antfarm/__init__.py` (if it lists stats keys), `tests/test_food.py` or the stats test that checks keys.

- `stats()` gains `food_items` (len), `food_loads` (sum of `left`), `food_spawned`, `food_expired`. They reach `stats.jsonl` in headless runs (check one short run: `SDL_VIDEODRIVER=dummy python3 main.py --seed 1 --new-world --ticks 20000 --speed 1000 --data-dir /tmp/claude-1000/pf5b1-stats`, then the last line has the keys).
- Commit: "Food stats: items, loads, spawned, spoiled".

### 6. Tuning run and screenshots

Files: `modules/antfarm/config.py` (only if tuned), `docs/decisions.md`.

- The run of step 1 on the new code (fresh scratch dir). Compare with the baseline: peak workers within 25 percent, `deaths_hunger` at most 2 above. If short of food, raise `FOOD_EVERY_S` rate first (lower the number), then `FOOD_ITEMS_MAX`, then `SEARCH_S`; at most three tries; write each try's numbers in one decisions row. If it still fails, keep the best try and say so in decisions and the review notes (the review decides).
- Also note from the stats: share of spawned items that spoil (`food_expired / food_spawned`); above 0.5 means foragers rarely reach the food: write it in decisions for block 2 (trails fix most of it).
- Screenshots: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --ticks T --speed 1000 --screenshot .screenshots/phase-5-block-1/1x.png` with `T` past opening (items visible), and the same with `--camera 4,X,Y` on an item (read its place from a debug print or the save) into `4x.png`. Look at both.
- Commit: "Tune surface food" (only if values changed), then "Docs for phase 5 block 1" with decisions and status.

## Data model

Additive, save format stays 1.

- colony `foods`: list of `{"kind": "seed" | "insect" | "honeydew", "x": int, "y": int, "left": int, "t": float}` (`t`: sim s since it appeared). Default `[]`.
- colony `food_next`: float, sim s to the next spawn. Default `FOOD_EVERY_S`.
- colony `food_spawned`, `food_expired`: int. Default 0.
- ant `carrying` gains the value `"seed"`.
- colony `supply`: no longer written; ignored on read (old saves load).
- Stats keys: `food_items`, `food_loads`, `food_spawned`, `food_expired`.

## Effects on other areas

- Runner: none. Other modules: none. Autostart: none.
- Director: `prey` events now come from insect finds only (about 25 percent of items, as before by count of loads roughly); no new kinds in this block.
- Performance: spawn and expiry once per item; the touch check is up to 8 items per searching forager per update (cheap). `NAV_MAX_DIST` 240 makes BFS fields reach further; `nav_ms` in the tuning run is written in decisions next to the baseline.
- Lifecycle check on CI: depends on food intake; step 6 guards it.

## Skills and rules the builder must keep

- No project topic skills exist; keep CLAUDE.md rules: work on `dev`, plain commit messages with no attribution, no em dashes, light checks only (no full suite, no soak).
- `modules/antfarm/food.py` imports no pygame. Every new saved field is read with `.get` and a default.
- Ants sense only what is next to them: no forager is steered toward an item it has not touched.

## Out of scope

- Pheromones, trail laying and following, trail erosion (block 2).
- A drawn food store, eating in proportion to size checks, a tap to drop food, new director events (block 3).
- Aphids, plants, creatures that walk (parked on the roadmap).

## Left out on purpose

- Site memory (a forager walking back to food it found): the roadmap says foragers do not know where food is; trails in block 2 bring recruitment.
- Items carried whole by several ants: one load per trip keeps one code path.
- Food that rolls or falls when the mound grows: `lift` keeps items on top of the ground, nothing more.

## Decisions

- Food look: option B of `docs/design/phase-5-block-1.html` (shaded seed, pale grub, amber drop with highlight). Provisional (overnight); options A and C are in the same demo.
- Food kinds and amounts: seed 1 load, insect 6, honeydew 8; weights 0.40, 0.25, 0.35; one spawn per 200 sim s on average, at most 8 items, within 80 cells of the entrance, spoiled after 3 colony days. Provisional (overnight), set to match today's 20 loads a colony day; step 6 may tune them.
- Food spawns on the sim clock, not scaled by `--brood-speed` (like hunger).

## Next steps

Review round 1: no blocking findings. Next: plan phase 5 block 2 (pheromones).

```
/clear
```
```
/model opus
```
```
/plan-next phase 5
```
```
pwsh scripts/run-block.ps1 -Phase "phase 5" -MaxBlocks 1 -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 5" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-5-block-2.log 2>&1 &
```
