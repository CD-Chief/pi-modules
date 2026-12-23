# Phase 10 block 6: quiet spurs backfilled now and then (look F1)

## Why

- Goal: the roadmap's old-tunnel rule (`docs/roadmap.md`, phase 10: "galleries unused for a long time are slowly backfilled with spoil now and then, so the nest keeps changing (never a path the colony uses, never the queen's or brood chambers)"), with the approved look F1 (`docs/design/phase-10.png`: packed spoil a shade off the soil, readable as an old tunnel).
- Evidence in the code: block 5 added dead-end spurs (`Nest.spurs`, `rooms.plan_spur`), at most `SPUR_MAX` 6, and nothing ever closes them, so after six spurs the nest stops changing. Nothing targets a spur, so they are the quiet passages. SPOIL cells already draw in the spoil colours by layer shade (`render.build_lut`, `palette["spoil"]`), which is F1; the storm plug already fills a cell with SPOIL by a worker job (`shelter.run_plug`), the pattern to reuse.
- What gets filled: spurs only. A spur is a dead end off a room floor; filled from its tip inward it can never cut a path, and no other structure points at it (rooms, exits and new spurs start from rooms). Unused rooms are left out: removing a room shifts the indexes used by `nest.home`, exits, spurs and piles (see Left out on purpose).
- Alternative: diggers drop the spoil of new digging into the spur instead of carrying it out (true to life, cheaper trips). Rejected for now: once rooms suffice digging stops, so spurs would never fill; the plug's abstract fill works with or without digging.
- Risk: an ant or item shut in (fill only an empty cell with no ant at or past it; `lift()` after each fill as the plug does); churn of nav fields (one cell per `BACKFILL_GAP_S`, as slow as the plug); pinned-seed tests drift if the colony rng is drawn more (draw only when an idle spur exists, as `spur_check` does).
- How we will know: unit tests per step (a seeded colony fills an idle spur, open cells reachable before stay reachable, protected cells never filled, round trip), CI green.

## Goal

A finished spur that no ant, brood or item has used for `BACKFILL_IDLE_S` is now and then picked for backfill. Diggers then pack it with spoil one cell at a time, from the tip inward, one cell offered every `BACKFILL_GAP_S`; the filled cells show as packed spoil in the shade of the layer around them. When the spur is solid it leaves `nest.spurs`, so a new spur can be cut later and the nest keeps changing.

## Done when

- Each spur dict has `used` (sim time `col.t` when an ant, the queen or an item was last seen on one of its cells, set when it is done; None on an old save, set to `col.t` at the first check) and `fill` (bool, default False). Both saved inside the spur dict; old saves load with `used` None and `fill` False.
- `Colony.fill_check()`, called from `room_check` every `ROOM_CHECK_S` after the spur finish step: updates `used` of every done spur from the ants (`self.queen` and `self.workers`) and `self.items` cells; when no spur has `fill` True and some done spur has `col.t - used >= BACKFILL_IDLE_S`, one colony rng draw: with chance `BACKFILL_P` the oldest idle spur gets `fill` True. No rng draw when no spur is idle. The nest must be open; no fill starts during `col.shelter` or `col.rain_plug`.
- `Colony.fill_target()` returns the next cell to pack or None: None while `fill_wait > 0`, during shelter or rain plug, or with no filling spur; else the open cell of the filling spur farthest along `cells` (cells run from the start outward, floor then upper per column, so the walk goes backward: tip upper, tip floor, next column upper, ...) that is not protected, has no item and no ant on it or on any open spur cell farther along. Protected: `nest.in_keep(x)`, any cell of `nest.chamber`, `nest.shaft`, `nest.plug`, any room's `cells`, any exit's `cells`, or any other spur's cells. When no open unprotected cell is left the spur is removed from `nest.spurs`, `backfills` goes up by 1, `version` goes up, and None is returned.
- `world.fill_shade(x, y)` (or `W.fill_shade(world, x, y)`): the spoil shade of the most common natural soil among the 8 neighbours (`SPOIL_SHADE` of TOPSOIL, DIRT, CLAY; ties to the deeper layer), DIRT's shade 1 when none.
- `roles.decide`: in the dig branch, after `has_work`, `dig = C.BACKFILL_STIM` when `colony.fill_target()` is not None (rain plug still gives 0).
- `workers._start_dig`: after the plug and the faces, a fill target gives `a.target = target`, `a.task = "pack"`, `a.timer = -1.0`; `_run_dig` handles `"pack"`: walk to a stand cell (`stand_cells(world, x, y)`, nav key `("pack", x, y)`), work `uniform(*DIG_CELL_S)` sim s (no hardness factor: packing spoil), then, if the cell is still the colony's `fill_target()`, `world.set_cell(x, y, W.SPOIL, fill_shade)`, `col.lift()`, `col.fill_wait = C.BACKFILL_GAP_S`, `col.version += 1`; then `done(a, col)`. A stale target (filled already, not the target any more) just ends the job.
- `col.fill_wait` counts down by `dt` in the colony update (wherever `room_check` is called), never below 0.
- Stat `backfills` (spurs filled, saved colony int, default 0); colony `fill_wait` saved (float, default 0.0). Both added to the colony save, to `state.NOT_COORD["colony"]`, and to the stat key sets in `tests/test_colony.py` and `tests/test_modules.py` as needed.
- A filled spur's cells may be dug again by a later spur (SPOIL is diggable); nothing stops it.
- pyflakes clean; step test files pass; CI green after the push.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. If a pinned-seed test drifts, find why the walk changed and fix the cause (for example an rng draw taken when no spur is idle); do not pin another seed.

