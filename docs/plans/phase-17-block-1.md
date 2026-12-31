# Phase 17 block 1: ants drink at dew and puddles

## Why

- Goal (roadmap phase 17): water to look at. Dew on the blades in the morning, puddles in the dips after rain, ants that stop to drink. No deaths from thirst.
- Evidence, surface: every world has flat dips exactly one cell deep. Six seeded worlds have 9 to 12 dips of 4 to 24 columns, the live save (day 635) 14. Finding them takes about 0.6 ms on the Pi. One cell deep means ants can wade, so walking and nav fields need no change.
- Evidence, prototype on a copy of the live save (72 workers, seasons off, 1200 sim s, thirst full after 864 s, drinks from 0.4 by chance contact): 180 drinks at puddles, 162 at 34 dew columns, about 70 different ants, at most 6 at once, someone drinking 62 to 68 percent of the time. Food finds 114 and 131 against 123 without water, no clear loss. So ants need not search for water.
- Evidence, look: 2 px of water above the ground hardly shows behind ants' legs; 3 px more into the ground reads as a puddle (demo). One dip of the test save is the waste heap, so dips with waste stay dry.
- Alternative: water as a new cell material. Rejected: it touches save, nav, digging and spoil for a picture; block 2 (water in the nest) decides about cells itself.
- Risk: a repaint of the plant layer for every change of the dew. It moves in 4 steps, so about 8 repaints a day.

## Goal

After rain the dips hold small puddles that shrink and dry up within hours. At dawn dew hangs on the grass until the sun is up. Foragers that come past stop and drink.

## Done when

- With wet soil the dips fill, shrink in steps and are gone at wetness 0.4; none in winter, in a keep, or under waste.
- Before a calm, dry sunrise dew forms and dries after the sun reaches 12 degrees; wind and rain take it away.
- A thirsty forager at water stands still 4 to 10 s with a drop at its mouth, then goes on with the same trip. Thirst changes nothing else.
- Old saves load, a save in the middle of a drink loads. `python3 main.py --water` shows both at once.
- CI green on `dev` (known fails in `docs/status.md` aside). `tools/perf.py` in rain within 10 percent of the parent commit, or the difference is explained.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Dew and wetness reach the colony.** `sky.py`, `weather.py`, `colony.py`, `__init__.py`, `main.py`, `config.py`, new `tests/test_water.py`.
   - `Sky.dew` (0 to 1, starts 0.0), stepped in `refresh` after `weather.update`. Target 1 when `morning`, `elev < DEW_DRY_ELEV`, and the weather's `cover <= DEW_COVER`, `rain <= 0.05`, `wind < SWAY_MIN`; else 0. The first refresh jumps to the target; later ones move with the sky clock (`when` minus the last `when`, clamped to 0 to 3600 s) over `DEW_FORM_S` up and `DEW_DRY_S` down. Wind from `SWAY_MIN` sets it to 0 at once. No weather object: stays 0. Do not add arguments to `Weather.update`: tests use stand-ins for it.
   - `Colony.set_weather(..., wet=0.0, dew=0.0)`: two new last arguments, stored in `wx["wet"]` and `wx["dew"]` (also in `weather_init`). `_feed_weather` passes `w.wet` and `sky.dew` (0.0 without a sky).
   - `--water` (`settings["water"]`): `Weather(..., water=True)` holds `wet` at 1.0 after every `update`, `Sky(..., water=True)` holds `dew` at 1.0. Rain itself stays as it is, so the ants go out.
   - Tests: forms, dries, wind, rain, clouds, afternoon, first refresh, no weather object, `--water`.
