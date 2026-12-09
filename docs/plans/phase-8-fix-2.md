# Phase 8 fix 2: ants rest across the room floor, not piled at the doorway

Light plan.

## Why

- Goal: the owner asked (2026-12-09) why the ants do not fill the new chambers. They do go to them; they stop at the doorway.
- Evidence: the live save (`/home/pi/farm-data/antfarm/save.json`, 1dd923d, 69 workers, 6 finished rooms) has workers spread over all 7 rooms by `a.room` (9 to 13 each), but each room's ants stand on one or two cells: room 1's 9 at (444, 202), room 4's mostly at (460, 228), room 6's 8 at (429, 230) while its floor runs to x 403. `room_field` makes every floor cell a source (distance 0), and `arrived` is true on the first source reached, so `_go_rest` turns the ant to `rest` on the floor cell nearest the door. Stacked sprites draw as one ant, so the rooms look empty.
- Alternative: one nav field per floor cell (too many fields), or random floor targets (ants could still stack). A short greedy walk to the least crowded of a few sampled floor cells is cheap and spaces them by crowding, as the nest digging plan wants.
- Risk: an ant stuck on a step in the floor; the walk gives up after `SETTLE_MAX_S` and rests where it is. Old saves load unchanged (a new task value only).
- How we will know: a test with 10 ants sent to one room ends with no cell holding more than 2; the new stat `rest_stack` on a copy of the live save drops from today's 8 or more to 2 or less.

## Goal

An ant that reaches its room walks along the floor to a quiet spot, then rests, so the chambers fill from the doorway to the far end.

## Done when

- On arrival at its room in `_go_rest`, the ant samples `SETTLE_SAMPLE` walkable floor cells of that room (room 0: `nest.floor`), picks the one with the fewest workers resting or settling within `SETTLE_R` columns and 2 rows (ties at random), and takes task `settle` with that cell as `target`; it walks there with seek's stop-start pace, then rests `IDLE_S` as today.
- The walk is greedy: each step takes a move from `moves()` that lowers the Chebyshev distance to the target (turn weights as in seek); it rests where it is when no move does or after `SETTLE_MAX_S` sim s.
- Any role that rests through `_go_rest` (idle, dig, nurse, forage, clean) settles; eating is unchanged.
- `settle` is in `state.CELL_TASKS`, so a migrated 400x240 save shifts its target; no new saved field.
- Stat `rest_stack`: the most resting workers on one cell (module stats, additive).
- Test: 10 workers sent to one finished room with 18 or more floor cells end with `rest_stack` at most 2; a settle with a blocked target rests within `SETTLE_MAX_S`.
- Headless on a copy of the live save in the scratchpad (never write `/home/pi/farm-data`): after 1200 sim s, `rest_stack` at most 2 and ants on at least half the floor of rooms 1, 2 and 6. Numbers in a decisions row.
- Light checks pass.

## Steps

1. Settle on the floor (`modules/antfarm/workers.py`, `modules/antfarm/ants.py`, `modules/antfarm/config.py`, `modules/antfarm/state.py`, `tests/test_rest_spread.py` new).
   - Config with comments: `SETTLE_SAMPLE = 6`, `SETTLE_R = 3`, `SETTLE_MAX_S = 30.0`.
   - `Ant.walk_to(dt, world, rng, tx, ty, speed)` in `ants.py`: seek's bout and pause logic, the greedy step above; returns None when arrived or stuck, else True/False as seek.
   - `workers._go_rest`: on arrival pick the spot (helper `rest_spot(a, col)`), task `settle`; `settle` walks, then `rest` with `timer` from `IDLE_S`. Keep the rest of `_go_rest` as it is.
   - `state.CELL_TASKS` gains `"settle"`.
   - Tests as in Done when, using the helpers of `tests/test_brood_rooms.py` (`opened_colony`, `add_room`).
   - Check: `python3 -m pytest -q tests/test_rest_spread.py tests/test_brood_rooms.py tests/test_rooms.py tests/test_roles.py tests/test_migrate.py tests/test_state.py`, pyflakes on `modules/antfarm tests/test_rest_spread.py`.

2. Stat, live-save check, docs (`modules/antfarm/colony.py` or `modules/antfarm/__init__.py` for stats, `docs/decisions.md`, `docs/status.md`).
   - `rest_stack` in the colony stats.
   - Headless check on the live save copy (load as in fix 1's check), before (today's code: about 8) and after; write both in a decisions row with the cause.
   - Status: the fix, and that the live farm needs it deployed after review (`docs/live-farm.md`, "Update it").
   - Check: `python3 -m pytest -q tests/test_modules.py tests/test_rest_spread.py`, pyflakes on `modules/antfarm`.

## Data model

None saved. Task value `settle` (target a cell). Stat `rest_stack`. Config `SETTLE_*`.

## Effects on other areas

- Runner, renderer, autostart: none. CPU: one crowd count over the workers per arrival (rare); no new nav fields.
- Lifecycle: ants spend a few more sim s walking before a rest; food and brood untouched.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (dev branch, light checks only, plain commits with no attribution, no em dashes).
- Ground rules in `docs/roadmap.md` (ants sense only what is near them, low CPU).

## Out of scope

- Rooms 3 and 4 of the live nest overlap on row 228 (two plans dug into one chamber): for the nest digging work.
- How much room the colony digs (`ROOM_ANT`, `ROOM_FILL`): nest digging work.

## Left out on purpose

- Eating at the doorway: a meal is short, and the ant then settles on its next rest.
- Ants already resting in a stack on the live farm: they leave at the end of the rest and settle on the next one, within minutes.

## Decisions

- Fix the doorway pile now, before climbing (block 3). Owner, 2026-12-09.

## Next steps

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-8-fix-2.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-8-fix-2.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-8-fix-2.md -OpusEffort medium -NoQuestions > .run-block/phase-8-fix-2.log 2>&1 &
```
