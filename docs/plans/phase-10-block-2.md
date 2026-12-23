# Phase 10 block 2: the queen moves deeper, brood moved with temperature

## Why

- Goal: two owner rules of phase 10 (`docs/roadmap.md`): the queen and her egg and larva pile move deeper as the nest grows (owner 2026-12-09), and workers carry brood up to a warm gallery near the surface on warm sunny days and back down at night or in the cold, by the live Open-Meteo temperature and the sun, simulated offline (owner 2026-12-11 and 22).
- Evidence in the code: the queen's pile is pile 0, the founding chamber, hard-wired: `col.pile_field(0)`, `col.pile_anchor()` and `col.pile_stand()` with the default 0 in the queen's visits (`colony.py` about 296), the nurse `pile` task, `_hold_feed`, `_run_prey` and `corner_field` (`workers.py`), `new_egg` (`"pile": 0`), `_take_pupa` (moves only pile 0 pupae), `add_husk`, and the queen's walk over `nest.floor`. Pupae are the only brood that ever moves (`pupa_target`). Nothing in the code knows a temperature: `runner/openmeteo.py` asks only for code, cloud, rain and wind.
- Block 1 gives the chambers this needs: finished grown rooms carry `shape` ("gallery" near the top, "hall" deeper), `near_y`/`far_y` and a floor.
- Source check (2026-12-23): daily brood moves by temperature are documented in Camponotus mus (nurses carry pupae to the warmer spot around 14:00 and back about 8 h later; Roces and Nunez, see https://www.frontiersin.org/articles/10.3389/fnbeh.2016.00073/full); a review lists Lasius among underground nesters that regulate by brood translocation (https://pmc.ncbi.nlm.nih.gov/articles/PMC3962001/). For Lasius niger a daily up-and-down cycle is not shown at a source: the owner chose it knowing this is a liberty (recorded in decisions).
- Alternative: a single "home" switch with the brood teleported to the new pile. Rejected: the owner asked to see brood carried; carrying reuses the pupa move (`held`, task `move`).
- Risk: nurses busy carrying while larvae go hungry; brood stranded in a room that is later not finished or out of reach; a move that never ends (the queen cannot reach the hall); the founding chamber store now a walk away from the larvae. Guarded by a carry only from `tend` (after feeding), a cap on items in flight, a time-out on the queen's move, and the live-save check.
- How we will know: unit tests per step; the live-save check (hunger, larval deaths, moves); perf flat.

## Goal

The queen's pile becomes a nest field `home` (0 the founding chamber, i a room). Once the colony has `HOME_MOVE_N` workers and a finished hall lies `HOME_DEEPER` rows deeper than home, the queen walks to it and nurses carry her eggs and larvae after her, one at a time. A warmth signal (live temperature and sun, or a simulated temperature offline) sends pupae and larvae up to the shallowest finished gallery on warm sunny days and back down at night or in the cold. Nurses feed a larva at the pile where it lies.

## Done when

- Every use of pile 0 as "the queen's pile" goes through `col.home()`; with `home` 0 the old tests pass unchanged (behaviour identical).
- A colony with `HOME_MOVE_N` workers and a finished deeper hall sets `home_to`; the queen walks to its pile and `home` becomes that room; nurses carry every egg and larva of the old home pile to the new one; new eggs are laid on the new pile; the store stays in the founding chamber. A queen who cannot reach the hall within `HOME_MOVE_MAX_S` gives up (`home_to` cleared, tried again after `HOME_RETRY_S`).
- `weather.sim_temp(seed, when, lat)` gives a deterministic temperature with a day curve (low near 05:00, high near 15:00) and a season by latitude; the live sample's `temperature_2m` wins when fresh. `warm` turns on at `temp >= WARM_C` with sun `>= WARM_SUN` and off at `temp < COOL_C` or sun `< NIGHT_SUN`, with no flapping in between.
- When `warm` is on and a finished gallery exists (not home), nurses carry pupae and larvae up to it, at most `WARM_CAP` items there; when `warm` goes off, they carry them back (larvae to home, pupae to `pupa_target()` other than the warm room, else home). Eggs stay with the queen.
- A nurse about to feed walks to the pile of the larva first in `feed_order`.
- Saves load: an old save gets `home` 0 and no `home_to`; a save in mid-move round-trips.
- pyflakes clean; step test files pass; CI green after the push; tick ms within 10 percent on `tools/perf.py`; live-save check passes (below).

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm runner tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. A new stat key may break the key-set tests in `tests/test_colony.py` and `tests/test_modules.py`; update those sets in the same step and run those two files.

1. **Home pile (refactor, no behaviour change).** Files: `modules/antfarm/nest.py` (`Nest.home = 0`, `Nest.home_to = None`), `modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/brood.py`, tests in `tests/test_brood_rooms.py` (or a new `tests/test_home.py`).
   - `col.home()` returns `nest.home` when it names a finished room (`B.pile_of`-style check), else 0. `pile_field`, `pile_anchor`, `pile_stand` take `i=None` meaning `col.home()`. Replace the hard 0 or default in: the queen's visit (`pile_field(0)`, `pile_anchor()`), `_start_walk` (walk over the home pile's floor, `B.pile_floor(nest, home)[0]`, not `nest.floor`), the nurse `pile` task, `_hold_feed`, `_run_prey`, `corner_field`, `add_husk`, `hatch` fallback, `_bury`. `B.new_egg` gets a `pile` argument (the colony passes `home()`). `_take_pupa` moves pupae of the home pile (not pile 0) and `pupa_target` leaves out the home room.
   - Keep 0 where it means the founding chamber as a place: the store (`chamber_field`, `_fill`), the store heap in `food.py` (`chamber_top(nest, 0)`), `room_floor(col, 0)` rest spots.
   - Tests: with `home` set to a finished room in a fixture, the queen's lay visit ends on that room's floor, a new egg has that pile, `_take_pupa` takes from it, `pupa_target` skips it; with `home` 0 nothing changes (existing tests).