2. **Where the water is.** New `modules/antfarm/water.py` (no pygame); `config.py`, `colony.py`, `tests/test_water.py`.
   - `pools(world, nest, items)`: `pools` of the demo script (flat run of `PUDDLE_W` columns, higher ground on both sides) without those that: touch a column `in_keep`, or lie within 3 columns of one; have a cell that is not solid at the surface row or the row under it; have `PUDDLE_WASTE` or more refuse items above ground on their columns.
   - `dew_spots(seed)`: own stream `DEW_MIX`, from `PL.make(seed)`. Dicts `{"plant", "blade", "px", "col", "low"}`: `px` is the height in frame px up the blade, `col` the column under the drop, in a seeded shuffled order. Tufts: with chance `DEW_LOW_P` one low drop, `DEW_LOW_PX` up (`low` True, the ones ants reach), else with chance 0.5 one higher up. Clump blades: with chance 0.8 three drops between 5 and 90 percent of the height. Point on the blade: `PL.blade_outline`'s midrib.
   - `level(wet)`: 0 to `PUDDLE_STEPS`, 0 at `PUDDLE_FROM` or less, full at `PUDDLE_FULL`. `span(pool, step)`: the columns still wet, shrinking evenly to the middle, at least 2.
   - `init(col)` beside `CR.init`: `puddles` [], `puddle_step` 0, `dew_step` 0, `dew_list` from `dew_spots`, `water_at` (set of columns), `sips` 0, `sip_t` 0.0. Not saved.
   - `step(col, dt)` after `AP.step`: once a sim second. Steps are 0 in winter. The dips are searched again only while `puddle_step` > 0 and `(surface_rev, refuse_rev, exits, burrow)` changed. `water_at` is rebuilt when anything changed: the wet columns, and the columns of the low drops among the first `len * dew_step / DEW_STEPS` spots whose plant is shown (`PL.shown`).
   - Tests: hand made surfaces (too narrow, too wide, open on one side, keep, waste, a tunnel right below); six seeds give 5 or more dips; the span shrinks and stays inside; winter; `water_at` follows a changed surface; dew spots are the same for the same seed; no `col.rng` draw.
3. **Drinking.** `ants.py`, `state.py`, `workers.py`, `water.py`, `alarm.py`, `poses.py`, `captions.py`, `config.py`, `tests/test_water.py`.
   - Two `Ant` slots: `thirst` (0 to 1) and `sip` (sim s left drinking), both 0.0 in `__init__`, in `ANT_DEFAULTS` and in `NOT_COORD["ant"]`.
   - `WK.update`: thirst rises by `dt * pace / THIRST_S` beside `hunger_step`, capped at 1. After the `share_t` branch: while `sip > 0` count it down, frame 0, stand still, nothing else runs (the trip timer waits). `_snap` gets `a.sip > 0`.
   - `WA.drink(a, col)`: True when a drink starts. Needs `carrying` None, `thirst >= DRINK_AT`, `a.x in col.water_at`, the ant on the ground (`normal` (0, -1), `y` one above the surface), and no other drinking ant above ground within `SIP_GAP` columns, so they spread along the edge. Sets `sip = SIP_S[0] + (SIP_S[1] - SIP_S[0]) * thirst`, `thirst = 0`, `sips` + 1. No random draw.
   - Called in `_run_forage` (task search, right after `reach`, scouts too) and in `_run_trail` (right after the `_lost` check); True returns.
   - A climber on a stem without aphids that reaches its height drinks when `dew_step > 0` and thirsty (the crowd rule does not count there); afterwards it waits and comes down as today.
   - `go_home` and `alarm._react` set `sip = 0`. `poses.eligible` needs `sip <= 0`. Caption "drinking", before the share lines.
   - Camera event `"drink"` with the ant, at most one per `SIP_EVENT_S`.
   - Tests: a full trip with a drink ends as one without; carrying, not thirsty, no water, crowd rule; a climber; alarm and shelter end a drink; thirst 1.0 for days harms nobody; round trip of both slots and a save without them; caption.
