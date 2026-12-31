# Phase 14 fix 2: entrances that open

## Why

- Goal (owner, 2026-12-30): no more climbs abandoned halfway; the live nest gets its extra entrances; mouths look dug and crumbled, not stamped.
- Evidence, copy of the live save (2026-12-31 00:35, 76 workers, 7 rooms, `exit_at` 58, 78, 88): 0 exits, three dead-end climbs of 44, 140 and 24 cells ("entrance", "long", "room"). All three tries are used up.
- Why climbs fail there, 2000 draws each:

| Nest | Counts as the room's own | Climbs that open | A plan of 40 tries succeeds |
| --- | --- | --- | --- |
| as it is | room cells only (today) | 0 | 0 percent |
| as it is | with its loose edge cells | 122 | 72 percent |
| dead-end climbs packed | room cells only | 9 | 15 percent |
| dead-end climbs packed | with its loose edge cells | 251 | 87 percent |

  The success column leaves out climbs that would come out under food, refuse or a grain. Loose edge cells are open cells at a room's edge that are in no room's list. `_climb_room` takes them for another room and stops most climbs in the first rows. So planning only climbs that open is not enough on its own: this nest would still never get an entrance.
- Packing: the existing `pack` task closed the 44-cell climb completely in a trial (412 sim s with `BACKFILL_GAP_S` cut to 3). It needs no new digging code.
- Research (roadmap: check before planning): two more searches found no source on how *Lasius niger* opens an extra entrance from inside. Digging up from a gallery stays our assumption.
- Alternative: steer climbs toward the surface. Rejected: the blind walk opens often enough once the edge cells are fixed.
- Risks: more open entrances mean more rain plugging; a wide mouth could leave an ant above the plug (step 3); more rng draws shift seeded tests (fix the cause, never pin another seed).

## Demo

`docs/design/phase-14-fix-2.png`, made by `docs/design/phase-14-fix-2-sheet.py`: A today's clean slot, B crumbled mouth 6 to 12 wide, C crater 15 to 20 wide. **B is built** (provisional, overnight). `mouth` and `LOOKS` in that script are the prototype. Spoil there is placed by hand.

## Goal

Every extra entrance that is started reaches the surface, old dead-end climbs are packed with spoil, and each mouth has its own uneven, crumbled shape.

## Done when

- `plan_climb` only returns climbs that reach the surface. A failed plan uses up no try, digs nothing and is tried again `EXIT_RETRY_S` later.
- Dead-end climbs of old saves do not count as tries and are packed like other unused spurs.
- New mouths are at most `MOUTH_W_MAX` wide at the ground, wider there than at the throat, with one lip higher than the other; 20 seeds do not give the same shape.
- A storm plugs the throat of a new mouth, nobody is left above the plug, and it is dug open again.
- Spoil goes to the founding mound until the climb breaks through, then round the new hole.
- Live-save run: at least one exit planned and dug open, `mouth_n` median 5 or less over the last 600 sim s, no extra hunger deaths.
- CI push run green; nests job dispatched.

## Steps

One commit each. Check per step: `python3 -m pyflakes` on the changed files and `timeout 300 python3 -m pytest -q` on the test files named (two files can run at the same time, as two commands).

### 1. Only climbs that open

Files: `modules/antfarm/rooms.py`, `colony.py`, `state.py`, `config.py`, `tests/test_exits.py`.

- `room_own(world, nest, i)` in `rooms.py`: the cells of room i plus open cells joined to them through at most `ROOM_FRINGE` 3 steps (4 neighbours) that are not in the founding chamber or shaft, another room, a spur or an exit. `_climb` takes this set as `parent` instead of `room["cells"]`. Work it out once per room per plan, not per try.
- `plan_climb`: a climb whose `why` is not `open` is drawn again, up to `EXIT_TRIES`. Returns `{"cells", "room"}` or None.
- `climb_start`: always an exit; the branch that adds a dead-end spur goes.
- `climbs_tried()` becomes `len(nest.exits)`, so worlds that spent their tries on dead ends get them back with no migration.
- `Colony.exit_wait` (sim s): set to `EXIT_RETRY_S` when a plan fails (`exit_fails` still counts it), lowered by `ROOM_CHECK_S` per room check. `exit_due` is False while it runs, so spurs are still dug in the meantime.
- Remove what nothing uses any more: `CLIMB_ROWS_MIN` and the cut back to `CLIMB_ROOF` in `climb` (`CLIMB_ROOF` itself stays for the near-surface check).
- Tests: a room with loose edge cells opens, and does not without `room_own`; cells of a neighbouring room never count as own; under a stone lid nothing is dug, `exit_fails` goes up, nothing is planned before `EXIT_RETRY_S` and a plan works once the lid is gone; a nest with three old dead-end climbs is due again; `exit_wait` survives a save. Replaces `test_diggers_dig_a_dead_end` and the dead-end roof assertions.

