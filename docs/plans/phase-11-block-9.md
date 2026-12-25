# Phase 11 block 9: natural exits

## Why

- Goal (owner, 2026-12-25, roadmap phase 11 "Natural exits"): extra entrances are found by digging, not stamped. A digger climbs from a finished room by the tunnel rules; a climb that breaks the surface is an entrance, one that cannot go on stays a dead-end side tunnel.
- Evidence, from the old colony (95 workers, one exit; the numbers below come from its `save.prev.json`, see "Test save"):
  - The shaft goes through the ground at columns 964 to 966 and then runs 6 rows up through spoil. `rooms.exit_shaft` measures from `world.surface`, which rises with spoil, so `plug`, `x0`, `x1` and `keep` (966 to 970) describe the chimney top, not the mouth in the ground.
  - 12 to 19 ants stand around the mouth (columns 958 to 974) at every 30 s sample over 300 sim s. After a prototype levelling (25 cells removed, records moved to the real mouth) it is 0 to 5, and the longest single stay falls from 109 to 13 sim s. So levelling plus the corrected records clears the knot.
  - `exit_fails` is 4069: the second exit was due and the stamped planner never found a valid shaft.
  - Two paths put spoil on a mouth: `drop_x` never looks at other entrances' keeps, and `spawn_grain` may put a grain inside the keep of an exit still being dug.
- How: `rooms.plan_climb` walks the path once, blind to the result, and the diggers dig what it walked through the existing work list. Where the walk ends decides entrance or dead end.
- Alternative: let the digger choose each cell while digging. Rejected: it needs its own saved walk state and stand rules, and looks the same on screen.
- Risk: a 4-wide climb makes about twice the spoil of today's 2-wide shaft. The cone stays low and gets wider instead.

Not a light plan: 6 steps, changes saved records on load.

## Test save

The live farm was restarted with a NEW world on 2026-12-25 at 13:51, so `/home/pi/farm-data` no longer has the knot. Use a copy of `/home/pi/farm-data.backup-2026-12-25-before-new/antfarm/save.prev.json` (sim time 419867). Never write to that folder or to `/home/pi/farm-data`, and never commit the save.

## Demo

`docs/design/phase-11-block-9.png`, made by `docs/design/phase-11-block-9-sheet.py` (prototype of the walk): six climbs, on worlds 1 to 5 and 9. Panels 3 and 6 are dead ends (another room, another entrance too near). Provisional, the owner was away.

Odds in the prototype, 60 draws a world, worlds 1 to 9, climbs under 6 rows drawn again: about 3 in 4 open; world 2 opens 14 of 33, world 4 all 24. On the test save 27 of 50 open.

## Goal

Extra entrances and dead ends come from wobbly climbs, every mouth sits at the old ground, no entrance's spoil lands on another's keep, and an old save's blocked mouth opens on load.

## Done when

- No climb of 12 rows or more is straight (`rooms.straight(cells)` False), and every climb is `TUNNEL_W` wide apart from rows cut by the ground line.
- A climb stops at stone it cannot step round, clay, the edge, another open space within `ROOM_GAP`, `CLIMB_LEN` used up, another entrance within `EXIT_GAP`, or a heap more than 1 row high over the mouth. It then ends at least `CLIMB_ROOF` rows under the old ground.
- No planned or loaded exit has a cell above `nest.ground`; `plug`, `x0`, `x1` and `keep` are taken from the mouth at the old ground.
- Every attempt uses one entry of `traits["exit_at"]`, whether it opened or not.
- After loading the test save the exit has mouth 964 to 966 and keep 963 to 967, no spoil more than its cone height stands within 3 columns of the keep, and every underground cell of the exit is unchanged.
- Live-save run: `mouth_n` has a median of 5 or less over the last 600 sim s (12 to 19 before), and a second climb is planned.
- pyflakes clean, step test files pass, CI push run green, nests job dispatched with its run id in `docs/status.md`.

## Steps

One commit each. Check per step: `python3 -m pyflakes modules/antfarm tools <test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`.

