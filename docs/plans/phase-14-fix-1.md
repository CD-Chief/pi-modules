# Phase 14 fix 1: ants spread out, and the work shows

## Why

- Goal (owner, 2026-12-30): clumped ants cannot be told apart, feeding larvae is hidden under other ants, and resting ants should use the walls and the back wall, not only the floor.
- Evidence, live save of 2026-12-30 23:00 (80 workers, 25 larvae): 14 ants stood on the one cell (495, 237), all of them nurses in `feed` or `tend` and foragers in `prey`. Cause: `pile_field` leads everyone to the same few source cells (`PILE_STAND`), and they stop on the first one. `rest_spot` only offers floor cells, and `pick_room` gives a small chamber as many ants as a big hall. `_build_blits` draws workers in list order, so a resting ant can cover a feeding one.
- Look: `docs/design/phase-14-fix-1.png` (left now, right the prototype), made by `docs/design/phase-14-fix-1-proto.py`. In the prototype the most ants on one cell fell to 2, after 1500 and after 4000 ticks, with 80 workers alive, no more dead larvae and larva hunger under 0.002.
- Alternative: draw order alone. Rejected: with 14 ants on one cell it only changes which ant is on top.
- Risks: nurses walk a little further before they feed; a room with a low roof has no back wall places over the brood; more rng draws shift seeded tests (fix the cause, never pin another seed).
- How we will know: the tests below, the CI push run, one live-save run and one perf run.

## Goal

Each nurse and prey carrier has its own place round the brood, resting ants spread over the floor, side walls and back wall of rooms in proportion to their size, and working ants are drawn over idle ones.

## Done when

- In a colony of at least 30 workers with 20 larvae, no more than 3 workers in `feed`, `tend`, `prey`, `rest` or `settle` stand on one cell.
- Nurses at the brood stand on the back wall over it, head down to a larva, where the room is high enough; in a low room they spread along the floor beside it.
- Resting ants are seen on the back wall as well as the floor, and big halls hold more of them than small chambers.
- Draw order, back to front: resting and settling, walking, working (feeding, sharing, carrying, tending the queen), the queen.
- The live-save run ends with as many workers, no extra dead larvae, and `larva_hunger` no higher than 0.02.
- Perf within 10 percent of phase 14 block 3's winter numbers (`docs/decisions.md`), or the rise recorded with its cause.

## Steps

One commit each. Check per step: `python3 -m pyflakes` on the changed files and `timeout 300 python3 -m pytest -q` on the test files named.

### 1. Resting places

Files: `modules/antfarm/workers.py`, `modules/antfarm/config.py`, `tests/test_rest_spread.py`.

- `rest_cells(col, i)`: the walkable cells of room i's chamber (its tunnel left out; room 0 or an unfinished room: `nest.chamber`). `room_floor` stays for its other callers.
- `rest_spot` samples `SETTLE_SAMPLE` cells (6 to 14) from `rest_cells` and takes the least crowded within `SETTLE_R` (3 to 5) columns and new `SETTLE_RY` 3 rows. In a room with brood, leave out the columns from 3 before to 4 past the brood heap, unless nothing is left. It counts ants in `rest`, `settle` (their target), `feed`, `tend`, `prey` and `court`.
- `pick_room`: a weighted draw, weight = cells / (1 + workers in `home`, `settle` or `rest` for that room), times `HOME_REST` 0.4 for the queen's room. Keep the pantry rule and the winter rule (deepest half) as they are.
- A `rest` ant keeps the normal of its cell, so the back wall shows the top view. Poses stay side views only.
- Tests: ten ants still stack at most 2; with a big hall some rest at normal (0, 0); a room four times as large gets clearly more ants; the winter and pantry rules still hold.

### 2. Own places round the brood