### 2. Old dead-end climbs are packed

Files: `modules/antfarm/colony.py`, `tests/test_backfill.py`.

- `fill_check`: drop the `climb` exception, so they follow the same idle time, chance and one-at-a-time rule. `spur_due` still leaves them out of `SPUR_MAX`.
- Tests: an idle 4-wide climb spur is packed from its top down to the room and removed from `nest.spurs`; room, exit and other spur cells it shares stay open; no worker ends inside solid soil.

### 3. Crumbled mouths

Files: `modules/antfarm/mouths.py`, `rooms.py`, `state.py`, `shelter.py`, `config.py`, `tests/test_mouths.py`, `tests/test_exits.py`.

- `mouths.open_mouth(world, nest, cells, rng)`: from an open climb, the exit record with a funnel, following `mouth` in the sheet script. The throat is the climb row `MOUTH_DEPTH` rows under the lowest ground beside it. Above it one side is steep, the other shallow (which side by chance), and no row gets wider than `MOUTH_W_MAX`. Funnel cells are at or under the old ground, diggable and not stone.
  - `cells`: the climb first (bottom row first), then the funnel cells, so the climb breaks through before the mouth is widened.
  - `plug`: the climb's cells in the throat row and the `PLUG_ROWS - 1` rows under it.
  - `x0`, `x1`: the outer columns of the plug and of every cell less than `PLUG_ROWS` rows under the ground. `keep`: these plus `EXIT_KEEP`.
  - `lip`: (left, right) rows, `MOUTH_LIP_LOW` on the shallow side, a draw from `MOUTH_LIP_HIGH` on the steep side.
- `plan_climb` returns this record. Draw again when the final keep is within `EXIT_GAP` of another, when `_clear_of_things` fails, or when a funnel cell fails `_climb_room`.
- `record` stays as it is for `on_load` repairs.
- `shelter.everyone_in`: also False while an ant stands in a cell of an open exit above that exit's highest plug row. In old records nothing lies above the plug, so they behave as today.
- `state.py`: `lip` back to a tuple on load.
- Tests: over 20 seeds the width at the ground is over `TUNNEL_W` and at most `MOUTH_W_MAX`, several different shapes, all funnel cells joined, none on stone or above the ground; a mouth on a slope; `straight` still judges the climb; storm plug and unplug on a new mouth; an ant in the funnel holds the plug back until it is inside; round trip with `lip`, and an old exit without it loads.

### 4. Spoil round the new hole

Files: `modules/antfarm/mouths.py`, `colony.py`, `workers.py`, `config.py`, `tests/test_spoil.py`, `tests/test_exits.py`.

- `mouths.broken(world, nest, e)`: True when a cell of e at the old ground row is open. In `_run_dig`, spoil of an exit goes to `drop_x` (the founding mound) until then and to `exit_drop_x` after.
- `cone(d, h=EXIT_MOUND_H)`; `exit_drop_x` and `level` use the lip height of the side they are on (`EXIT_MOUND_H` without `lip`).
- `exit_drop_x`: the side is drawn with the lips as weights. With chance `LOOSE_P` the pellet goes `LOOSE_DIST` columns past the keep instead, so single pellets lie further out. The keep and neighbour rules stay.
- Tests: before the breakthrough no spoil lands beside the planned exit; after it, over 300 drops, the high side ends higher and neither side passes its lip near the keep; some loose pellets; no pellet in any keep; an exit without `lip` acts as today.

### 5. Live-save run, push, docs

