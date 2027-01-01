# Faster ants

Light plan

## Why

- Goal (owner, 2026-12-31): the second half of the faster simulation. After the path fields moved to C, long runs gained only about 1.2 to 1.3 times; the rest is the ants' own code.
- Evidence (stats rows of the CI nests runs 53023591724, 6,000,000 ticks each): about 30 percent of a run is a fixed cost per tick (0.04 ms with no ants), 60 percent is about 4 microseconds per ant and tick, 10 percent is outside the ticks.
- Evidence (profile of a young colony after 1,000,000 ticks): half of the fixed cost is `food.lift`, which looks under each of about 58 items on the ground every tick, although an item only moves when a cell changes.
- Alternative: the ants in C. Left out: every random draw would have to stay in the same order in two languages.
- Risk: a changed order of random draws changes every seeded run. So each step is compared with the code before it on four saves, by the hash of the saved state.

## Done when

- Equal saved state with the code before this block, on a young, a middle and a full colony and the test save, and over the lifecycle and nests runs on CI.
- The full suite passes, and CI passes on `dev`.
- Times before and after are in `docs/decisions.md`.

## Steps

One commit each.

1. **Items on the ground.** `food.lift` looks again only when a cell or the list of items changed; `food.step` builds a new list only when an item expired; `colony.lift` reads `world.open` directly. Test: an item still falls when the ground under it goes, and rises when it is covered.
2. **The loop over the ants.** `workers.update`: an ant at rest only counts its timers. `colony.update`: colour level only for the first small workers; `roles.enough` stops counting born workers at the number asked for. Test: `enough` against a full count; a resting ant's timers against the long way.
3. **Walking.** Tables for turns and drawn direction, one function for the weighted choice, fewer calls in `seek`, `arrived` and the search on the ground. Test: tables against the functions they replace.
4. **Room cells.** `workers.rest_cells` keeps its answer until a cell changes. Test: equal to a fresh answer after digs and fills.
5. **Saves and open cells.** `World.to_state` packs the cells again only when they changed since the last save (42 ms a save on the PC, 2,000 saves in a long run); `is_open` reads `world.open` instead of the numpy grid; colours only for ants young enough to change. Tests: a save after a change holds it; `is_open` and `is_solid` against the cells. `tests/test_nests_tool.py` wrote the grid directly, which the game never does; it now uses `set_cell`. Docs, full suite, push, long CI runs.

## Data model

None. Nothing new is saved.

## Effects on other areas

- The live farm: less load on the Pi once the owner updates it (not measured on the Pi). The game itself is the same.

## Out of scope

- Why colonies are smaller than in earlier runs (`docs/status.md`, Open).
- The statistics rows.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/review-block docs/plans/phase-19-block-2.md
```
