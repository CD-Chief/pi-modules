# Phase 17 block 2: controlled flooding

## Why

- Goal (roadmap phase 17): after a long heavy rain water stands in the lowest room for a few hours. The ants leave it, carry any brood up, and move back in later. Nobody drowns.
- Evidence, rooms: in copies of four farm saves (61 to 95 workers) the lowest room is a dead end that can fill without touching another room. At 10 percent of all room cells it holds about 8 rows in the big halls (live save: 168 of 373 cells at 8 rows), 2 to 3 rows in the flat rooms of older nests.
- Evidence, brood: in all four saves the lowest room held no brood. The brood is carried only when the queen's room is the lowest, or pupae lie there. In the other floods only the resting ants leave (19 ants in the live save).
- Evidence, leaving: prototype on a save copy with 95 workers, the queen and 19 brood put in the lowest room, 8 carriers, the room taken off the list of rooms: queen in the next room after 17 s, last brood out after 23 s, room empty after 26 s, no deaths. So water that rises a row in 90 s catches nobody.
- Evidence, rain: the live weather almost never counts as a storm (1 of 6800 stats rows at rain 0.7 or more), but it rains long at 0.3. So "long heavy rain" is an amount, not a strength: the equivalent of 60 minutes of full rain. In the live rain of the last 5 days that came three times; the simulated weather gives it about 0.75 times a colony year.
- Alternative: water as a cell material. Rejected: it touches the save, nav, digging and spoil. The water is a set of cells beside the world, as the puddles are.
- Risk: code that still sends ants to the closed room. One place (`Colony.finished`) lists the rooms for nearly all of it; a check once a sim second calls out who is left.

## Goal

At most once a colony year, in a long rain, water gathers in the lowest room of a colony with 50 or more workers, rises row by row, stands, and soaks away in about 2 hours.

## Done when

- A flood starts only under the rules in step 2, fills at most `FLOOD_SHARE` of the room cells, touches no other room and cuts no way to one.
- The queen, all brood and the resting ants leave the room; the water waits for the queen and the brood. No ant, queen or brood item is lost to it.
- Afterwards the room is used again. A save in the middle of a flood loads and goes on; old saves load.
- `python3 main.py --flood` shows one at once on a farm of 20 or more workers.
- The live-save check (step 7) shows no death by the flood. CI is green on `dev` (known fails in `docs/status.md` aside). The lifecycle run with floods survives; the review judges it.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tools tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Two leftovers of block 1** (its review, round 1). `render.py`, `tests/test_water_look.py`, `tests/test_water.py`.
   - With `sky.water` no sway frames are made, so `--water` shows the dew in wind too.
   - Tests: a whole trip with a drink ends as one without; `shelter._recruit` ends a drink.
2. **When and where.** New `modules/antfarm/flood.py` (no pygame, no draw from `col.rng`), `config.py`, `colony.py`, new `tests/test_flood.py`.
   - `init(col)` beside `WA.init` (also in `state.colony_from_dict`): `flood` None, `flood_soak` 0.0, `flood_try` 0.0, `flood_year` 0, `floods` 0, `flood_carried` 0, `flood_cells` frozenset(), `flood_rev` 0, `flood_demo` False, `flood_acc` 0.0.
   - `soak(col, dt)`: `flood_soak` grows by `rain * dt` from rain `SHELTER_RAIN` up, else falls by `FLOOD_DRY * dt`; kept between 0 and `FLOOD_RAIN_S`.
   - `allowed(col)`: nest open, colony not ended, not winter, no flood, no beetle (`intruder`) and no burrow, `nest.home_to` None, no queen on her way in (`QN.coming`, phase "enter"), at least `FLOOD_WORKERS` born workers, `flood_soak` full while it still rains, `flood_year` not this year (`SE.at(col.t)[2]`).
   - `lowest(col)`: the finished room with the deepest floor cell, leaving out the pantry and the rooms of extra queens (`QN.rooms_taken`). Never the founding chamber. None unless two other rooms stay dry, the founding chamber counted and the pantry not.
   - `basin(world, src, row)` and `levels(col, room)`: as in `docs/design/phase-17-block-2-sheet.py`, with three more rules: rooms not finished count as other rooms; the count ends at `FLOOD_SHARE` of the open cells of the finished rooms and the founding chamber; the highest level must leave every other finished room reachable from the shaft without a wet cell (one search over open cells; drop a level until it holds). Fewer than `FLOOD_MIN_ROWS` levels: no flood.
   - The start is tried once in `FLOOD_TRY_S`.
   - Tests on hand made nests: each condition alone stops it; share, touching rooms, a dip in a passage that would be cut; pantry and extra queen's room left out; the soak counter; no `col.rng` draw.