1. **The mouth and its records.** Files: new `modules/antfarm/mouths.py`, new `tests/test_mouths.py`.
   - `record(nest, cells)`: drops cells above `nest.ground`, returns `{"cells", "plug", "x0", "x1", "keep"}`. `plug`: cells with `ground[x] <= y < ground[x] + PLUG_ROWS`. `keep`: `x0 - EXIT_KEEP`, `x1 + EXIT_KEEP`. None when no plug cell is left.
   - `cone(d)`: rows of spoil allowed `d` columns outside a keep: `min(EXIT_MOUND_H, d)`, 0 inside it.
   - `level(col, keep, force=False)`: over the keep and `EXIT_MOUND_H` columns each side, when any column stands more than `cone(d) + 1` rows above the old ground (or `force`), clears every column down to `cone(d)`. Only cells above `nest.ground` are touched. Cleared cells become `AIR` (also chimney `TUNNEL` cells), spoil cells removed count in `col.washed`, grains in flight on them leave `col.grains`, `world.surface` is set to the first non-air row, `surface_rev` goes up. Ants, items and food left hanging move down to the first walkable cell (not `nest.fall`, which would drop them down the shaft); ants get a new `normal`.
   - Tests: a heap over a mouth is cleared to the cone; a cone at the limit stays; nothing at or below the old ground changes; an ant on the heap ends on a walkable cell near the ground; a grain in flight is not left behind.
2. **Climb planner.** Files: `config.py`, `rooms.py`, `tests/test_exits.py`.
   - Config: values in Data model. Remove `EXIT_W` and `EXIT_SLANT`; keep `EXIT_AT`, `EXIT_MAX`, `EXIT_DEPTH`, `EXIT_GAP`, `EXIT_KEEP`, `EXIT_TRIES`.
   - `climb(col, tx, ty, room, rng)` as in the sheet script (`_climb` and `climb` there): row by row upward from the room top; the lean is redrawn every `CLIMB_SEG` rows and each stretch differs from the one before; stone is stepped round by 1 to `TUNNEL_W - 1` columns within `BEND_MAX`, the lean's way first. All heights are measured from `nest.ground`. Returns `(cells, why)`, `why` one of `open`, `stone`, `clay`, `edge`, `room`, `long`, `entrance`, `heap`. A dead end is cut back to `CLIMB_ROOF`.
   - `plan_climb(col)`: start tops from `exit_tops` (its depth now from `nest.ground`) no deeper than `EXIT_DEPTH`; tops at least `EXIT_GAP` from every keep are preferred, else all. Random room, then random top, up to `EXIT_TRIES` draws; a climb under `CLIMB_ROWS_MIN` rows that did not open is drawn again, and so is a `straight` one (11 of 292 prototype climbs of 12 rows or more). An `open` climb with food, refuse or a grain on its keep or 2 columns beside is drawn again. Returns `{"cells", "room", "why"}` or None.
   - `straight(cells)`: True when the climb has 12 rows or more and its left column moves one way only at equal row distances (or never), rows cut by the ground line left out.
   - Remove `exit_shaft`, `_exit_ok`, `y_clay_blocks` and `plan_exit` in step 3, when nothing calls them.
   - Tests: 40 climbs from `plan_climb` over 4 fixture worlds, none straight, all connected row to row and off stone; today's constant slant is `straight`; a stone lid gives a dead end under it; a founding keep close by gives `entrance`; a 3-row heap above gives `heap`; a deep room gives `long`; every dead end keeps `CLIMB_ROOF` rows; same seed, same climb.