Files: `modules/antfarm/ants.py`, `modules/antfarm/state.py`, `modules/antfarm/workers.py`, `modules/antfarm/config.py`, `tests/test_nurse_feed.py`, `tests/test_prey_larvae.py`, `tests/test_migrate.py`.

- New ant slot `stand` (cell or None).
- `brood_spot(a, col, i)`: candidates are the cells 4 rows above each item of pile i in `brood.pile_layout` (frame px // 2), at its middle column, when that cell and the one 3 rows higher are in the chamber. Free means no other working or resting ant's place within 3 columns and 3 rows. Pick a free one at random; with candidates but none free, wait at a `rest_spot` cell; with no candidate (low room), the least crowded floor cell beside the brood.
- Cache the layout by `col.brood_rev`, so it is not laid out again for every nurse.
- `feed`, `tend` and `prey` (after arriving) first `walk_to` the place, then act as today. Feeding holds only start there. The walk counts against `a.timer`, and an ant that cannot get closer acts where it is.
- On a back wall place the ant faces down (`dir` 2). Clear `stand` when the task leaves these three.
- Tests: ten nurses with crops take different cells and larvae get fed; a prey carrier feeds from its place; an unreachable place does not stall a nurse; a low room falls back to the floor; an old save loads.

### 3. Working ants on top

Files: `modules/antfarm/render.py`, `tests/test_render.py`.

- `draw_rank(a)`: 0 `rest` and `settle`; 1 everything else; 2 `share_t > 0`, `carrying`, or task `feed`, `prey`, `court`, `queen`; 3 the queen. `_build_blits` draws a sorted copy (stable sort); `col.workers` is never reordered, because its order steers the simulation.
- The followed ant is drawn in its own rank; its outline is unchanged.
- Tests: a feeding ant and a resting ant on one cell, in both list orders, draw the feeding one last; `col.workers` keeps its order.

### 4. Live-save run, perf, docs

- One headless run, under 15 minutes, on a scratch copy of `/home/pi/farm-data/antfarm/save.json`: 26000 ticks. Record workers, dead larvae, `larva_hunger`, store and the most workers on one cell, sampled over the last 600 s. Never write to `/home/pi/farm-data`.
- `tools/perf.py` as in CLAUDE.md, once.
- Screenshots in `.screenshots/phase-14-fix-1/`: `--camera 3,990,465` and `1,1000,440`.
- One decisions row, `docs/status.md`, push `dev`, wait once for the CI push run. Start a CI lifecycle run (feeding changes); the review judges it.

## Data model

Ant slot `stand`: a cell or None, `ANT_DEFAULTS` None, in `TUPLE_FIELDS`, classified in `state.py` for migration the same way as `target`. Save format stays 1.

## Effects on other areas

- Director, captions and follow read the task names, which do not change.
- `share.step` pairs ants within `SHARE_DX`, `SHARE_DY`: spreading may lower the number of shares. Record it in the live-save run.

## Skills and rules

CLAUDE.md: work on `dev`, no em dashes, light checks only, no attribution in commits.

## Out of scope

- Entrances and the dead-end stubs (phase 14 fix 2).
- The queen lying in front of part of the brood heap.
- New resting or feeding sprites.

## Left out on purpose

- Ants that block each other: costs path finding and causes jams in 4-cell tunnels.
- Ceiling resting: ceiling walking was dropped (owner, 2026-12-25).

## Decisions

- Working ants over idle ones; ants rest on side walls and the back wall (owner, 2026-12-30).
- Own places round the brood, and rooms filled by size (planner, from the live save).
- Look: provisional until the owner has seen `docs/design/phase-14-fix-1.png`; starting the build approves it.

## Next steps

```
/clear
```
```
/model opus
```
```
/plan-next phase 14 fix 2
```

Or plan, build, review and fix in one run, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 14 fix 2" -MaxBlocks 1 -OpusEffort medium
```

Detached (stops at the first question, such as the demo approval):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 14 fix 2" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-14-fix-2.log 2>&1 &
```
