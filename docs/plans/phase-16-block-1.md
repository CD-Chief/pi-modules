# Phase 16 block 1: the spider's body and gait

## Why

- Goal: a hunting spider that walks over the farm on jointed legs that move by themselves (owner, 2026-12-30, roadmap phase 16). This block brings the animal and its walk; it harms nobody yet. Hunting, alarm and defence are block 2.
- Evidence: today's creatures (`creatures.py`) are whole sprites with two leg frames (`poses.creature_frame`), so their feet slide. The prototype `docs/design/phase-16-spider-sheet.py` runs the wanted gait: planted feet slip 0 px, at least 4 feet stand at any time, it steps over a hole and tilts with a slope, and it comes to rest when it stops (checked in both directions and through a turn). One gait step costs about 0.04 ms and drawing about 0.5 ms on this Pi.
- How: the simulation moves only a point along the surface (`spider.py`). The feet live in the renderer (`gait.py`), in real time, so fast-forward costs nothing and nothing new is saved. The spider is drawn after the blit list, like the drifting leaves, so a step does not rebuild the ants' blits.
- Alternative: a fifth kind in `CREATURE_KINDS`. Rejected: block 2 needs states, health and targets that passing creatures do not have, and a new kind would change their random stream.
- Risk: more redraws while it is in view (measured in step 4); legs hidden behind or poking into rough soil at an entrance mouth (screenshot in step 4).

## Goal

Once the colony has 40 workers, a wolf spider now and then walks in from one edge of the world, runs and stops its way across the surface, and leaves at the other edge. Each foot stays on its spot while the body moves on, then lifts and steps ahead, two groups of four taking turns. Ants outside turn away from it. One spider at a time, none in winter, in a rain shelter or while the nest is plugged.

## Done when

- `gait.Gait` passes its tests: planted feet do not move, at least 4 feet are planted, no foot is planted on a hole, a standing spider's picture stops changing.
- No spider below `SPIDER_MIN_WORKERS` (40), in winter, in a shelter, with `rain_plug`, before the nest is open, or while one is out.
- A spider crosses from edge to edge and ends; no worker is lost or changed by it except its heading.
- The renderer draws it in view without calling `_build_blits`, and `draw` returns False when it stands still and nothing else changed.
- `--spider` shows one near the nest at once, for checks.
- pyflakes clean, the two new test files pass, CI push run green, perf numbers recorded.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tools/perf.py tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Gait.** New `modules/antfarm/gait.py`, `tests/test_gait.py`.
   - Copy `Gait`, `knee` and `footing` from the prototype (no pygame in this file). Look values of `LOOKS["wolf"]` go to `config.py` as `SPIDER_LOOK` (`hips`, `feet`, `thigh`, `shin`, `ride`, `step`, `lift`, `hip_row`, `centre`). Name the loose numbers as constants beside it: `GAIT_SWING_S` 0.3, `GAIT_NEED` 0.45, `GAIT_EASE_S` 0.12, `GAIT_TILT_MAX` 30.0, `GAIT_TILT_STEP` 7.5.
   - Add `Gait.key()`: rounded body x and y, direction, tilt step, rounded feet. The renderer compares it.
   - Add `surface_ground(world)`: a function of frame px x that gives `2 * surface[x // 2]`, or None when the column is outside the world or the cell at its surface row is not solid (`world.surface` keeps the old ground over a dug hole, so check `world.is_solid(x, surface[x])`). Outside the world return the edge column's height instead of None, so the spider can walk in and out.
   - Tests on plain ground functions (flat, a mound, a hole of 8 px): a foot planted in two calls in a row has not moved; at least 4 planted at every step, both directions; no planted foot over the hole; `key()` is constant within 6 s of standing; the same after a turn; `knee` keeps both part lengths within 0.1 px for a reachable foot and bends upwards. One test for `surface_ground` on a `World` with a dug column.
