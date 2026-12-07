# Phase 3 block 4: new chambers, brood sorted by stage, workers spread out

## Goal

Workers dig new chambers when the colony needs room. Each time the nest gets crowded, the colony picks a site for one new chamber at random from valid candidates (chain down from a chamber's far end, branch down from its near end, or extend sideways), with a random size and slant, so every nest grows its own shape. Diggers dig the planned tunnel and chamber cell by cell and carry the spoil out to the mound. Once a chamber is finished, nurses carry pupae there (eggs and larvae stay with the queen), workers come out of their cocoons there, and resting workers spread over all chambers.

## Done when

- The colony plans a new chamber only when the nest is open, no chamber is being dug, fewer than `ROOM_MAX` new chambers exist, and the room need passes `ROOM_FILL` of the room it has (see Numbers). One chamber at a time.
- A planned site never cuts stone, stays at least `ROOM_GAP` solid cells from every other open cell (apart from where its tunnel leaves its parent chamber), keeps `ROOM_EDGE` columns from the screen edges, its top at least `ROOM_TOP` rows below the surface, its cells above the clay, and its estimated walk from the entrance within `ROOM_PATH_MAX`. With the same seed the same sites come out; over seeds 1 to 10 at least two of the three kinds are chosen.
- The `dig` stimulus is the plug's solid share while the plug stands, `DIG_ROOM_STIM` while a planned chamber has cells left, else 0. Diggers dig the planned cells and carry each pellet out to the mound side, where it falls as a grain. When no cell is left the chamber counts as finished.
- `_start_dig` no longer sets a role itself (block 2 review note): with no face to dig, the digger rests and then re-picks through `pick_role`.
- Brood items belong to a pile (0 is the founding chamber, i is new chamber i). The queen lays in pile 0. Nurses carry pupae from pile 0 to the nearest finished chamber whose pile holds fewer than `PILE_CAP` items; eggs and larvae are never carried. A carried pupa keeps ageing and goes back to its pile if its carrier dies. Workers come out at their pupa's pile.
- A worker going home picks a finished chamber at random and rests and eats there. Food is still delivered to the founding chamber.
- With the nest at its largest (`ROOM_MAX` chambers), every finished chamber's floor is reachable in the nav fields from the entrance and from the founding chamber (`NAV_MAX_DIST` raised).
- A save taken mid-dig, with a pupa being carried and brood in two piles, resumes to the same state; phase 2 and phase 3 block 1 to 3 saves still load.
- Stats show `rooms`, `room_cells`, `room_need`, `room_work`, `room_fails`, `pupae_moved`.
- Screenshots: a nest with at least two new chambers, diggers at a face with spoil on the mound, a nurse carrying a pupa, pupae in a new chamber, by day and at night. With `--test-workers 50`, headless draw time per frame stays within 1.2 times this block's start, and `nav_ms` per stats interval while digging is measured (both written in status).

## Design reference

`docs/design/phase-3-block-4.html` (layouts A gallery and B chain on seed 42) and the owner's choice, mixed sites: prototype `docs/design/phase-3-block-4-sites.py`, rendered to `.screenshots/phase-3-block-4/demo-mixed.png` (seeds 42, 7, 19). Memory was 732 MB available, so screenshots were rendered headless with pygame, no Chromium. The prototype's candidate geometry (chain, branch, beside, the rounded chamber shape) is the starting point; its spacing check is loose and is replaced by the rules here.

## Numbers (planner values; block 5 tunes them)

| What | Value | Constant |
| --- | --- | --- |
| Room needed per born worker, per brood item, for the queen | 6, 2, 20 cells | `ROOM_ANT`, `ROOM_BROOD`, `ROOM_QUEEN` |
| Plan a chamber when need exceeds this share of the room | 0.8 | `ROOM_FILL` |
| How often the colony checks (sim s) | 30 | `ROOM_CHECK_S` |
| New chambers at most | 8 | `ROOM_MAX` |
| Chamber width, height (cells) | 18 to 28, 4 to 6 | `ROOM_W`, `ROOM_H` |
| Tunnel width; rows down; rows per sideways step | 4; 9 to 16; 2 to 4 | `TUNNEL_W`, `ROOM_DROP`, `ROOM_SLANT` |
| Sideways tunnel length (`beside`) | 6 to 12 | `ROOM_BESIDE` |
| Weights of `chain`, `branch`, `beside` | 1, 1, 1 | `ROOM_KINDS` (dict) |
| Candidates drawn per check | 12 | `ROOM_TRIES` |
| Solid cells kept between a new site and other open cells | 3 | `ROOM_GAP` |
| Columns kept from the screen edges | 3 | `ROOM_EDGE` |
| Chamber top below the surface at least | 12 rows | `ROOM_TOP` |
| Rows kept above the clay start (`CLAY_START * GRID_H - CLAY_WAVE`) | 2 | `ROOM_CLAY` |
| Estimated walk from the entrance to a far end at most | 140 cells | `ROOM_PATH_MAX` |
| Nav reach (was 96); fields kept (was 12) | 160; 24 | `NAV_MAX_DIST`, `NAV_CACHE` |
| Dig stimulus while a planned chamber has cells left | 0.6 | `DIG_ROOM_STIM` |
| Open faces a digger picks among | 3 | `DIG_FACES` |
| Brood items per pile before nurses use the next chamber | 12 | `PILE_CAP` |

The founding chamber has about 118 cells. Eight nanitics with 18 brood need 20 + 48 + 36 = 104 cells, over 0.8 x 118, so the first new chamber is planned soon after opening. At 80 workers and 30 brood the need is 560 cells, about 5 new chambers of about 110 cells. `NAV_CACHE` 24 fields is 24 x 192 KB, about 4.6 MB.

## Steps

1. **Room need and site planning.** New `modules/antfarm/rooms.py` (no pygame): `room_cells(nest)` (open cells of the founding chamber plus finished new chambers), `room_need(col)` (`ROOM_QUEEN + ROOM_ANT * born workers + ROOM_BROOD * len(brood)`), `candidates(world, nest, rng)` (up to `ROOM_TRIES`, kind drawn by `ROOM_KINDS` weights from a random parent among the founding chamber and finished chambers; geometry as the prototype: `chain` tunnels down from the parent's far end and the chamber runs back, `branch` tunnels down from the near end and the chamber runs either way, `beside` runs a level tunnel out of the far end and the chamber goes on that way), `valid(world, nest, site)` (every rule in Done when; the gap check skips open cells within `ROOM_GAP + TUNNEL_W` of the tunnel's first row, where it joins its parent; use a set of open cells in a bounding box, not the whole grid), `plan_room(world, nest, rng)` (a random valid candidate, or None). A site is `{"kind", "cells", "floor", "side", "near", "far", "floor_y", "path", "done": False}`; `path` is the parent's path plus tunnel rows plus width (the founding chamber's path is shaft rows plus `CHAMBER_W`). `Nest` gains `rooms` ([]) and `work` ([] of cells left to dig: the tunnel from its start outward, then the chamber by distance from the tunnel end). `Colony.room_check(dt)` (from `update`, every `ROOM_CHECK_S`): when open, `work` empty, fewer than `ROOM_MAX` rooms and need above `ROOM_FILL * room_cells`, plan; on None add 1 to `room_fails`, on a site append it to `rooms` and fill `work`. Config: the table's constants. Tests in new `tests/test_rooms.py` (plain worlds, no colony run): every rule on seeds 1 to 10 with up to `ROOM_MAX` rooms carved one after another; same seed, same sites; at least two kinds over seeds 1 to 10; a world with stone everywhere around gives None; need and the trigger at 0.79 and 0.81 of the room. Check: pyflakes on the files, `python3 -m pytest -q tests/test_rooms.py tests/test_nest.py`.
2. **Diggers dig the planned chamber.** `roles.decide`: `dig` is the plug's solid share while it is above 0, else `DIG_ROOM_STIM` when `nest.work` holds a diggable cell, else 0 (keep the `OPEN_AGE_D` worker rule for the plug). `workers.py` `_start_dig`: the plug cell first (as now), else a face: one of the first `DIG_FACES` diggable cells of `work` with an open side, at random; none: task `home` (rest with `_go_rest`, then `done`); remove the `a.role = "idle"` line. `_run_dig` for a work cell: walk the `("face", x, y)` field (`stand_cells`), dig for `DIG_CELL_S`, `nest.dug += 1`, carry the shade out: walk the `("drop", dx)` field to `col.drop_x(nest)` and `spawn_grain` there, as the queen does while digging (move the queen's drop field into a shared `Colony.drop_field(dx)`). A cell already open drops from `work`. When `work` has no diggable cell left, the room is `done` and `work` is cleared (`Colony.room_check` does this before planning). `NAV_MAX_DIST` 160, `NAV_CACHE` 24. Tests in `tests/test_rooms.py` (an opened colony from `test_opening.opened_colony`, workers set to `dig` and fed, a planned room): every work cell gets dug; grains come to rest outside `nest.keep` on the mound side; the room becomes done and `dig` drops to 0; no digger is left with role changed by `_start_dig`; the plug rule still opens the nest (`tests/test_opening.py`). Check: `python3 -m pytest -q tests/test_rooms.py tests/test_opening.py tests/test_roles.py tests/test_nav.py tests/test_spoil.py`.
3. **Brood piles and nurses carrying pupae.** Helpers in `colony.py`: `room_floor(i)` (0: `nest.floor`; i: `rooms[i-1]["floor"]`), `pile_anchor(i=0)` (founding: as now; a new room: its far-end floor cell), `pile_stand(i=0)`, nav keys `("pile", i)` (the queen uses pile 0). New brood keeps `"pile": 0`. Nurse task after `tend`: if a pupa sits in pile 0 and a finished room's pile holds fewer than `PILE_CAP`, take the oldest pupa (remove it from `brood`, put it in a new ant slot `held`, `carrying = "pupa"`, `brood_rev += 1`), walk `("pile", i)` for the nearest such room by `path`, then put it back in `brood` with `"pile": i`; add 1 to `pupae_moved`. A held pupa ages in `workers.update` and comes out only once put down. `Colony.kill` puts a held pupa back in `brood` with its old pile. `Colony.hatch` uses the pupa's pile stand cells. `brood.pile_layout` lays out each pile from its own anchor and side (same packing). Tests in new `tests/test_brood_rooms.py`: pupae move to the new room, eggs and larvae never; a full pile sends them to the next room; no move with no finished room; workers come out in the new room; a dead carrier's pupa returns; layout positions for two piles do not overlap. Check: `python3 -m pytest -q tests/test_brood_rooms.py tests/test_brood.py tests/test_nursing.py tests/test_claustral.py tests/test_death.py`.
4. **Workers spread over chambers.** New ant slot `room` (int, 0). Entering task `home` (`_go_rest`, eat), a worker picks a finished room at random (0 included) and walks `("room", i)` (that room's walkable floor cells); a room no longer finished or missing falls back to 0. Eating happens on arrival at any room floor. Forager deliveries and the queen keep the `("chamber",)` field. Tests in `tests/test_rooms.py`: with two finished rooms and 30 idle workers, both floors get resting workers (seeds 1 to 3); eating works in a new room; food deliveries still land in the founding chamber. Check: `python3 -m pytest -q tests/test_rooms.py tests/test_hunger.py tests/test_forage.py tests/test_midden.py`.
5. **Save, resume and stats.** `state.ANT_DEFAULTS` gains `held: None`, `room: 0`. `nest_to_dict` and `nest_from_dict` save `rooms` (cells and floor as lists of pairs, tuples in memory) and `work`; missing fields keep their defaults. Colony saves `room_fails`, `pupae_moved`, `room_acc` (read with `.get`). Brood items already carry `pile`. Stats in `Colony.stats` and `AntFarm.stats`: `rooms` (finished new chambers), `room_cells`, `room_need`, `room_work` (cells left), `room_fails`, `pupae_moved`; `diggers` already exists. `FORMAT` stays 1. Tests in `tests/test_state.py` and `tests/test_resume.py`: round trip mid-dig with a held pupa and brood in two piles; a block 3 save (new keys deleted) loads; the restored colony continues to the same counts as one that never stopped. Check: `python3 -m pytest -q tests/test_state.py tests/test_resume.py tests/test_savefile.py tests/test_recorder.py`.
6. **Draw the carried pupa; screenshots; timing.** `sprites.py`/`render.py`: a held pupa draws as the cocoon sprite at the light level, via `carry_pos` like a body (ahead of the head). Test in `tests/test_render.py`: a carried pupa draws ahead of the head, mirrored for W. Screenshots into `.screenshots/phase-3-block-4/`: seed 42, `--new-world`, `--brood-speed 50` starves before a chamber finishes, so use a scratch script (not committed) that patches `STARVE_D` and `ROOM_ANT` higher and runs headless to two finished rooms, and say so in status: `build-rooms.png` (whole nest), `build-dig.png` (diggers at a face, the mound), `build-carry.png` (a nurse with a pupa), `build-pupae.png` (pupae in a new chamber), `build-night.png`, with 4x `-zoom` crops; compare with `demo-mixed.png`. Draw time with `--test-workers 50`, headless, at this block's start and now, and `nav_ms` per stats interval during digging, in status. Check `free -m` first; no Chromium. Check: `python3 -m pytest -q tests/test_render.py tests/test_sprites.py tests/test_modules.py`.
7. **Docs.** `docs/decisions.md` (planner and owner rows are in; add what the build decides), `docs/status.md`, README (new chambers, brood by stage, spread resting, new stats), `docs/owner-todo.md` (watch a chamber dug and pupae carried at `--brood-speed 20` on the Pi screen, check how the nest shape reads at arm's length on a few seeds). Commit.

## Data model

Additive, save `FORMAT` stays 1.

- `Nest.rooms`: list of `{"kind": "chain"|"branch"|"beside", "cells": [(x, y)], "floor": [(x, y)], "side": 1|-1, "near": x, "far": x, "floor_y": y, "path": int, "done": bool}`; saved with pairs as lists.
- `Nest.work`: list of `(x, y)` cells left to dig for the room being dug ([] when none).
- Brood item `"pile"`: 0 founding chamber, i the room `rooms[i-1]` (already in the item, always 0 until now).
- `Ant` slots: `held` (a brood dict or None), `room` (int, 0). `Ant.carrying` gains `"pupa"`.
- Colony: `room_fails`, `pupae_moved` (ints), `room_acc` (float), saved and read with `.get`.

## Effects on other areas

- Runner: none. Other modules: none.
- Performance: more nav fields (24 kept, reach 160) and rebuilds while digging (every dig changes `world.version`). Measured in step 6; the limit is the 1.2 times draw time. The grid scale and redraw are unchanged (dug cells mark dirty as before).
- Memory: about 2.3 MB more for nav fields; rooms and work lists are small and bounded by `ROOM_MAX`.
- Saves grow by the room cell lists (at most about 8 x 200 pairs).
- The mound grows wider: `drop_x` already moves outward once `MOUND_MAX_H` is reached.

## Skills and rules the builder must keep

- CLAUDE.md: work on `dev`, plain commit messages without attribution, no em dashes, light checks only (named tests and pyflakes), long checks only through the test-runner when the owner names the time.
- Roadmap ground rules: no pygame in the simulation modules, BFS fields only (no per-ant A*), every choice per ant, colony choices through `decide()` and plain helpers, stats for tuning.
- Roles change only through `Colony.pick_role` (the block 2 review note).
- Old saves must load; new fields have defaults or `.get`.

## Out of scope

- A refuse chamber the cleaners may choose (the midden stays outside).
- Brood moved by time of day or temperature; nurses feeding per pile (feeding stays colony-wide).
- Chambers filled in or abandoned when the colony shrinks.
- Widening existing tunnels, a second entrance.
- Queen death, colony end, tuning to a stable colony (block 5).

## Left out on purpose

- Stigmergic face-by-face digging with no plan: hard to keep chambers wide and low and tunnels 4 cells wide; the random choice of planned sites gives the variety the owner asked for.
- Fixed layouts A and B: the owner asked for the ants to choose.
- Larvae in their own chamber: Lasius sorting by stage most visibly splits pupae from the rest; one move rule keeps the nurse task small.
- Eating only in the founding chamber: 80 workers would crowd one floor.

## Decisions

- New chamber sites: mixed. Each time the colony needs room it picks a valid site at random from chain, branch and beside candidates with random size and slant ("Can they choose? I don't want things to always look the same"; then "Yes, mixed"). Owner.
- Brood across chambers: sorted by stage, pupae carried to the nearest new chamber with room, eggs and larvae stay with the queen. Owner.
- Resting workers spread over all finished chambers; food still delivered to the founding chamber. Owner.
- Numbers in the table: planner values, block 5 tunes.

## Next blocks

- Block 5: fast-forward from a landed queen to a stable colony, tuning (hunger, food, room need), queen death and colony end, a new world on death, tests for each lifecycle step. Also: the founding brood pile (eggs and larvae, uncapped) stacks above the chamber ceiling into the soil once it grows past about 30 items (review round 1, finding 4).

## Next steps

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-3-block-4.md
```