3. **The course of a flood.** `flood.py`, `colony.py`, `state.py`, `tests/test_flood.py`.
   - `step(col, dt)` after `WA.step`; the work once a sim second. `flood` is a dict, see Data model.
   - "rise": level 1 at once, then one row every `FLOOD_ROW_S`. Above level `FLOOD_WET` only while the room holds no brood (`B.pile_of`), it is not the home of a living queen, and she stands outside `basin` of the next level. Blocked for `FLOOD_WAIT_S`: "drain". Rain below `SHELTER_END_RAIN`, or the last level reached: "stand".
   - "stand": at least `FLOOD_STAND_S[0]`, then until the rain ends, at most `FLOOD_STAND_S[1]`. Then "drain": from the level reached to 0 in `FLOOD_SOAK_S`, in even steps. At 0 `flood` is None.
   - `flood_cells` is made again when the level or `world.version` changed. If the new set touches another room or holds more than `FLOOD_SHARE` (something was dug), one level less and "drain". `flood_rev` and `refuse_rev` go up when the set changes. `version` too.
   - Start: `flood_year`, `floods`, event `"flood"` at the middle of the room.
   - Save: `flood` (without cells), `flood_year`, `floods`, `flood_carried`. On load the cells are made again on the first step; a room that no longer exists or is not finished ends the flood.
   - Tests: the whole course with rain that ends early, late, and never; waiting for the queen and brood, and giving up; digging into the water; round trip in each state; an old save without the keys.
4. **Everyone out.** `colony.py`, `workers.py`, `winged.py`, `intruder.py`, `roles.py`, `flood.py`, `captions.py`, `tests/test_flood.py`.
   - `Colony.finished()` leaves out the flooded room, which closes it for resting, pupae, warmth, the queen's moves, new queens, winged ants and the beetle's refuge. `Colony.summary` and `room_stats` count it as before.
   - At the start and once a sim second: workers in task home, settle or rest whose `room` is the flooded one, or who stand on a wet cell in one of these tasks, `WK.go_home`. Winged ants with that room get a new one from `WG.pick_room`.
   - The refuge `to`: the queen's pile, or when that is the flooded room the deepest finished dry room that is not the pantry or an extra queen's, else 0. When the flooded room is home and the queen lives, set `nest.home_to = to` (again if she gave up), and end her rest, so she leaves at once.
   - Brood: move `_call_carriers`'s work into `IN.call(col, piles, to, most)`, used by the beetle as today and by the flood with `[room]` and `FLOOD_CARRIERS`. `IN.run_rescue` also takes brood from the flooded pile and then counts `flood_carried`, not `rescued`. Ants already carrying brood to the flooded room (`task == "move"`) get `to` as their target.
   - `WK._take_brood` and `_take_pupa` do nothing while the flooded room is still home (same place as `_beetle`).
   - `roles.refuse_inside` leaves out refuse on wet cells. `room_check` finishes what is being dug but plans no room, exit or spur during a flood.
   - Captions: "carrying the brood up" for rescue and move with brood during a flood; the beetle's words come first.
   - Afterwards nothing special: the room is listed again, and `home_check` moves the queen back by its own rule.
   - Tests: queen, brood and resting ants out before level `FLOOD_WET` + 1; carriers in flight; no new task leads into the room; the beetle tests stay green; the room is used again; captions.
5. **Drawing.** `render.py`, new `tests/test_flood_look.py`.
   - Look B of the demo (`docs/design/phase-17-block-2.png`): solid `palette.WATER["body"]`, the upper pixel row of a wet cell with open air above in `top`, dimmed by the ground light as the puddles. Fills per run of cells in `_compose_big` after `_draw_puddles`, so ants, brood and refuse are drawn over it.
   - The key (`flood_rev`, light) is compared in `draw`, beside `_water_key`; a change composes again. Unlike puddles it is also drawn in winter, if a flood lasts into it.
   - Tests: water pixels on wet cells only, the light line, a new level composes once, an ant that walks does not, a frame without a flood is as before.
6. **Flag, stats, tool, docs.** `main.py`, `__init__.py`, `config.py`, `colony.py`, `tests/test_colony.py`, new `tools/floods.py`, `.github/workflows/checks.yml`, README.
   - `--flood` (`settings["flood"]`, `FO.demo(col)` at both places where `--beetle` is read): rain and soak are not asked for, neither to start nor to rise; `FLOOD_DEMO_WORKERS` instead of `FLOOD_WORKERS`; the first flood ignores `flood_year`, later ones come once a year.
   - Stats `flood` (0 or 1), `floods`, `flood_wet` (cells now), `flood_carried`, also in the module's list. `CAM_EVENTS["flood"]`.
   - `tools/floods.py SAVE [--home] [--json PATH]`, after `tools/raids.py` and with its `restore` (never writes the save): one demo flood with `FLOOD_STAND_S` and `FLOOD_SOAK_S` set to 120 and 600 for the run. `--home` first puts the queen and all brood into the lowest room. Prints the rows, the largest share, seconds until queen, brood and resting ants are out, `flood_carried`, deaths by cause and dead brood before and after, tick mean and worst.
   - The lifecycle job gets the input `flood` (boolean, default false) that adds `--flood`.
   - Tests: the flag, the stats keys, the tool on the test save for a few ticks.
