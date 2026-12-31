# Phase 18 block 1: old hollows

## Why

- Goal (roadmap phase 18): a new world gets 0 to 5 sealed holes in the soil. The colony does not know of them. A digger may break in by chance; ants then explore it, carry home what lies there and use the larger ones as a room.
- Evidence, how often: spread over the whole world (1200 columns, a nest covers 60 to 120), only 6 to 9 percent of worlds would ever get a break-in (three nests of 60 to 72 workers, 300 random worlds each). Placed within 100 to 140 columns of the queen's landing column and 30 to 70 or 75 rows deep, about 32 to 63 percent do, counted with the real distance between landing and entrance (4 to 145 columns in 12 seeds). This compares placements with finished nests, so it is an estimate.
- Evidence, not planned around: every digging rule keeps `ROOM_GAP` (3 cells) from open cells it does not own. A hollow made of open cells would never be hit. So a sealed hollow is a material of its own that counts as soil for everything except drawing.
- Evidence, use: in a prototype on two grown nests, caves of 301 and 376 cells and a burrow of 244 were registered as rooms with `RM.grow_finish`. Within 6 to 13 sim minutes 8 to 10 ants rested in each at once, and 139 to 200 of 200 trial rooms could start from them. A cave that touched the nest only at a corner was never entered: a break-in needs a shared side.
- Alternative: place the hollows once the nest is planned, for an exact chance. Rejected: they would appear in the soil while the owner watches.
- Risk: a room that grows beside an opened hollow would stop as a stub (the gap rule). Step 2 lifts the gap for opened hollows only.

## Goal

New worlds hold sealed hollows, drawn dusty and darker than the nest. Some colonies break into one, explore it, empty it and live in it. Others never find one.

## Done when

- Every new world has 0 to 5 hollows by the rules of step 1, the same for the same seed. Loaded farms get none; old saves load.
- No plan looks at a sealed hollow. The break-in opens it whole, ants reach every part, explorers come, seeds end in the store and a husk on the midden.
- A burrow or cave becomes a room that is rested in and dug on from; a root channel stays a nook.
- `python3 main.py --hollow` shows a break-in within a minute on a farm with an open nest and one finished room.
- CI is green on `dev` (known fails in `docs/status.md` aside). The review reads the `nests` and `lifecycle` runs of step 7.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tools tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Shapes, places, save.** New `modules/antfarm/hollows.py` (no pygame), `world.py`, `config.py`, new `tests/test_hollows.py`.
   - `world.HOLLOW = 9` (8 is `edges.LINE`), in `DIGGABLE`, never in `VARIANTS`. `open` stays 0 for it.
   - `shape`, `fits`, `place` from `docs/design/phase-18-block-1-sheet.py`, constants into `config.py`. `shape` returns `(tube cells, chamber cells)`: a root channel is all tube, a cave all chamber.
   - `place(world, x0)` draws from `random.Random(world.seed ^ HOLLOW_MIX)`, sets the cells to `HOLLOW` and fills `world.hollows` (see Data model). Finds: a burrow has seeds with chance 0.7, else a husk with 0.5; a cave a husk with 0.5, else seeds with 0.3; a root channel nothing. They lie on floor cells of the chamber, in different columns.
   - `World.hollows` is `[]` in `__init__` and in `from_state` without the key; `to_state` writes it. `World.hollow_open`: set of the cells of opened hollows, made in `_derive` and at a break-in, not saved.
   - Nothing calls `place` yet.
   - Tests: 40 seeds keep count, depth, clay row, stones, edges and gap; every hollow is one piece by its sides; same seed, same result; round trip; an old world dict without the key.
2. **The break-in in the world.** `world.py`, `burrow.py`, `rooms.py`, `tools/nests.py`, `tests/test_hollows.py`.
   - `World.dig`: after a dig, a `HOLLOW` cell on one of the four sides opens that whole hollow (`TUNNEL`, `open` True, `by` the dug cell) and appends its index to `world.breaches`. Digging a `HOLLOW` cell itself does the same and returns None.
   - `burrow._cover` refuses a line that covers or touches a `HOLLOW` cell, so the beetle never breaks in (its burrow falls in and would seal the hollow again).
   - `rooms.grow_ok`: cells in `world.hollow_open` do not count for the gap. `valid`, climbs and spurs keep theirs.
   - `tools/nests.py`: colour table for 10 materials, rooms of shape "hollow" left out of `fill` and `heights`, `hollows` and `hollows_open` in the metrics and the printed line.
   - Tests: a tunnel dug at a hollow by hand (side opens, corner does not); all its cells reachable from the tunnel with `Nav`; a plan with and without a sealed hollow gives the same room for the same rng; a growing room goes on beside an opened one; the beetle's line.
