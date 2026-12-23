# Phase 11 block 6: world personality, nest and surface traits

## Why

- Goal: every world differs (owner, 2026-12-23, roadmap phase 11 "World personality"). Each world rolls its own traits once from its seed and saves them (`traits`); a save without traits (the live farm) rolls them once on load and keeps them. Block 6 covers the nest and surface traits: extra entrances, climbing, pantry heap size, chamber shape. Block 7 adds the colony traits (growth pace, forage boldness, dig eagerness) and the lifecycle rule change.
- Evidence: today every world gets exactly 2 exits at 40 and 55 born workers from the shallowest room tops; the live nest got none with `EXIT_DEPTH` 30 / `EXIT_GAP` 30 and got one with 46 / 22 (decisions, phase 10 block 4). Climbing is one `CLIMB_P` for all worlds and trail followers always climb (block 2). The pantry heap is the same 7-wide pyramid cap everywhere. Chambers use one `GROW_EXP` and one `GALLERY_DEPTH`. The nests judge needed `JACCARD_MAX` 0.6 because worlds overlap 0.55 by rule (phase 10 block 7 fix 1).
- How: a small `traits.py` rolls a dict from its own stream (`random.Random(seed ^ 0x7A175)`, never the colony rng); the colony keeps it on `col.traits`; the code that read the constants reads the trait. Existing rooms, tunnels and ants stay; traits only steer what is planned next (a room keeps the `exp` it was planned with).
- Alternative: scaling config constants per world at import time. Rejected: config is global, two worlds in one process (tests, colony end and new world) would leak.
- Risk: rolled traits move every pinned test that builds a world through the module. So the roll is behind `C.TRAITS_ON`; `tests/conftest.py` turns it off for all tests by default (an autouse fixture), the trait tests turn it on. CI's nests, lifecycle and soak runs go through `main.py` and use rolled traits. Climbing changes food intake a little (block 2: `CLIMB_P` 0.1 and 0.04 both within 10 percent); the ranges stay inside what block 2 measured, and block 7's lifecycle run judges the traits together.
- How we will know: `tests/test_traits.py` and the step test files pass; a headless run on a copy of the live save rolls traits once, logs them, keeps them on save, and plans an exit when the rolled traits ask for one; the CI nests job (dispatched by the build, judged by the review) passes with `JACCARD_MAX` 0.5.

Not a light plan: 5 steps, schema change (additive key).

## Goal

New worlds and old saves carry a saved `traits` dict that sets, per world: how many extra entrances (0 to 3) and at what colony size each opens, which room each starts from (a random suitable room), the climb chance and the trail followers' climb chance, the pantry room width and heap size, and the chamber shape (gallery depth, `GROW_EXP`). Traits are printed in `farm.log` at start and by `tools/traits.py <save>`; nothing on screen.

## Done when

- `traits.roll(seed)` is deterministic, uses its own stream, and every value lies in the ranges below; 50 seeds give every exit count 0 to 3 at least once and at least 10 distinct `climb_p` values. `traits.base()` returns today's constants (`exit_at` `[40, 55]`, `climb_p` 0.04, `follow_climb` 1.0, `pantry_base` 7, `pantry_hw` 12, `gallery_depth` 45, `grow_exp` 4.0).
- A new world (`FarmModule.new_world`) with `C.TRAITS_ON` gets `roll(seed)`; a bare `Colony(...)` gets `base()`. Saves keep `traits`; a save without it rolls from the world seed once, and saving and loading again gives the same dict. A saved dict missing a key (block 7 adds keys) gets that key from `roll(seed)`, saved values win.
- `exit_due` uses `traits["exit_at"]` (none planned when the list is empty, the k-th when born workers reach `exit_at[k]`); `plan_exit` tries rooms in a shuffled order (colony rng) instead of shallowest first, still at most `EXIT_TRIES` tops. Config: `EXIT_DEPTH` 46, `EXIT_GAP` 22, `EXIT_MAX` 3, `EXIT_TRIES` 40.
- A searcher climbs with `traits["climb_p"]`; a trail follower at a stem with honeydew climbs with `traits["follow_climb"]`, rolled once per visit (the `perch` rule).
- A pantry is planned with half width `traits["pantry_hw"]`; its heap base is at most `traits["pantry_base"]` and its pellet cap is `base * (base + 1) // 2`.
- A grown room's site carries `exp` (its `GROW_EXP`, default `C.GROW_EXP` when missing) and gallery or hall is decided by `traits["gallery_depth"]`.
- `tools/nests.py` `JACCARD_MAX` 0.5; `farm.log` has one `traits ...` line at every start; `python3 tools/traits.py <save>` prints the traits (or "none saved, rolls:" and the roll).
- pyflakes clean; step test files pass; CI push run green; nests job dispatched, its run id in `docs/status.md`.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tools tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. A new save key may break key-set tests in `tests/test_state.py` or `tests/test_colony.py`; update the set in the same step and run that file too.