4. **Drawing.** `render.py`, `sprites.py`, `palette.py`, new `tests/test_water_look.py`.
   - `palette.WATER`: look A of the demo (`body` #6aa3cf, `top` #d4ebf8, `dew` #a9d3ee, `hi` #ffffff). Dimmed by the ground light only, not by `_tone` (it would darken water when the grass is wet).
   - Puddles in `_compose_big`, after the roots: 2 px above the surface row and 3 px into the ground (1 and 2 px at step 2 or lower), each lower row 2 px shorter on both sides, the top row light. The key (`puddle_step`, the dips, light) is compared in `draw`; a change composes again. Winter: none.
   - Dew in `_paint_flora` after the grass, only for `k is None`: 2 px with a white pixel, the first drops of the list by `dew_step`. A changed step paints the layer once. There are no sway frames while there is dew (wind under `SWAY_MIN`).
   - `SpriteBank.drop` gives a water drop for `sip > 0` (one per light level, like `share_drop`); a drinking climber gets it where a milker has its honeydew.
   - Tests: water pixels in the dip and none outside; smaller at a lower step; nothing in winter; dew only on shown plants; a frame without water is the same as before the step; a drinking ant alone does not call `_compose_big` or `_paint_flora`.
5. **Stats, docs, check, push.** `colony.py`, `__init__.py`, `tests/test_colony.py` or the file that checks the stats keys, README (`--water`), `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - Stats `sips`, `drinking` (now), `puddles` (dips that hold water now), `dew` (rounded), also in the module's list.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, once here and once on the parent of step 1 (a `git worktree` in the scratch folder, removed afterwards), one after the other, never both at once.
   - Screenshots into `.screenshots/phase-17-block-1/`: `--water` at 12:00 and at 05:00 (`--at`), at a dip near the nest (`--camera`), on a copy of `tests/data/save-400x240.json.gz`.
   - Owner to-do (device check), after the first spring days: `cp -a /home/pi/farm-data /tmp/water && python3 main.py --persist --water --data-dir /tmp/water`.
   - Push `dev`, wait once for the CI push run.

## Time budget

Two `tools/perf.py` runs, about 1 to 2 minutes each. No headless farm run: thirst has no effect on food, growth or life, and the prototype shows no clear loss of food finds. No lifecycle run on CI.

## Data model

Save format 1, additive: ant keys `thirst` and `sip` (default 0.0). Older code ignores them. Puddles, dew and the counts are not saved; wetness is not saved today either, so puddles are gone after a restart in dry weather.

All numbers provisional (overnight):

| Group | Values |
| --- | --- |
| Puddles | `PUDDLE_W` (4, 24) columns, `PUDDLE_FROM` 0.4, `PUDDLE_FULL` 0.9, `PUDDLE_STEPS` 6, `PUDDLE_WASTE` 3 |
| Dew | `DEW_MIX` 0xD0E5, `DEW_DRY_ELEV` 12 degrees, `DEW_COVER` 0.6, `DEW_FORM_S` 7200, `DEW_DRY_S` 7200, `DEW_STEPS` 4, `DEW_LOW_P` 0.6, `DEW_LOW_PX` (4, 8) |
| Drinking | `THIRST_S` 864, `DRINK_AT` 0.4, `SIP_S` (4, 10), `SIP_GAP` 4 columns, `SIP_EVENT_S` 60 |
| Camera | `CAM_EVENTS["drink"]` (3.0, 60.0, 3) |

The soil dries from 1 to 0 in 3 hours, so a full puddle lasts about 1 hour 48 minutes after the rain. At 52 degrees north (summer time where it applies) the dew is gone by about 09:00 in midsummer and 13:00 in midwinter.

## Effects on other areas

- Runner and autostart: none, but `main.py` gets `--water`.
- Foraging: a drink costs 4 to 10 s about every 6 minutes near water.
- Ants, spider, beetle and prey walk through puddles as over any ground. Food may lie in one.
- Performance: one search of the surface (0.6 ms) at most once a sim second while it is wet; a few rectangles per composed view.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. `water.py` has no pygame. Nothing here draws from `col.rng`, so seeded tests stay as they are. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Water in the nest, the flood, carrying brood up from it (block 2).
- Hollows and the burrower (phase 18).

## Left out on purpose

- Harm from thirst: the roadmap rules it out.
- Ants that look for water: by chance contact they already drink often enough.
- Water carried home and shared: it needs its own crop and has no effect to show.
- Drops that vanish when drunk: each one would repaint the plant layer.
- Deep puddles that ants must walk around: every one would change the nav fields.
- Saving the wetness: a restart is rare, and rain fills the dips again.
- Rain rings on the water: the ants are indoors then, and it would redraw all the time.

## Decisions

Owner (2026-12-30): water as a phase, ants drink, no deaths from thirst (details proposed by Claude).

Provisional (overnight), in `docs/owner-review.md`:

- Look A, clear water cut into the ground and small dew (demo `docs/design/phase-17-block-1.png`).
- Ants wade through puddles, which are one cell deep.
- Only foragers drink, when they come past water; thirst has no other effect.
- Dew follows the real sun, not the colony's season; none in the colony's winter.
- Puddles last about 2 hours after rain.

## Next blocks

Block 2: controlled flooding (roadmap phase 17). It is the last of the phase.

## Next steps

Build this block:

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-17-block-1.md
```

Or in the terminal (plan, build, review and fixes):

```
pwsh scripts/run-block.ps1 -Phase "phase 17" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 17" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-17.log 2>&1 &
```