3. **Drawing, and into new worlds.** `edges.py`, `palette.py`, `render.py`, `__init__.py`, new `tests/test_hollow_look.py`.
   - Look A of the demo (`docs/design/phase-18-block-1.png`): `palette.WORLD["hollow"]` `#8f7459`, `["hollow_edge"]` `#795d44`. Once open it has the nest's colours by itself.
   - `edges.build`: `HOLLOW` counts as open; its wall line gets the value `HLINE = 10`. `_solid` leaves both out, `_RANK` and the colour table get 11 rows. The root sprites are cut out over `HOLLOW` as over `TUNNEL`.
   - Seeds and husk of `world.hollows` are drawn with the bank's food and refuse sprites, sealed or open, only near the view, as the foods are.
   - `new_world` calls `HO.place(world, colony.queen.lx)` right after the colony is made, if `C.HOLLOWS_ON` (True). Add an autouse fixture `hollows_off` to `tests/conftest.py` beside `traits_off`: pinned tests keep their worlds.
   - Tests: pixels of a sealed and an opened hollow, the find in both, only the tiles around it are built again, a world without hollows gives the same picture as before.
4. **Exploring and the finds.** `hollows.py`, `colony.py`, `workers.py`, `captions.py`, `config.py`, `tests/test_hollows.py`.
   - `HO.step(col, dt)` after `BR.step`. For each new breach: event `"hollow"` at the opening, `CAM_EVENTS["hollow"]` (11.0, 120.0, 3); a spur being dug that holds `by` gets `hollow: True`, and `fill_check` never packs it; the husk becomes refuse (`col.add_refuse("husk", x, y, False)`), so cleaners fetch it; explorers are called.
   - Explorers: the `HOLLOW_EXPLORERS` nearest workers below ground that `intruder._may_carry` allows, with role dig added (a parameter of it, the beetle's call as today). Task `explore`, run from `WK.update` beside `rescue`: by one nav field to the hollow's walkable cells, then `walk_to` a random cell in it, look around for `HOLLOW_LOOK_S`, the next cell, until `HOLLOW_EXPLORE_S` is over, then `done`.
   - An explorer within 1 cell of a seed takes it (out of the record, `col.version` up): `carrying` "seed", role "forage", `go_home`. The normal way to the store does the rest.
   - While an opened hollow holds seeds and nobody explores, one more ant is called every `HOLLOW_AGAIN_S`, not in a storm plug or alarm.
   - Caption "exploring an old hollow". Draws from `col.rng` only after a break-in.
   - Tests: who is called; an explorer sees more than one place; every seed ends in the store (`food_in`), the husk on the midden; an alarm in the middle; a save in the middle; captions.
5. **As a room.** `hollows.py`, `colony.py`, `tests/test_hollows.py`.
   - `HO.adopt(col)` in `room_check`, before the return for work in progress, and only when every entry of `nest.rooms` is done (`rooms.growing` reads the last one). An opened burrow or cave not adopted yet: its cells minus those of other rooms, exits and spurs, the largest piece. At least `HOLLOW_ROOM_CELLS` cells and `HOLLOW_ROOM_COLS` floor columns, else it is marked and left alone.
   - The site is as in the prototype: kind and shape "hollow", `tunnel` the tube cells (first in `cells`), without a tube the cell nearest `by` first, `seed` the middle, `half`, `target` its size, `path` that of the nearest done room (founding chamber included) plus the width. `RM.grow_finish` fills in the rest.
   - Hollows do not count towards `ROOM_MAX` (in `room_check` and `spur_due`). They do count as room cells, so the colony digs a little less.
   - Everything else follows from the list of rooms: resting, pupae, a room for an extra queen, new tunnels from it, a flood. The founding queen stays with her halls (`home_check` asks for shape "hall").
   - Tests: ants rest in it and pupae may lie there; a child room is valid; adopted late while a room grows, and no index moves; a cut up or small remainder; an extra queen in it with brood (heap on its floor, stump included); the room list in a save.
6. **Flag, stats, tool, docs.** `main.py`, `__init__.py`, `colony.py`, `hollows.py`, `tests/test_colony.py`, new `tools/hollows.py`, README.
   - `--hollow` (`settings["hollow"]`, `HO.demo(col)` at both places where `--flood` is read): once the nest is open and has a finished room, one burrow with seeds is placed beside it with a wall of one or two cells (search as in `fits`, at most `HOLLOW_TRIES` tries a sim second, no other open cell nearer than the gap), and 10 sim s later the wall is dug through with `world.dig`. Once per start.
   - Stats `hollows`, `hollows_open`, `hollow_rooms`, `hollow_in` (ants exploring), also in the module's list.
   - `tools/hollows.py SAVE [--json PATH]`, after `tools/floods.py` and with its way to load (never writes the save): one demo break-in, 15 sim minutes, prints the time to the break-in, explorers, seeds stored, most ants resting in it, deaths by cause before and after, tick mean and worst.
   - Tests: the flag, the stats keys, the tool on the test save for a few ticks.
7. **Check, push.** `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - One run of `tools/hollows.py` on a scratch copy of `/home/pi/farm-data/antfarm/save.json`, in the background with its output in a file. No death may come from the hollow; the opening tick is named.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, here and on the parent of step 1 (a `git worktree` in the scratch folder, removed afterwards), one after the other. Within 10 percent, or explained.
   - Two screenshots into `.screenshots/phase-18-block-1/`: a new world with a sealed hollow, the demo one after the break-in.
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/hollow && python3 main.py --persist --hollow --data-dir /tmp/hollow`, and a new world: `python3 main.py --new-world --data-dir /tmp/hollow-new`.
   - Push `dev`, wait once for the CI push run, then start `gh workflow run checks.yml --ref dev -f ref=dev -f job=nests` and the same with `-f job=lifecycle`; write both run ids in status.md and do not wait. The review reads them: which of the worlds broke in, and that only the known fails ("levels off", world 2 under 60 workers) are left. Three worlds may all miss or all hit; that is chance, never a reason to pin another seed.

## Time budget

One headless run on the Pi (`tools/hollows.py`, estimated under 5 minutes, stop it at 15) and two short perf runs. The CI runs of step 7 are read by the review.

## Data model

Save format 1, additive:

| Where | Key | Default | Meaning |
| --- | --- | --- | --- |
| world | `hollows` | `[]` | list of `{"kind": "root", "burrow" or "cave", "cells": [[x, y]], "tunnel": int, "seeds": [[x, y]], "husk": [x, y] or None, "open": bool, "by": [x, y] or None, "room": bool}`; the tube's cells come first, `tunnel` counts them; `room` True once adopted or left alone |
| world | cell value 9 | none | a sealed hollow |
| nest room | `kind`, `shape` "hollow" | none | an adopted hollow, else as a grown room |
| nest spur | `hollow` | missing | it leads to a hollow and is never packed |

Code from before this block cannot draw a world with cell value 9 (index error in the colour table). The live farm's present world gets none, so a rollback is safe there until its next new world.

All numbers provisional (overnight):

| Constant | Value |
| --- | --- |
| `HOLLOW_N`, `HOLLOW_KINDS` | (0, 5), the three kinds equally often |
| `HOLLOW_NEAR`, `HOLLOW_DEPTH` | 120 columns from the landing column, (30, 70) rows under the surface for the middle; no cell above 30 |
| `HOLLOW_GAP`, `HOLLOW_TRIES` | 12, 40 |
| `HOLLOW_SEEDS` | (2, 4) |
| `HOLLOW_EXPLORERS`, `HOLLOW_EXPLORE_S`, `HOLLOW_LOOK_S` | 4, (40, 80), (1.5, 5.0) |
| `HOLLOW_AGAIN_S` | 60 |
| `HOLLOW_ROOM_CELLS`, `HOLLOW_ROOM_COLS` | 90, 14 |

## Effects on other areas

- Runner and autostart: none, but `main.py` gets `--hollow`.
- The live farm: nothing now. When its colony ends, the next one is a new world and has hollows.
- Seeded runs with `--new-world` (soak, lifecycle, nests) change a little from the first break-in on.
- Balance: at most 4 seeds of 0.02 food each per hollow (the store holds 3.0), and up to about 380 room cells that need no digging.
- Performance: a break-in sets up to about 380 cells in one tick and rebuilds the tiles around it, once per hollow. Nothing per tick otherwise.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. `hollows.py` has no pygame; placing never draws from `col.rng`. The farm's data never goes to GitHub. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- The burrower and its tunnel (block 2).
- The two known CI fails (owner decisions).

## Left out on purpose

- Hollows for the farm that runs now: owner, 2026-12-30.
- Hollows far from the nest: no colony would ever reach them.
- Animals living in a hollow: the burrower comes in block 2, a threat inside would be a block of its own.
- Diggers drawn to a hollow by sound or smell: the owner wants chance.
- Packing root channels again: they are part of the find.
- A new room colour or a sign for a hollow in use: it reads as nest from the break-in on.

## Decisions

Owner (2026-12-30): old hollows and a burrower; new worlds only, the live farm gets none.

Provisional (overnight), in `docs/owner-review.md`:

- Look A: sealed hollows can be seen from the start, dusty and darker than the nest (demo `docs/design/phase-18-block-1.png`).
- Near the queen's landing place, so that roughly half of the worlds get a break-in.
- Burrows and caves become rooms by themselves, root channels do not; the founding queen does not move in.
- Finds are a few seeds or an old husk, seeds go to the store.
- The beetle never breaks into a hollow.
- Review round 1: the nests fail on world 3 does not block this block (hollows off runs the same).

## Next blocks

- Block 2, a burrower: now and then an earthworm or mole cricket digs through the soil and leaves a tunnel that slowly falls in, or that the ants take over when it crosses the nest. Never through the queen's room. It ends phase 18.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/fix docs/plans/phase-18-block-1-review.md
```

Or in the terminal (fix and next review):

```
pwsh scripts/run-block.ps1 -Phase "phase 18" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 18" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-18.log 2>&1 &
```