3. **Attempts, digging, breakthrough.** Files: `colony.py`, `rooms.py`, `tests/test_exits.py`, `tests/test_spurs.py`.
   - `Colony.climbs_tried()`: `len(nest.exits)` plus spurs with `climb`. `exit_due` uses it in place of `len(n.exits)`, and is False while a spur is being dug.
   - `room_check`: `plan_climb`; `open` goes to `nest.exits` as `dict(MO.record(...), room=..., done=False)`; anything else goes to `nest.spurs` as `{"cells", "room", "done": False, "climb": True, "why": why}`. Both fill `n.work` as today. None counts in `exit_fails`.
   - When an exit's work is done: `mouths.level(self, e["keep"], force=True)` (a 1-row lip of spoil over the mouth), then the `exit` event as today.
   - Climb spurs are never backfilled (`fill_check` skips them, `fill_target` still protects their cells) and do not count toward `SPUR_MAX`.
   - Stats: `climb_ends` (done climb spurs), and `mouth_n`, the born workers within 6 columns of an open extra exit's `x0..x1` and no deeper than 6 rows under the old ground. Add both in `Colony.room_stats`, `FarmModule.stats` and the key set in `tests/test_colony.py` (run that file too).
   - Tests: `test_plan_exit_*` move to `plan_climb`; `test_diggers_open_the_exit` digs a climb that opens (pick the fixture room so that it can, not the seed), and a second case digs a dead end: no new exit, one climb spur, the next attempt waits for `exit_at[1]`.
4. **Spoil stays off other mouths.** Files: `colony.py`, `tests/test_exits.py`, `tests/test_spoil.py`.
   - `drop_x`: also walks on while `x` is within `MOUND_MAX_H` columns of any exit's keep (a 6-row heap with 1-row steps then ends before the keep). No exits: same result and same rng draws as today.
   - `exit_drop_x(e)`: height limit `mouths.cone(d)` in place of `EXIT_MOUND_H`; skips every keep and 3 columns beside other entrances' keeps.
   - `spawn_grain`: never into a keep column. Candidates in order: today's three, then the other side `(x - s, y)`, `(x - s, y - 1)`; none free: `lost` as today.
   - Tests: 300 founding drops with an exit in the mound's path never land in its keep or raise a column within 3 of it above the cone; a grain from an ant on either side of an exit being dug stays out of its keep; `test_drop_x_walks_out` unchanged.
5. **Old saves.** Files: `state.py`, `mouths.py`, `tests/test_mouths.py`, `tests/test_state.py` (run only).
   - `mouths.on_load(col)`, called in `colony_from_dict` before `c.relax_all()`: for each exit with a cell above the old ground, replace its records by `record(...)` and drop `nest.work` cells above the ground; then `level` for the founding keep (when `nest.opened`) and every exit. An exit without a plug cell after that is left as it was.
   - Tests: a save dict built with a 2-wide shaft through a 6-row heap loads with the mouth at the ground, underground cells equal, and a walking path from the exit's bottom cell to the grass 10 columns away on both sides; loading, saving and loading again changes nothing more; a save without exits is untouched.
6. **Tool, live-save run, push, docs.** Files: `tools/nests.py`, `tests/test_nests_tool.py`, docs.
   - `tools/nests.py`: metrics `climb_ends`, `why` (list), `straight` (count over exits and climb spurs), `mouth_n` (median of `m_mouth_n` over the last 100 rows, missing counts as 0), shown in the metrics line. New judge check per world: `straight` is 0 and `mouth_n` is 5 or less. Older json without the keys passes.
   - Run the live-save check below. Screenshot of the levelled mouth into `.screenshots/phase-11-block-9/`.
   - Push `dev`, wait once for CI, fix at most twice. Then dispatch: `gh workflow run checks.yml --ref dev -f ref=dev -f job=nests`; run id in `docs/status.md`. The review judges it.
   - Docs: decisions row, status, roadmap line "block 9 built", device check in `docs/owner-todo.md`.

## Live-save check

One headless run on the test save (open mouths change foraging, so food is read too): copy it to `<scratch>/antfarm/save.json`, then `SDL_VIDEODRIVER=dummy python3 main.py --persist --ticks 25920 --speed 1000 --data-dir <scratch>` (2592 sim s).

Record: `mouth_n` over time, exits and climb spurs (`why`, rows, when planned and done), `exit_fails`, workers, `food_in_d`, `food_use_d`, hunger deaths, `dead_larvae`. Compare with this baseline, the same run on 37e0e04:

