# Phase 9 fix 3: growth ramp off, nurse feeding delivers enough, CI green

## Why

- Goal: finish phase 9 block 2. Its two review rounds ended with blocking findings (`docs/plans/phase-9-block-2-review.md`, round 2). Owner, 2026-12-20: take the growth ramp out, keep the nurse crop feeding, and get CI and the lifecycle judge green.
- Evidence:
  - The CI lifecycle run 48890645694 on b66960c (ramp 0.5, `FEED_BOOST` 3.0) gave peak 41 and a mean of 24.7 workers from day 250. The judge needs 45 to 75, and the halves differ by 25 percent. Dead larvae were 16 of 99 laid. The phase 7 merge passed the same judge.
  - An earlier run, with the hold timer not yet fixed, gave peak 70 and a mean of 38.3 with 0 dead larvae. So the feeding flow (crop fill, store to pile, holds, `FEED_MAX_S`, the queen's share of nurse time) now brings the brood too little.
  - The block's growth runs showed that the code without the ramp (8939346) already reaches 22 workers at day 170 on seed 42, inside the owner's 20 to 30 target. With the ramp it reached 9.
  - The CI tests on b66960c: 1 failed of 873, `tests/test_store.py::test_balance_and_never_negative` (`assert d_in > 0 or d_used > 0`: no food in or used over 4 days in `opened_colony(2)`).
- Alternative: retune the ramp. Rejected by the owner, because the target is met without it.
- Risk: feeding tuned too high makes food vanish from the store faster. The live-save check records the store and food use.
- How we will know: the lifecycle judge passes on CI, the brood feed coverage is at least 0.95, dead larvae are no higher than fix 2's, the queen gets meals in a check with a low reserve, and the full suite is green.

## Goal

The growth ramp is off (`RAMP_MIN` 1.0). Nurses deliver at least what the larvae need. The test failure is fixed with its intent kept. The CI lifecycle judge passes.

## Done when

- Ramp off:
  - `RAMP_MIN = 1.0`, with the comment saying it is off by the owner's choice (2026-12-20) and that 0.5 halved growth.
  - `ramp()` and its tests stay; the tests use a monkeypatched `RAMP_MIN` where they need a ramp.
  - A test: with the config defaults, the cap equals `BROOD_PER_WORKER * workers + BROOD_BASE`.
- Feed coverage:
  - A new colony stat `feed_cover`: the food given to larvae over the last colony day, divided by what the larvae needed (`FEED_COST_D` per hungry larva per day, counted each brood step). It is 1.0 when no larva is hungry.
  - Kept as a smoothed value (same `trend` as the food rates), in the stats, passed through `stats()`, not saved (recomputed).
- Feeding tuned: a headless run on a copy of `/home/pi/farm-data.backup-2026-12-11-before-new/antfarm/save.final.json` (the old colony, 72 ants, with brood), 2592 sim s at dt 0.1.
  - Find which limit binds: nurse time at the pile against walking and the queen, `FEED_MAX_S`, crop size, or the number of nurses. Write the finding in the decisions row.
  - Change at most two of `FEED_BOOST` (up to 5.0), `FEED_MAX_S` (up to 180), `NURSE_CROP` (up to 0.04) and `NURSE_LARVAE`, so that mean `feed_cover` is at least 0.95 and `dead_larvae` is no higher than fix 2's (8939346) on the same run.
  - Record each try.
- Queen meal: the same check run once with the queen's reserve set to 0.6 on the copy. Record `queen_feeds` (expected above 0) and the reserve at the end (expected above 0.6). This covers round 1 minor 4.
- `tests/test_store.py::test_balance_and_never_negative` passes with its intent kept: food is moving, and the books balance, including food held in nurse crops (`d_in - d_used` equals the change in `col.food` plus the change in crops). Find why nothing moved in 4 days (fixture roles, nurses holding food in crops, or foragers finding nothing), and say in the commit what changed.
- The CI full suite is green on the pushed commit.
- The CI lifecycle run:
  - After the push, start it with `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`, wait for it (`gh run watch <id> --exit-status`, about 15 minutes) and read the judge's lines.
  - It must pass. If it fails only on "levels off", record the numbers, say so in status, and stop for the owner; do not change the ramp.
  - From its kept stats (artifact, or the "Stats summary" step), record the workers at colony day 170 on seed 42. The owner's target is 20 to 30. Record it, do not tune to it.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, with the numbers in the decisions row.
- Light checks pass on each step's test files.

## Steps

1. Ramp off (`modules/antfarm/config.py`, `tests/test_level.py`).
   - `RAMP_MIN` 1.0 and the tests as in Done when.
   - Check: `timeout 300 python3 -m pytest -q tests/test_level.py`, then pyflakes on `modules/antfarm`.

2. Feed coverage stat (`modules/antfarm/brood.py`, `modules/antfarm/colony.py`, `modules/antfarm/__init__.py`, `tests/test_nurse_feed.py`, `tests/test_modules.py`).
   - `feed_cover` as in Done when.
   - Tests: 1.0 with no hungry larva; below 1 with hungry larvae and no nurse; the stat key is present.
   - Check: `timeout 300 python3 -m pytest -q tests/test_nurse_feed.py tests/test_modules.py`, then pyflakes on `modules/antfarm`.

3. Feeding tuned (`modules/antfarm/config.py`, and `modules/antfarm/workers.py` only if the binding limit is in the flow, not a number).
   - Run the live-save check on 8939346 and on the new code. Tune as in Done when, then run the queen check.
   - Check: `timeout 300 python3 -m pytest -q tests/test_nurse_feed.py tests/test_wellbeing.py`, then pyflakes on `modules/antfarm`.

4. The store test (`tests/test_store.py`, and code only if the books really do not balance).
   - Check: `timeout 300 python3 -m pytest -q tests/test_store.py`, then pyflakes on `modules/antfarm tests/test_store.py`.

5. Docs, push, CI (`docs/decisions.md`, `docs/status.md`).
   - Perf; one decisions row with the check, the tries, the queen check and perf.
   - Push `dev`, and wait for the suite (`gh run watch`). Start the lifecycle run, wait, and add its judge lines and the day 170 workers to the decisions row and status.
   - Status: block 2 and this fix. The live farm is on 8939346 with the new world (colony day 26 on 2026-12-20, sealed), and needs block 2 and this fix deployed after review.

## Data model

- No new save keys. `feed_cover` is a stat only (recomputed).
- Changed config: `RAMP_MIN` 1.0, plus at most two feeding values (step 3).

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU: one sum per brood step.
- Lifecycle: back toward the phase 7 levels, and the CI run checks it.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on the dev branch, light checks only, plain commits with no attribution, no em dashes.
- Block 1's books: every unit of food is counted once in `food_in` and once in `food_used`. Food in a crop is neither in the store nor used.
- Waiting: run tests in the foreground with `timeout`. Wait on CI with `gh run watch`, and on background runs by PID. Never use `until ! pgrep -f`.

## Out of scope

- Phase 9 block 3: prey to larvae, brood piles by stage, the queen walking.
- Seasons (parked).
- Retuning the ramp.

## Left out on purpose

- Removing the ramp code: `RAMP_MIN` 1.0 turns it off and keeps it ready, should seasons or a later tune want it.
- Feeding larvae straight from the store again: the owner asked for food passed mouth to mouth.

## Decisions

- The growth ramp is off; the code without it already meets the 20 to 30 target at day 170 (owner, 2026-12-20).
- Nurse crop feeding stays, tuned to cover the larvae's need (owner, 2026-12-20).
- Named phase 9 fix 3, the fix of block 2 after its two review rounds (planner).

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-9-fix-3.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-9-fix-3.md -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-9-fix-3.md -OpusEffort medium -NoQuestions > .run-block/phase-9-fix-3.log 2>&1 &
```