1. **Spur use and the fill choice.** Files: `modules/antfarm/config.py`, `colony.py`, `state.py`, new `tests/test_backfill.py`, `tests/test_state.py` if its key lists need the new keys.
   - Config: `BACKFILL_IDLE_S` 4320.0 (5 colony days at `LIFE_DAY_BASE` 864), `BACKFILL_P` 0.05 per room check, `BACKFILL_GAP_S` 45.0 sim s between cells, `BACKFILL_STIM` 0.3.
   - In `room_check`, where a spur is marked `done`, set `sp["used"] = self.t`. `fill_check()` as in Done when, called once per check after the finish steps (also on the branches that return early, so place it before `if n.work or RM.growing(n) is not None`).
   - Colony `backfills` 0 and `fill_wait` 0.0 in `__init__`, saved and loaded with defaults; `fill_wait` counts down in the colony update.
   - Tests (fixture: reuse `spur_colony` / `room_nest` style from `tests/test_spurs.py`, a colony with one done spur): `used` follows an ant placed on a spur cell; no draw and no fill while the spur is younger than `BACKFILL_IDLE_S` (count rng calls with a wrapper); with `BACKFILL_P` 1.0 and an idle spur, `fill` goes True on the oldest idle one, only one at a time; nothing during shelter; round trip of a nest with `used` and `fill`, and an old spur dict without them loads None / False; colony `backfills` and `fill_wait` round trip.