- Copy `/home/pi/farm-data/antfarm/save.json` to `<scratch>/antfarm/save.json` and run once: `SDL_VIDEODRIVER=dummy python3 main.py --persist --ticks 26000 --speed 1000 --data-dir <scratch>` (limit 15 minutes). Never write to `/home/pi/farm-data`.
- Record: exits (rows, mouth width, lips, when planned and opened), `exit_fails`, dead-end climbs left and cells packed, `mouth_n`, workers, hunger deaths, `food_in_d`, `food_use_d`, and the longest single `plan_climb` call in ms. Packing is slow (45 sim s a cell, 206 cells), so the climbs are not expected to be gone in this run.
- If no exit opened, report `exit_fails` and the reasons; do not run again.
- Screenshot of the new mouth at zoom 4 into `.screenshots/phase-14-fix-2/`.
- Push `dev`, wait once for the CI push run, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=nests` and write its run id in `docs/status.md`. The review judges it.
- Docs: a decisions row, status, roadmap line "fix 2 built", device check in `docs/owner-todo.md` (replace the phase 11 block 9 line about dead-end side tunnels that stay).

## Time budget

One headless run on the Pi, under 15 minutes. No `tools/perf.py`: drawing is unchanged, and planning runs at most once per 600 sim s after a failure (about 3 ms a try, so up to about 120 ms for a failed plan). No grow runs on the Pi, the CI nests job grows three worlds. No lifecycle run: food, growth and laying rules do not change.

## Data model

Save format 1, additive:

- Exit dict: new optional `lip` (left, right). `plug` is the throat in new exits; existing exits keep their records.
- Colony: `exit_wait`, default 0.0.
- Spurs: `climb` and `why` are no longer written, still read.

Config: `ROOM_FRINGE` 3, `EXIT_RETRY_S` 600.0, `MOUTH_DEPTH` (3, 4), `MOUTH_STEEP` 0.35, `MOUTH_SHALLOW` (0.6, 1.5) sideways cells per row, `MOUTH_W_MAX` 12, `MOUTH_LIP_HIGH` (2, 3), `MOUTH_LIP_LOW` 1, `LOOSE_P` 0.15, `LOOSE_DIST` (5, 12). Removed: `CLIMB_ROWS_MIN`.

`MOUTH_LIP_LOW` must not be 0: `exit_drop_x` would walk to the world's edge looking for a free column.

## Effects on other areas

- Rain: the plug still takes about 4 cells, now at the throat; the funnel above stays open.
- Food, plants, foraging: they read `keep`, which is up to 8 columns wider.
- `tools/nests.py`: `climb_ends` and `why` stay 0 and empty in new worlds; no change needed.
- Live farm: gets its entrances and packing once the owner updates it. The build does not update it.
- Runner, other modules, autostart: none.

## Skills and rules

CLAUDE.md Workflow and Checks. `nest.ground` is the old ground, `world.surface` includes spoil: mouth code uses `nest.ground`. No attribution in commits, no em dashes, never push `main`.

## Out of scope

- The founding entrance and its mound.
- How many entrances a world gets and when (`exit_at`, `EXIT_MAX`).
- Why growing rooms leave loose edge cells: harmless elsewhere, and old saves have them anyway.

## Left out on purpose

- Reshaping exits that are already open: the live farm has none.
- Packing dead-end climbs faster than other spurs: slow filling is what the owner sees elsewhere.
- Keeping mouths clear of shrubs: a hole at a stem looks natural.
- Closing a half-dug mouth in a storm: as today, a short window.

## Decisions

Owner (2026-12-30): dig only climbs whose route reaches the surface; a failed route costs no try and is tried again; pack old dead-end climbs; new tries for worlds that used theirs up; dug from inside, first pellets round the new hole; irregular mouths that still take the rain plug.

Provisional (overnight), in `docs/owner-review.md`:

- Mouth look B.
- Loose edge cells count as part of their room.
- A failed plan waits 600 sim s.
- Soil from before the breakthrough goes to the founding mound.

## Next blocks

Phase 16 block 1 (spider body and gait, moving demo first), then phase 15. See `docs/roadmap.md`.

## Next steps

No blocking findings. Next is phase 16 block 1 (spider body and gait, moving demo first).

```
/clear
```
```
/model opus
```
```
/plan-next phase 16
```

Or plan, build, review and fix in one run, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 16" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 16" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-16.log 2>&1 &
```