1. **Traits: roll, save, load, log, tool.** Files: new `modules/antfarm/traits.py`, `config.py`, `colony.py`, `state.py`, `__init__.py`, new `tools/traits.py`, `tests/conftest.py`, new `tests/test_traits.py`.
   - Config: `TRAITS_ON = True` and one `TRAIT_*` range per trait (values in Data model), comment "phase 11 block 6, provisional overnight".
   - `traits.base()`, `traits.roll(seed)`, `traits.fill(saved, seed)` (roll or base by `TRAITS_ON`, then `update(saved)`), `traits.line(t)` (one log line, sorted keys, floats to 3 places).
   - Exit roll: count by `TRAIT_EXIT_WEIGHTS` (0, 1, 2, 3 with weights 1, 3, 3, 2); the first at `randint(*TRAIT_EXIT_FIRST)`, each next one `randint(*TRAIT_EXIT_STEP)` later; a list of ints.
   - `Colony.__init__`: `self.traits = TR.base()`. `FarmModule.new_world`: `self.colony.traits = TR.roll(seed) if C.TRAITS_ON else TR.base()`. `colony_to_dict` saves `"traits": dict(c.traits)`; `colony_from_dict`: `c.traits = TR.fill(d.get("traits") or {}, world.seed)`. Also `exit_at` as a list after load.
   - Log: after `_build_world`, `logging.getLogger("farm").info("traits %s (%s)", TR.line(t), "rolled on load" if the save had none else "saved" or "new")`.
   - `tools/traits.py <save>`: reads plain or gz JSON (as `tools/perf.py` reads `--save`), prints `traits.line` of the saved dict, or `none saved, rolls: ...` with `fill({}, seed)`.
   - `tests/conftest.py`: autouse fixture `monkeypatch.setattr(C, "TRAITS_ON", False)`; trait tests set it True.
   - Tests (`tests/test_traits.py`): the roll and base cases of Done when; round trip through `state.colony_to_dict` / `restore`; an old-save dict without `traits` rolls once and keeps the same dict through a second save and load; a saved dict missing `grow_exp` gets the rolled one; `tools/traits.py` on `tests/data/save-400x240.json.gz` prints a line (subprocess or `main()`).
2. **Extra entrances by trait.** Files: `config.py`, `colony.py`, `rooms.py`, `tests/test_exits.py`.
   - Config `EXIT_DEPTH` 46, `EXIT_GAP` 22, `EXIT_MAX` 3, `EXIT_TRIES` 40 (the block 4 run used 80; 40 keeps a failed plan cheap; the builder says if the live-save run in step 5 needs more). `EXIT_AT` stays as the base trait.
   - `exit_due`: `at = self.traits["exit_at"]`; false when `len(n.exits) >= min(len(at), C.EXIT_MAX)`; else `born >= at[len(n.exits)]`.
   - `plan_exit`: group the valid tops by room, shuffle the room order with `col.rng`, keep each room's tops shallowest first, then try up to `EXIT_TRIES` tops in that order (round robin over rooms, so one deep room cannot use all tries).
   - Tests: `test_exits.py` cases that read `C.EXIT_AT` read `col.traits["exit_at"]`; new: `exit_at` `[]` plans none; `[20, 30, 45]` plans the third at 45; two rooms both valid, two colony rng seeds pick different rooms (fixture as `room_fixture`). If an existing test fails from the looser limits, change its fixture depth or gap to the new constants, not its seed.