| | Baseline at the end |
| --- | --- |
| workers | 92 (95 at the start) |
| `food_in_d` / `food_use_d` | 0.962 / 0.641 |
| store / mean hunger | 2.89 / 0.1 |
| hunger deaths, `dead_larvae` | 0, 4 (totals; 0 and 4 in the save) |
| `finds` | 19986 (total; 19880 in the save) |
| exits, `exit_fails` | 1, 4155 (4069 in the save) |

A failed plan is a valid result only if `why` or `exit_fails` explains it; say so and do not run again.

## Time budget

One headless run on the Pi (about 2 minutes, limit 15). No `tools/perf.py` run: the planner runs at most once per 30 sim s and drawing is unchanged. No grow runs on the Pi; the three seeded worlds grow in the CI nests job.

## Data model

Saved format 1, additive:

- Exit dict: same keys. `cells`, `plug`, `x0`, `x1`, `keep` are rewritten once on load when the exit has cells above the old ground.
- Spur dict: optional `climb` (bool, default False) and `why` (str).
- No new colony key. Stats: `climb_ends`, `mouth_n`.

Config (phase 11 block 9, provisional): `CLIMB_SEG` (3, 6) rows between two lean draws; `CLIMB_LEAN` (0.6, 0.2, 0.2) for the main way, straight up, the other way; `CLIMB_EVERY` (1, 4) rows per sideways step; `CLIMB_LEN` 48 rows plus sideways columns; `CLIMB_ROOF` 4; `CLIMB_ROWS_MIN` 6. Unchanged: `EXIT_DEPTH` 46, `EXIT_GAP` 22, `EXIT_KEEP` 1, `EXIT_TRIES` 40, `EXIT_MOUND_H` 3.

## Effects on other areas

- Storm plug: a mouth has 4 or more columns instead of 2 or 3, so plugging an exit takes more trips; `shelter.py` reads `plug`, `x0` and `x1` and needs no change.
- Live farm (new world, seed 155040182, `exit_at` 58, 78, 88): nothing to repair, its exits come from this code once it is updated. The build does not update the farm.
- Runner, other modules, autostart: none.

## Skills and rules the builder must load and keep

- `.claude/skills/build/SKILL.md`, CLAUDE.md Workflow and Checks. No attribution in commits, no em dashes, never push `main`.
- Fix a failing seeded test at its cause, never with another seed.
- `nest.ground` is the old ground; `world.surface` includes spoil. New exit code uses `nest.ground`.

## Out of scope

- When an exit is due and how many attempts a world gets (`exit_at`, `EXIT_MAX`).
- The founding shaft, downward tunnels between rooms, the look of spoil.
- Redigging an existing exit's shaft.

## Left out on purpose

- Bending toward soft soil: hard bands lie flat, so a sideways step does not avoid them; hardness still slows the dig.
- Steering away from a heap: a climb under a heap becomes a dead end, which the owner's rule allows.
- Moving levelled spoil elsewhere: it is removed at load, when nobody sees it move, and counted as washed.

## Decisions

Owner (2026-12-25): found by digging; ordinary tunnel rules; dead ends stay; stop at the old ground; spoil off other keeps; level blocked mouths on load.

Provisional, the owner was away (`docs/owner-review.md`):

- The path is walked when planned and dug as planned.
- Climbs are `TUNNEL_W` (4) wide.
- An attempt that dead-ends uses up its `exit_at` entry.
- Dead-end climbs are never packed with spoil again.
- A climb also dead-ends near another entrance, near another room, or under a heap.
- Length limit 48, which gives about 3 in 4 openings.

## Next blocks

None planned in phase 11 after this one. Merging phases 10 to 12 waits for the owner.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/review-block docs/plans/phase-11-block-9.md
```

Or unattended, in the terminal:

```
pwsh scripts/run-block.ps1 docs/plans/phase-11-block-9.md -From review -OpusEffort medium
```

Detached, no questions:

```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-11-block-9.md -From review -OpusEffort medium -NoQuestions > .run-block/phase-11-block-9.log 2>&1 &
```
