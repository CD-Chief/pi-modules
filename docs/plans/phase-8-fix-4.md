# Phase 8 fix 4: no 90 degree flips on mound bumps

Light plan.

## Why

- Goal: the owner saw ants on the live mound turn 90 degrees for a moment where the mound has a spike (2026-12-09: "looks buggy").
- Evidence: the live save's mound top is jagged: left of the entrance (x 415 to 432, rows 164 to 166) the surface steps by 1 and 2 rows within a cell or two, with single grains standing up and 1-wide pits. On a 2-row step an ant goes from the floor at (x, y) up into (x, y - 1), which is walkable only because the wall cell beside it is solid; there `surface_normal` (`modules/antfarm/ants.py`) has no solid below and returns a wall normal, so `SpriteBank.sprite_for` draws the side profile turned 90 degrees for that one step; the next step is on the floor again. The bumps stay because a grain that has settled never moves again: rain wash (`Colony.wash_step`) lifts the top grain of the highest column and drops it on a neighbour, leaving a pit beside a peak, and `SLIDE_STEP` 2 only lets a grain slide when the landing cell is 2 rows lower (a 3-row surface step).
- How it is usually handled: platform games let a character climb low steps without a pose change and keep the wall pose for real walls (a step height); falling-sand engines wake a resting grain when a neighbour changes, so loose material keeps its slope (angle of repose). Both are cheap here.
- Risk: ants on real tunnel walls must keep the wall pose; the mound must not creep into the nest's keep columns or bury ants and items; the live save's mound changes shape a little on the first load (it relaxes once).
- How we will know: a test walks an ant over a 2-row step and sees the floor pose at every step; a 4-row wall still gives the wall pose; the new stat `pose_flips` (a pose change undone on the very next step) drops on a copy of the live save.

## Goal

Ants walk over the mound without flipping, and the mound's loose top keeps an even slope with no 2-row steps.

## Done when

- Pose: an ant in an open cell with no solid below keeps the floor normal (0, -1) when the solid beside it is the top of a step: the cell above that wall cell is open (the wall ends at this row), and a floor lies at most `STEP_MAX` rows (config, 2) below in the ant's own column (solid at (x, y + k) for some k up to `STEP_MAX`, every cell between open). A wall taller than `STEP_MAX` (tunnel and shaft walls, chamber sides) keeps today's wall normal. The sprite may be drawn up to 2 px lower in that case so it does not float (builder's choice; note it in decisions).
- Mound: a resting spoil grain on top of a column above the original ground slides to a free neighbour column whose top is 2 or more rows lower (surface step of 2 or more), as wash does today, in or out of rain. Checked only near changes: the columns beside any spoil top that changed (settle, wash, dig, slide), and once over the whole mound when a world is loaded or built. Keep columns and columns with an ant, item or food item on them are skipped (as `wash_step`'s `free`) and checked again on a later step. At most `RELAX_MAX` (config, 8) grains move per sim second, so a big relax spreads over time.
- Stat `pose_flips`: ant steps whose normal changed and changed back on the next step (counter since start); passed through the module's `stats()` (add it to the names in `modules/antfarm/__init__.py`, as fix 2 had to for `rest_stack`).
- Tests: the 2-row step and 4-row wall above; a 1-wide spike of 2 grains on a flat spoil top relaxes to steps of at most 1; nothing moves into keep columns or onto a column with an ant; the existing spoil, wash and ant tests pass unchanged (or the change is explained in decisions).
- Headless on a copy of the live save in the scratchpad (never write `/home/pi/farm-data`): before and after the fix, 1200 sim s each: `pose_flips`, the largest surface step within the mound, grains moved. Numbers in a decisions row.
- Light checks pass.

## Steps

1. Pose over low steps (`modules/antfarm/ants.py`, `modules/antfarm/colony.py` stats, `modules/antfarm/__init__.py` stats, `modules/antfarm/config.py`, `tests/test_ants.py`).
   - `STEP_MAX = 2` with a comment. `surface_normal` gives (0, -1) in the low-step case above; everything else unchanged.
   - `pose_flips` counted where the normal is set (`Ant._take`), kept on the colony, not saved.
   - Tests: 2-row step and 4-row wall, as in Done when.
   - Check: `python3 -m pytest -q tests/test_ants.py tests/test_sprites.py tests/test_modules.py tests/test_nest.py`, pyflakes on `modules/antfarm tests/test_ants.py`.

2. The mound relaxes (`modules/antfarm/colony.py`, `modules/antfarm/config.py`, `tests/test_spoil.py`).
   - `RELAX_MAX = 8` (grains per sim s) with a comment. A small pending set of columns; `Colony.relax(dt)` after `settle` and `wash_step` in `update`; reuse `wash_step`'s slide (a helper both call), so wash keeps its own rule and numbers.
   - Full pass on load and on a new world (columns of the mound only, between `nest.ground` and the surface).
   - Tests as in Done when.
   - Check: `python3 -m pytest -q tests/test_spoil.py tests/test_midden.py tests/test_shelter.py tests/test_colony.py`, pyflakes on `modules/antfarm tests/test_spoil.py`.

3. Live-save check and docs (`docs/decisions.md`, `docs/status.md`).
   - The headless check above, before (the commit before step 1) and after.
   - Decisions row: cause, the two rules, numbers. Status: the fix, and that the live farm needs it deployed after review.
   - Check: `python3 -m pytest -q tests/test_modules.py`, pyflakes on `modules/antfarm`.

## Data model

None saved. Config `STEP_MAX`, `RELAX_MAX`. Stat `pose_flips`.

## Effects on other areas

- Runner, autostart: none. Renderer: none beyond the pose (and the optional 2 px offset).
- CPU: a few column checks per changed spoil top; the full pass once per load. Grains move one at a time, so ground redraws stay small.
- The live mound changes shape a little after the deploy (it settles to steps of 1 over a minute or so).

## Skills and rules the builder must load and keep

- `CLAUDE.md` (dev branch, light checks only, plain commits with no attribution, no em dashes).
- Ground rules in `docs/roadmap.md` (only changed cells redrawn, low CPU).
- Decisions rows on spoil settling, the mound and rain wash (phase 7 block 2) and the keep columns.

## Out of scope

- Tilting sprites to the slope (a smooth rotation): more sprites and drawing for little gain while the floor pose fixes the flip.
- Ceiling walking (parked).
- The nest's own tunnel walls and chambers: they keep today's poses.

## Left out on purpose

- Flattening 1-row bumps: a 1-row step is walked without a flip once the pose rule is in, and moving such a grain only moves the bump.

## Decisions

- Fix the mound flips as phase 8 fix 4, after fix 3. Owner, 2026-12-09.
- Both parts (pose over low steps, mound relaxes): planner, from how games and sand engines handle it.

## Next steps

Review round 1: no blocking findings (2 minor in `docs/plans/phase-8-fix-4-review.md`). Deploy fix 4 to the live farm (`docs/live-farm.md`, "Update it"), then build fix 5 (already planned).

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-8-fix-5.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-8-fix-5.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-8-fix-5.md -OpusEffort medium -NoQuestions > .run-block/phase-8-fix-5.log 2>&1 &
```