2. **The next cell to pack and its shade.** Files: `modules/antfarm/colony.py`, `world.py`, tests in `tests/test_backfill.py`.
   - `fill_target()` and `fill_shade` as in Done when. The protected set is built per call from the nest lists (small); keep the call cheap, since `roles.decide` asks it per role pick.
   - Tests: the order is tip first, upper before floor; an ant on the target or past it gives the next safe cell or None (never a cell with an ant beyond it); an item on the cell skips it; a protected cell (monkeypatch a room's cells to include a spur cell) is never returned; with every cell solid the spur is removed and `backfills` is 1; `fill_wait > 0` gives None; `fill_shade` gives 0 in topsoil, 1 in dirt, 2 in clay, 1 with no soil neighbour.

3. **Diggers pack the spur.** Files: `modules/antfarm/roles.py`, `workers.py`, tests in `tests/test_backfill.py`, `tests/test_colony.py` and `tests/test_modules.py` (stat key sets).
   - `roles.decide` stimulus; `_start_dig` and `_run_dig` task `"pack"` as in Done when. Stat `backfills` in both stats branches of `Colony.stats` (the empty-nest one at 0).
   - Tests: a seeded colony with diggers, one idle done spur, `BACKFILL_P` 1.0 and `BACKFILL_GAP_S` 1.0 fills the whole spur within a bounded number of sim s (every spur cell SPOIL, spur gone from `nest.spurs`, `backfills` 1); every open cell that was reachable from the entrance before (flood fill over `world.open`) is still open and reachable, apart from the spur's own cells; no worker or item ends inside a solid cell; with `BACKFILL_P` 0.0 nothing changes over the same run; the filled cells are SPOIL with the layer's shade; a later `plan_spur` may run over the filled cells (diggable).

4. **Checks, docs.** No new code unless a check fails.
   - No live-save check: the block changes no food, growth or lifecycle rule (a few digger trips go to packing instead of resting). No `tools/perf.py` run: drawing is unchanged and the tick adds one small scan per 30 s check.
   - Screenshot (optional, within the one headless run of the budget, under 10 minutes): a copy of the live save in the scratchpad with run-time overrides (not committed) that dig one spur and fill half of it, `--persist --ticks 0 --camera 3,X,Y` into `.screenshots/phase-10-block-6/`. Skip it if the copy cannot reach a spur in that time and name it as a device check instead.
   - Decisions rows (the provisional numbers, build choices), status, owner review, Next steps; push `dev`; note the CI push run id in status.

## Live-save check

No: backfill changes no balance (food, growth, lifecycle).

## Time budget

About 30 minutes. At most one headless run on the Pi (the optional screenshot, under 10 minutes). No perf run, no new-world grow runs, no CI lifecycle run.

## Data model

- Spur dict (`Nest.spurs` items): adds `"used"`: float sim time or None, `"fill"`: bool. Saved inside the spur dict (the save copies the dict); defaults None / False on load.
- Colony: `backfills` int (saved, default 0, also a stat), `fill_wait` float (saved, default 0.0). Both in `state.NOT_COORD["colony"]`.
- World: `fill_shade(x, y)` method (or module function), derived, nothing saved.
- Config: `BACKFILL_IDLE_S`, `BACKFILL_P`, `BACKFILL_GAP_S`, `BACKFILL_STIM`.

## Effects on other areas

- Roles: diggers with no faces may pack a spur; the dig stimulus is 0.3 only while a cell is offered (about one cell per 45 s), so few workers move.
- Navigation: one SPOIL cell per fill rebuilds fields as a dig does; no worse than the plug.
- Spurs: `len(nest.spurs)` drops when a spur is filled, so `spur_due` may plan another (the nest keeps changing).
- Render: none (SPOIL already drawn, look F1). Director: no new event. Runner, autostart, other modules: none.
- Saves: additive keys; old saves load.

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the food, nurse, lifecycle, pantry, warm-room, exit, spur, hardness and keen rules of phase 9 and blocks 1 to 5 of phase 10 as they are.
- Deterministic by seed: every draw through the colony rng, only when an idle spur exists.
- Never fill a cell of the keep, shaft, plug, founding chamber, a room, an exit or another spur.

## Out of scope

- Block 7: the phase check on CI (three seeded worlds grown to 60 workers, screenshots and dug area per worker as artifacts; lifecycle and soak).
- Deploying to the live farm (after the review).

## Left out on purpose

- Backfilling unused rooms or galleries: removing a room shifts `nest.home`, exit, spur and pile indexes; worth its own block if the owner wants it.
- Carrying real grains from the mound to the fill: the plug's abstract fill is the approved pattern and works when no digging happens.
- Dropping fresh spoil into a spur instead of carrying it out: needs digging to be going on; possible later tweak.
- A camera event for backfill: quiet by design, one cell per 45 s.
- Hardness slowing the packing: packing loose spoil, not cutting soil.

## Decisions

- Owner, 2026-12-11 and 2026-12-22 (roadmap): old unused galleries slowly backfilled now and then, never a used path or the queen's or brood chambers; look F1 approved (`docs/design/phase-10.png`).
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): spurs only are backfilled; idle for 5 colony days (4320 sim s); a 5 percent chance per 30 s check; one cell every 45 sim s by a digger (stimulus 0.3), tip first; abstract spoil (as the storm plug) in the shade of the layer round it; a filled spur leaves the list so new ones can be cut.

## Next blocks

- Block 7: the phase check on CI: three seeded worlds grown to 60 workers, screenshots and dug area per worker as artifacts; lifecycle and soak. Then phase 10 is done and the phase merge waits for the owner.

## Next steps

No blocking findings (round 1; minor ones can wait). Next: block 7.

```
/clear
```
```
/model opus
```
```
/plan-next phase 10
```
```
pwsh scripts/run-block.ps1 -Phase "phase 10" -MaxBlocks 1 -OpusEffort medium
```