3. **Climbing by trait.** Files: `workers.py`, `tests/test_climb.py`.
   - `_try_climb`: searcher uses `col.traits["climb_p"]`; follower: after the honeydew filter, `if a.perch == a.x: return False`, set `a.perch = a.x`, roll `col.rng.random() < col.traits["follow_climb"]`; with 1.0 the roll is skipped so base worlds draw nothing new (pinned tests keep their rng stream).
   - Tests: follower with `follow_climb` 0 never climbs and rolls once per visit; 1.0 always climbs (as before); `climb_p` from traits is used (set 1.0 and 0.0).
4. **Pantry and chamber shape by trait.** Files: `rooms.py`, `food.py`, `colony.py` (call sites only), `tests/test_room_grow.py`, `tests/test_pantry.py`.
   - `candidate`, `_grown` and `plan_room` take `traits=None` (None means `traits.base()`); `_grown` uses `traits["gallery_depth"]` for gallery or hall, `(traits["pantry_hw"], C.PANTRY_HALF[1])` for the pantry, and stores `"exp": traits["grow_exp"]` in the site. `grow_weight` uses `site.get("exp", C.GROW_EXP)`. `plan_room` passes `col.traits`.
   - `food.store_view`: pantry cap `b * (b + 1) // 2` with `b = col.traits["pantry_base"]`; `_pantry_layout` takes the base (`min(base, ...)` in place of `C.PANTRY_ROWS[0]`, rows capped at `base - r`). Base 7 gives today's 28 and today's rows.
   - Tests: a site from `candidate` with a traits dict carries `exp` and the given pantry width; an old room dict without `exp` grows as before (same weight as `C.GROW_EXP`); `gallery_depth` 30 against 60 turns the same seed row into hall and gallery; pantry base 4 caps the heap at 10 pellets and 4 in the bottom row.
5. **Judge, live-save run, push, docs.** Files: `tools/nests.py`, `tests/test_nests_tool.py` (only if it pins 0.6), `docs/decisions.md`, `docs/status.md`, `docs/owner-review.md`, `docs/roadmap.md`, this plan's Next steps.
   - `JACCARD_MAX` 0.5 (comment: back to the plan value with traits, phase 11 block 6).
   - The block's one headless run (feature check, not balance): copy `/home/pi/farm-data/antfarm/save.json` into a scratch data dir under the scratchpad (`<scratch>/antfarm/save.json`), never write to `/home/pi/farm-data`. Print its traits with `tools/traits.py` (expect "none saved"). Run `SDL_VIDEODRIVER=dummy python3 main.py --persist --ticks 25920 --speed 1000 --data-dir <scratch>` (2592 sim s at dt 0.1, the default `--tps 10`). Then `tools/traits.py <scratch>/antfarm/save.json` must print the same traits as "saved", and the scratch `farm.log` has the `traits ... (rolled on load)` line. Record in one decisions row: the rolled traits, born workers, exits planned and opened (when, room, depth, distance from the founding shaft), `exit_fails`, climbs, milks, `food_in_d`, hunger deaths, `dead_larvae`. If the live seed rolls 0 exits, or its first `exit_at` is above the copy's born workers, say so (that is a valid world) and do not override; no second run.
   - Push `dev`, wait once for the push run, fix failing tests at most twice (the cause, never a new seed). Then dispatch without waiting: `gh workflow run checks.yml --ref dev -f ref=dev -f job=nests`; run id in `docs/status.md`. If refused, write the command in `docs/owner-todo.md`.
   - Docs: decisions rows (trait ranges, the conftest switch, the run); status (block 6 built, run ids, block 7 next); owner-review entry for any choice the build made beyond this plan; roadmap phase 11 line "block 6 built".
   - No `tools/perf.py` run: no drawing or tick cost change (a few dict reads).

## Live-save check

None for balance (block 7 does the balance check and the CI lifecycle run with all traits). Step 5 runs one headless feature run on a copy of the live save: traits rolled once on load and kept, exits by the loosened limits.

## Time budget

About 30 minutes. One headless run on the Pi (step 5, 2592 sim s, under 15 minutes). No perf runs, no grow runs, no extra seeds. The build waits only for the CI push run; the nests job is dispatched and judged by the review.

## Data model

- Colony save key `traits` (additive; missing means roll on load):
  `{"exit_at": [int, ...] (0 to 3 ascending), "climb_p": float, "follow_climb": float, "pantry_base": int, "pantry_hw": int, "gallery_depth": int, "grow_exp": float}`.