2. **The spider in the simulation.** New `modules/antfarm/spider.py`, `tests/test_spider.py`; `config.py`, `colony.py`, `state.py`, `__init__.py`, `tests/test_colony.py` (the stats key list).
   - `Spider` with slots `fx`, `x`, `y`, `dir`, `state` ("run" or "stop"), `timer`, `speed`, `tried`, `near`. `x` and `y` are clamped to the world, like `creatures._place`; `fx` may lie outside.
   - `init(col)` beside both `CR.init` calls: `col.spider = None`, `col.spider_rng = random.Random(seed ^ SPIDER_MIX)`, `col.spider_wait` from `SPIDER_FIRST_S`, `col.spiders = 0`, `col.spider_demo = False`.
   - `step(col, dt)` right after `CR.step`. Without a spider: return unless `allowed(col)`, then count the wait down and spawn. `allowed`: `SPIDER_ON`, not `col.ended()`, nest opened, not `indoors(col)`, not `col.rain_plug`, at least 40 workers whose role is not "test". The wait stands still while not allowed.
   - Spawn at `fx = -SPIDER_EDGE` or `GRID_W + SPIDER_EDGE`, walking inward. Move by `speed * dt` while running; at the end of a timer switch between run and stop, a new speed per run. Gone when past the far edge by `SPIDER_EDGE`; then a wait from `SPIDER_GAP_S`. A spider already out finishes its walk whatever the weather.
   - Ants: the beetle's rule. Move the body of `creatures._avoid` into a helper `avoid(col, c, reach)` that both use, with `SPIDER_AVOID` cells for the spider; the beetle keeps its result and its `avoids` count.
   - Events: `CAM_EVENTS["spider"] = (8.0, 90.0, 3)`. Emit once, with the spider as `ant`, when it first comes within `SPIDER_NEAR` cells of the nest entrance (`WK.entrance_x`), so the camera cuts to it where there is something to see. Add `a is col.spider` to the `alive` test in `AntFarm._direct`.
   - Stats: `spiders` (count) and `spider` (0 or 1), beside `creature_stats`.
   - Demo switch: with `col.spider_demo`, `allowed` skips the worker count and the spider starts at once, 40 cells left of the entrance walking right (at the world's middle without a nest). It ends 100 cells right of the entrance and starts again 5 s later, so it stays in the perf run's view.
   - Tests: each `allowed` condition alone blocks a spawn; a full crossing ends and sets the wait; `col.rng` is not drawn; a searcher ahead turns once; the event comes once per visit; a restored colony has no spider; no worker is removed over a crossing.
3. **Drawing.** `palette.py` (`SPIDER` colours), `sprites.py` (`SPIDER_TEXT` grid, `SpriteBank.spider_body(light, left, tilt)` cached), `render.py`, `main.py` (`--spider`), `tests/test_gait.py`.
   - `Renderer._spider_step(rect)`: no spider or out of view (with a margin of 48 px): drop the gait, return whether one was drawn last time. Else step the gait with the real time since the last call (at most 0.2 s) towards `2 * fx`: the body covers `min(1, dt / 0.08)` of the way per call, and snaps when closer than 0.5 px. Reset the gait for a new spider, after a gap, or when it is more than 40 px away (fast-forward). Return `key() != last key`.
   - In `draw`: call it next to `self.drift.step` and add it to the "nothing changed" test, not to `ants_changed`. Draw right after the blit list is drawn, in view coordinates, before the zoom: far legs, body, near legs, as in `draw_spider`. Leg colours go through the renderer's light like the creatures (`dim`); hue is not touched by the season.
   - The light changes the body cache key; keep only the current light level's bodies.
   - `--spider` sets `settings["spider"]`, which sets `col.spider_demo` after the colony is built or restored.
   - Tests: a spider in view draws pixels in its colours and leaves `_build_blits` uncalled (count it); out of view it draws nothing; standing still, the second `draw` returns False on a still scene; the drawn spot follows `fx`.
4. **Perf, pictures, docs.** `tools/perf.py` (`--spider`), `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - One perf run, the block's only headless run: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --spider --json .screenshots/phase-16-block-1/perf.json`. Compare with the last run in the summer look, phase 13 block 1 (tick 1.004, draw1 4.2, draw2 4.668, CPU 13.2, RSS 159.3); the later runs are spring and winter looks. The spider may add up to 1 ms per draw; more than that, record the cause and do not run again.
   - Screenshots with `main.py --screenshot --spider` or a scratch script: on flat ground, on the mound, over an entrance mouth, at zoom 3, into `.screenshots/phase-16-block-1/`.
   - Owner to-do, device check: `python3 main.py --new-world --spider --data-dir /tmp/spider` and look at the walk at zoom 3.

## Time budget

One headless run on the Pi (the perf run in step 4, about 3 minutes). No live-save check and no lifecycle run: food, growth and lifecycle do not change.

## Data model

Nothing saved; format 1 unchanged. A restart forgets a spider that is out, as with creatures. Runtime only: `col.spider`, `spider_rng`, `spider_wait`, `spiders`, `spider_demo`; the renderer's gait.

New constants, all provisional: `SPIDER_ON` True, `SPIDER_MIN_WORKERS` 40, `SPIDER_FIRST_S` (900, 2700), `SPIDER_GAP_S` (3600, 9000) sim s, `SPIDER_SPEED` (10, 16) cells per sim s, `SPIDER_RUN_S` (1.5, 4.0), `SPIDER_STOP_S` (1.0, 6.0), `SPIDER_EDGE` 30 cells, `SPIDER_NEAR` 60 cells, `SPIDER_AVOID` 14 cells (its front feet reach about 11), `SPIDER_MIX`.

## Effects on other areas

- Creatures: may be on the surface with a spider; only the shared `avoid` helper changes.
- Ants: a searcher may turn away, so seeded runs with 40 or more workers can differ from before.
- Director: one more event kind.
- Runner: a `--spider` flag. Autostart: none.
- Performance: redraws at 15 fps while the spider moves in view; no blit rebuilds for it.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. Never draw from `col.rng` for the spider, nor from the colony at all in the renderer. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Hunting, alarm pheromone, fights, bodies (block 2); big prey (block 3); the ground beetle digging in (block 4).
- The other creatures' legs.

## Left out on purpose

- Saving the spider: a visit lasts a few minutes, and creatures are not saved either.
- Turning round in mid-crossing: the gait can do it (tested), hunting in block 2 needs it first.
- Idle moves while it stands (palps, front legs up): block 2, as part of stalking.
- Climbing grass or entering the nest: a wolf spider hunts on the ground.

## Decisions

Owner (2026-12-30): the spider comes first; legs are jointed and planted, taking turns; threats only from a certain colony size.

Provisional (overnight), in `docs/owner-review.md`:

- Look A, the wolf spider.
- In this block it is a harmless visitor.
- From 40 workers, 1 to 2.5 sim hours between visits.

## Build notes

Built as planned, 2026-12-31. CI run 52885756481 on 3fd75f4 passes (the first push failed in an old test that depended on test order; fixed in the test). Perf: ticks 1.2, draw1 5.092, draw2 5.274, CPU 14.95, RSS 159.7 (draw up 0.6 to 0.9 ms, allowed 1). Screenshots match the demo's look; no unresolved difference. The `--spider` demo skips weather and season too (`docs/owner-review.md`).

## Next blocks

2 hunting, alarm and defence; 3 big prey with the food balance check; 4 the ground beetle digging in. Block 2 has to settle whether larger workers for defence are wanted.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/review-block docs/plans/phase-16-block-1.md
```

Or review (and fix) in one run, in the terminal:

```
pwsh scripts/run-block.ps1 docs/plans/phase-16-block-1.md -From review -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-16-block-1.md -From review -OpusEffort medium -NoQuestions > .run-block/phase-16-block-1.log 2>&1 &
```