2. **Warmth signal.** Files: `runner/openmeteo.py`, `modules/antfarm/weather.py`, `modules/antfarm/config.py`, `modules/antfarm/__init__.py` (`_feed_weather`), `modules/antfarm/colony.py` (`set_weather`, `weather_init`), tests in `tests/test_openmeteo.py`, `tests/test_weather.py`.
   - `url` adds `temperature_2m` to `current`. `Sample` gains a last field `temp` with default None (`namedtuple(..., defaults=(None,))`, so 7-argument test samples still build). `parse` reads it optionally: missing or wrong-typed gives None, never a ValueError (old replies stay good).
   - `sim_temp(seed, when, lat)`: a monthly mean from `TEMP_MONTH_C` (12 values for a mid-latitude north, Jan 2 to Jul 19; shifted 6 months when `lat < 0`), plus `TEMP_DAY_AMP` (5.0) times a cosine with its low at 05:00 and high at 15:00, plus a daily offset drawn from `random.Random(f"{seed}:t:{date}")` in `TEMP_DAY_JITTER` (-3, 3), minus `TEMP_RAIN_DROP` (3.0) times the rain. No location: `lat` 50.
   - `Weather` keeps `temp` (live sample's `temp` when the sample is fresh and has one, else `sim_temp`) and `temp_src` ("live" or "sim"); `Weather.__init__` takes `lat=None`. Stats `temp_c` (1 decimal).
   - `Colony.set_weather(..., temp=None, sun=None)`; `sun` is `sky.daylight(elev) * (1 - cover)` computed in `_feed_weather` from `self.sky.elev` (None when no sky yet). `colony.warm` (in memory, also saved in step 5): on at `temp >= WARM_C` (20) and `sun >= WARM_SUN` (0.5); off at `temp < COOL_C` (15) or `sun < NIGHT_SUN` (0.15); otherwise unchanged; None inputs leave it off. Stat `warm` (0 or 1).
   - Tests: parse with and without `temperature_2m`; `sim_temp` same for same seed and time, low at 05:00 below high at 15:00, July above January in the north and the other way in the south; `warm` hysteresis (on, stays on at 17 degrees, off at 14, off at night).

3. **The queen moves deeper.** Files: `modules/antfarm/colony.py` (queen tasks, a `home_check` called beside `room_check`), `modules/antfarm/workers.py` (carry from `tend`), `modules/antfarm/config.py`, new `tests/test_home.py`.
   - `home_check`: when `home_to` is None, workers (born, not test) `>= HOME_MOVE_N` (20), and a finished room with `shape == "hall"` has its `far_y` at least `HOME_DEEPER` (15) rows below the home pile's floor row, set `home_to` to the deepest such room (ties by path). At most one move at a time; `HOME_RETRY_S` (1 sim day, `LIFE_DAY_S`) after a give-up.
   - Queen: with `home_to` set and her task `rest`, she starts task `home` (walk to `pile_field(home_to)` at `QUEEN_WALK_SPEED`, timer `HOME_MOVE_MAX_S` 600). On arrival `nest.home = home_to`, `home_to` None, `col.home_moves += 1`, event `"home"` (director: add `CAM_EVENTS["home"]` at the weight of `feed`). On time-out: give up as in Done when.
   - Carry: in the nurse `tend` branch, before `_take_pupa`, `_take_brood(a, col)`: if any egg or larva lies on a pile that is not `home()` and is not the warm room while `warm` is on (step 4), take the oldest one (`held`, carrying `"brood"`, `target = (home(), -1)`, task `move`). The `move` branch already drops `held` on its target pile; count `col.brood_carried += 1` there (pupae keep `pupae_moved`). At most `CARRY_MAX` (3) items in flight at once.
   - `kill`: a held egg or larva goes back to the brood as a held pupa does (already generic: check). The sprite for a worker carrying an egg or larva: reuse the pupa carry sprite path with the item's own brood sprite if `render.py` draws `held` by stage; else the pupa sprite (note it in decisions).
   - Tests: a fixture nest with a finished deeper hall and 20 workers sets `home_to`; the queen reaches it and `home` changes; eggs and larvae end on the new pile after an update loop; new eggs go there; a hall not deeper by `HOME_DEEPER` gives no move; an unreachable hall times out and clears `home_to`; under 20 workers no move.

4. **Brood up and down with warmth; feed at the larva's pile.** Files: `modules/antfarm/colony.py` (`warm_room`), `modules/antfarm/workers.py` (`_take_brood`, the `pile`/`feed` tasks), `modules/antfarm/config.py`, tests in `tests/test_home.py` and `tests/test_nursing.py`.
   - `warm_room()`: the finished room with `shape == "gallery"`, not home, whose chamber top is within `WARM_ROWS` (45) rows of `world.surface` at its seed x, the shallowest first; None if none. Old stamped rooms (no `shape`) never count.
   - `_take_brood` priority: (a) home move items (step 3); (b) `warm` on and a warm room with fewer than `WARM_CAP` (12) items counting those in flight: the oldest pupa, else the oldest larva, from home or a pupa room, to the warm room; (c) `warm` off: items on the warm room go back (larvae to home, pupae to `pupa_target()` other than the warm room, else home). Stats `brood_up` (items on the warm room now), `brood_carried`.
   - Feeding: when a nurse with a crop reaches the `pile` task, its target pile is `B.pile_of(feed_order(hungry larvae)[0])`; the `pile` branch walks to `pile_field(i)` and faces `pile_anchor(i)`; `_hold_feed` faces the same pile (store `i` in `a.target`). `feed_open` stays colony-wide (food books unchanged). Prey carriers stay at the home pile (left out below).
   - Tests: `warm` on with a gallery room gives pupae and larvae on its pile after an update loop, never more than `WARM_CAP`; `warm` off brings them back; no warm room: nothing moves; eggs never move to the warm room; a nurse feeding a larva on the warm room's pile stands at that pile.

5. **Save keys and stats.** Files: `modules/antfarm/state.py`, `modules/antfarm/colony.py` (`room_stats` or stats), tests in `tests/test_state.py`, `tests/test_migrate.py`, `tests/test_colony.py`, `tests/test_modules.py`.
   - Nest `home` (int, default 0) and `home_to` (int or None, default None) in `NOT_COORD["nest"]`; colony `warm` (bool, default False), `home_moves`, `brood_carried` (int, default 0). Held items keep their `pile` and `stage` (check `held` round-trips for eggs and larvae, not only pupae).
   - Stats: `home`, `home_moves`, `brood_carried`, `brood_up`, `warm`, `temp_c`; key sets updated.
   - Tests: a nest mid-move (`home_to` set, a worker holding a larva) round-trips and finishes the move; an old save without the keys loads with `home` 0; migration classifies every new key.

6. **Checks, docs.** No new code unless a check fails.
   - Live-save check (balance: larvae fed away from the store, nurses carrying): copy `/home/pi/farm-data/antfarm/save.json` into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 2592 sim s at dt 0.1 headless on d8b1a24 and on the new code (same seed), once with the weather fixed warm (a test hook: `colony.warm` forced on, or temp 25 and sun 1.0 fed each update) and once as is. Record in one decisions row: `home`, `home_moves`, `brood_carried`, `brood_up`, nurses mean, mean hunger, larval deaths (`dead_larvae`), hunger deaths, store, `food_in_d`. Pass: no hunger deaths added, `dead_larvae` no worse than d8b1a24 within noise, mean hunger no worse within noise. If the live nest has no finished hall deeper by `HOME_DEEPER` or no finished gallery, say so and add a fixture run (a test colony with both) instead.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` before and after; record tick ms.
   - Screenshot of the live-save copy at zoom 2 after the warm run into `.screenshots/phase-10-block-2/` (brood on the gallery floor), if the run had a warm room.
   - Decisions rows (the provisional values, the check numbers, the source check), status, Next steps; push `dev`; note the CI push run id in status.

## Live-save check

Yes (step 6): where larvae lie and who carries brood changes nurse time and feeding.

## Data model

All additive, read by absence or `.get`; save format stays 1.
- Nest: `home` int (0 the founding chamber, i the room `rooms[i - 1]`), `home_to` int or None.
- Colony: `warm` bool, `home_moves` int, `brood_carried` int.
- Brood items: unchanged (`pile` now any pile for eggs and larvae too).
- Ant: carrying `"brood"` for a held egg or larva (pupae keep `"pupa"`); `held` as today.
- `runner.openmeteo.Sample`: new last field `temp` (float or None, default None).
- Weather (not saved): `temp`, `temp_src`.
- Stats (not saved): `home`, `home_moves`, `brood_carried`, `brood_up`, `warm`, `temp_c`.
- Config: `HOME_MOVE_N` 20, `HOME_DEEPER` 15, `HOME_MOVE_MAX_S` 600, `HOME_RETRY_S` (`LIFE_DAY_S`), `CARRY_MAX` 3, `WARM_C` 20, `COOL_C` 15, `WARM_SUN` 0.5, `NIGHT_SUN` 0.15, `WARM_ROWS` 45, `WARM_CAP` 12, `TEMP_MONTH_C`, `TEMP_DAY_AMP` 5.0, `TEMP_DAY_JITTER` (-3, 3), `TEMP_RAIN_DROP` 3.0.

## Effects on other areas

- Runner: `runner/openmeteo.py` asks for one more field; no other module uses it (the weather module of the runner, if any, gets `temp` for free, default None).
- Navigation: two more pile fields in use (home and warm room); fields are cached by key as today.
- Director: one new event `home`; carries use the existing dig/feed shots.
- Render: held eggs and larvae drawn in the jaws (step 3); piles drawn where they lie (no change to `pile_layout`).
- Performance: `_take_brood` scans the brood only from `tend` (a few times a minute per nurse); `home_check` beside `room_check`.
- Autostart, other modules: none.

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the food, nurse and lifecycle rules of phase 9 and block 1's growth rules as they are; keep block 3's pupa room rule.
- Coordinates stay rounded and never logged (`runner/openmeteo.py`).
- New save fields read by absence or `.get` and listed in the `state.py` coord tables.
- Deterministic by seed: every random draw goes through the colony rng (the simulated temperature through its own seeded `random.Random`, like `day_plan`).

## Out of scope

- Pantry chamber and its heap, more entrances with spoil cones (block 3).
- Side galleries, dead ends, quiet passages, backfill, soil bands and stones bending tunnels, keen diggers, the three-worlds-to-60-workers check (block 4).
- Moving the store out of the founding chamber (block 3's pantry does that).
- Deploying to the live farm (after the review).

## Left out on purpose

- A soil temperature model by depth: one warm/cold switch from the air and the sun gives the up-by-day, down-by-night picture the owner asked for, at no CPU cost.
- Prey carriers walking to the larva's pile: prey is a small share of larval food (20 bits over the last check) and `feed_open` is colony-wide, so the books do not change.
- Moving eggs up with warmth: eggs stay with the queen, as in the owner's rule (pupae and larvae).
- A new HTML demo: no new look; piles, the queen and carried brood use the approved sprites (`docs/design/phase-10.png`, `docs/design/phase-9-block-3.png`).
- A second queen move per colony life is allowed but not planned for: `home_check` simply picks the deepest hall each time one qualifies.

## Decisions

- Owner, 2026-12-09: the queen and her egg and larva pile move deeper as the nest grows.
- Owner, 2026-12-11 and 2026-12-22: brood moved by the live outdoor temperature (Open-Meteo) and the sun, simulated when offline: warm sunny days bring pupae and larvae up, nights and cold days down.
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): the move at 20 workers to a finished hall 15 rows deeper than home; warm at 20 degrees with sun 0.5, cool under 15 degrees or sun under 0.15; warm room the shallowest finished gallery within 45 rows of the surface, 12 items at most; 3 items carried at a time; offline temperature from a monthly table, a 5 degree day swing and a seeded daily offset; source check: daily moves shown for Camponotus mus, not for Lasius niger.

## Next blocks

- Block 3: pantry chamber with its heap (look P1) that follows the store; up to 3 entrances where a gallery nears the surface from about 40 workers, each with a small spoil cone (look E1).
- Block 4: side galleries and dead ends, quiet passages, old tunnels slowly backfilled (look F1), soil bands and stones bending tunnels, keen diggers; the phase check: three seeded worlds grown to 60 workers.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-10-block-2.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-10-block-2.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-10-block-2.md -OpusEffort medium -NoQuestions > .run-block/phase-10-block-2.log 2>&1 &
```