- Ranges (config, provisional overnight): `TRAIT_EXIT_WEIGHTS` (1, 3, 3, 2) for 0 to 3 exits; `TRAIT_EXIT_FIRST` (30, 60) born workers; `TRAIT_EXIT_STEP` (10, 25); `TRAIT_CLIMB_P` (0.02, 0.06); `TRAIT_FOLLOW_CLIMB` (0.4, 1.0); `TRAIT_PANTRY_BASE` (4, 7); `TRAIT_PANTRY_HW` (10, 14); `TRAIT_GALLERY_DEPTH` (30, 60); `TRAIT_GROW_EXP` (3.5, 5.0). Floats uniform, ints `randint`, drawn in the order of this list (block 7 appends its draws after these, so block 6 values do not move).
- Room site key `exp` (float, additive; default `C.GROW_EXP`).
- Config: `TRAITS_ON`; `EXIT_DEPTH` 46, `EXIT_GAP` 22, `EXIT_MAX` 3, `EXIT_TRIES` 40. Not a stat; no new stats.

## Effects on other areas

- Live farm: on its next start it rolls traits once from seed 42 and keeps them; its rooms stay; it may plan up to 3 exits as its colony passes each rolled size; its pantry heap may draw smaller.
- CI: nests, lifecycle and soak run rolled worlds (seeds 1 to 3 and 42), so their numbers change from block 6 on; the nests judge is the check for this block, lifecycle for block 7.
- Tests: off by default through conftest; tests that call `FarmModule.new_world` get base traits.
- Runner, other modules, autostart, perf: none.

## Skills and rules the builder must load and keep

- CLAUDE.md Checks and Workflow: pyflakes plus only the step's test files on the Pi; push `dev`, wait once for CI; one headless run under 15 minutes.
- Traits draw only from their own stream; the colony rng gets new draws only where this plan says (room shuffle, follower roll below 1.0).
- Saved data: format 1, additive keys only, read with defaults.
- Never fix a failing test by pinning another seed; no em dashes; plain commit messages without attribution.

## Out of scope

- Colony traits (growth pace, forage boldness, dig eagerness) and the lifecycle levels rule (30 percent): block 7.
- Showing traits on screen (owner: nowhere on screen).
- Reshaping rooms already dug.

## Left out on purpose

- A trait for gallery and hall sizes (`GALLERY_HALF`, `HALL_HALF`): the judge's fill and 3:1 rules were tuned on them; depth and `GROW_EXP` already change the mix and outline.
- `GROW_EXP` under 3.5: block 10.1 saw galleries only 2.4 to 3 times as wide at 3.
- A trait for spurs or backfill: not in the owner's list for block 6.
- A demo: nothing new on screen (the heap and rooms keep their approved looks, only sizes vary).
- A perf run: no draw or tick cost change.

## Decisions

All provisional (overnight, nobody to ask); recorded in `docs/owner-review.md`.

- Traits in a dict on the colony, rolled from `seed ^ 0x7A175`, saved under `traits`; missing keys filled from the roll (saved values win), so block 7 can add keys.
- Tests run with traits off (`TRAITS_ON` False in conftest) so pinned seeds stay; CI's `main.py` runs use rolled traits.
- Exits: 0 to 3 per world, weights 1, 3, 3, 2; first at 30 to 60 born workers, next 10 to 25 later; rooms tried in random order; limits 46 / 22 (owner's tested pair), 40 tries.
- Climbing: `climb_p` 0.02 to 0.06 (today 0.04 in the middle), followers climb with 0.4 to 1.0, rolled once per stem visit.
- Pantry: half width 10 to 14, heap base 4 to 7 (10 to 28 pellets).
- Chambers: gallery depth 30 to 60 rows (today 45), `GROW_EXP` 3.5 to 5.0 (today 4), kept per room.
- `JACCARD_MAX` back to 0.5 as the owner asked; the review judges the dispatched nests run.

## Next blocks

- Phase 11 block 7: colony traits (growth pace, forage boldness, dig eagerness), lifecycle levels rule to 30 percent, live-save check and CI lifecycle run.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-11-block-6.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-11-block-6.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-11-block-6.md -OpusEffort medium -NoQuestions > .run-block/phase-11-block-6.log 2>&1 &
```