7. **Check, push.** `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - Live-save check, one command, in the background with its output in a file: `tools/floods.py` on a scratch copy of `/home/pi/farm-data/antfarm/save.json`, then again with `--home`. No death may come from the flood; old age and hunger as usual.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, here and on the parent of step 1 (a `git worktree` in the scratch folder, removed afterwards), one after the other. Within 10 percent, or explained.
   - One screenshot of a flood (`--flood`, `--camera` on the room, scratch copy) into `.screenshots/phase-17-block-2/`.
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/flood && python3 main.py --persist --flood --data-dir /tmp/flood`.
   - Push `dev`, wait once for the CI push run, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle -f flood=true`; write its run id in status.md and do not wait. The review judges it: only "levels off" may fail, as before this block.

## Time budget

One live-save check on the Pi: about 25 sim minutes twice, estimated under 12 minutes together. Stop it at 15. Two short perf runs. The lifecycle run is on CI and nobody waits for it in the build.

## Data model

Save format 1, additive colony keys, read with defaults, ignored by older code:

| Key | Default | Meaning |
| --- | --- | --- |
| `flood` | None | `{"room": int, "to": int, "state": "rise", "stand" or "drain", "level": int, "rows": int, "top": int, "t": float, "wait": float}`: room and refuge indices, rows wet now, rows possible, highest level reached, sim s in this state (or since the last row), sim s blocked |
| `flood_year` | 0 | colony year of the last flood |
| `floods`, `flood_carried` | 0 | totals |

Not saved: `flood_soak` (as the wetness) and `flood_cells`.

All numbers provisional (overnight):

| Constant | Value |
| --- | --- |
| `FLOOD_WORKERS`, `FLOOD_DEMO_WORKERS` | 50, 20 |
| `FLOOD_RAIN_S`, `FLOOD_DRY` | 3600 (s of full rain), 0.5 lost per dry s |
| `FLOOD_SHARE`, `FLOOD_MIN_ROWS`, `FLOOD_WET` | 0.10, 2, 2 |
| `FLOOD_ROW_S`, `FLOOD_WAIT_S` | 90, 900 |
| `FLOOD_STAND_S`, `FLOOD_SOAK_S` | (900, 3600), 7200 |
| `FLOOD_TRY_S`, `FLOOD_CARRIERS` | 60, 4 |
| `CAM_EVENTS["flood"]` | (11.0, 120.0, 3) |

## Effects on other areas

- Runner and autostart: none, but `main.py` gets `--flood`.
- Colony: about a fifth of the room is closed for 2.5 to 3.5 hours (10 to 15 colony days), at most once a year. Other rooms are fuller; no new digging is planned meanwhile.
- The queen may live in a higher room afterwards; `home_check` moves her down again only for a hall 15 rows deeper.
- Beetle: its carrying code is shared; its behaviour stays.
- Performance: a search of up to about 200 cells once a sim second during a flood, one larger search at the start, a few fills per composed view.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. `flood.py` has no pygame and does not draw from `col.rng` itself; `go_home` does, only during a flood, so seeded tests without one stay as they are. The farm's data never goes to GitHub. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Hollows and the burrower (phase 18).
- The two known CI fails (owner decisions).

## Left out on purpose

- Losses in a flood: the owner's idea is a controlled one, and the queen cannot drown.
- Water streaming down the shaft: the plug closes it in a storm, so the water seeps in from the soil.
- A flood in the room with the brood rather than the lowest: water does not stand there while a deeper room is dry.
- Moving extra queens: their room is part of their record; the next room up is taken instead.
- Blocking wet cells for walking: no task leads there and no way through is cut; an ant that strays in wades.
- Ants drinking from it, wet walls afterwards: little to see.

## Decisions

Owner (2026-12-30): a small part of the nest can flood in heavy rain (details proposed by Claude: from about 50 workers, at most once a colony year, never above a fixed share or in the last dry room, gone within hours, the queen cannot drown).

Provisional (overnight), in `docs/owner-review.md`:

- Look B, solid clear water like the puddles (demo `docs/design/phase-17-block-2.png`).
- Always the lowest room, so brood is carried only in some floods.
- "Long heavy rain" is an amount: 60 minutes of full rain or 200 minutes of drizzle.
- 10 percent of the room cells, about 2.5 to 3.5 hours, nobody dies.
- `--flood` also floods in winter (chosen in the build).

## Next blocks

None: this is the last block of phase 17. Then phase 18.

## Next steps

No blocking findings. Phase 17 is done; next is phase 18 (old hollows and a burrower).

```
/clear
```
```
/model opus
```
```
/plan-next phase 18
```

Or in the terminal (plan, build, review and fixes):

```
pwsh scripts/run-block.ps1 -Phase "phase 18" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 18" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-18.log 2>&1 &
```

Merging `dev` into `main` is for the owner (it takes everything since phase 11 block 5 along; soak on `dev` first):

```
gh workflow run checks.yml --ref dev -f ref=dev -f job=soak
```
```
git checkout main && git pull && git merge --no-ff dev -m "Merge dev into main" && git push origin main && git checkout dev
```
