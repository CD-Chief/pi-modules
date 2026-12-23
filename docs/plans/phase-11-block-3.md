# Phase 11 block 3: passing creatures

## Goal

Now and then one small creature crosses the surface (roadmap phase 11, owner 2026-12-22): a springtail that hops and can be caught as prey, a woodlouse that walks slowly and is ignored, a ladybird that walks up a stem near aphids until an ant chases it off (no fight), and a quick ground beetle that ants turn away from. One at a time, about 2 to 4 per real hour, drawn as on the approved sheet at about 1.3x (springtail about 9 px long, ladybird 16, woodlouse 25, beetle 32 at zoom 1; a worker is 14). The director cuts to some of them.

Creatures are not world cells and do not use navigation: a creature has a float column on the surface row (or a height on a stem, like a climbing ant). They are not saved: a reload starts with none and a fresh wait.

## Done when

- `creatures.step(col, dt)` runs in the colony step next to `AP.step`; with `CREATURES_ON` false it does nothing.
- At most one creature at a time; the wait between two is drawn from `CREATURE_GAP_S` (900 to 1800 sim s, so 2 to 4 per real hour at speed 1) on the module's own random stream, so `col.rng` draws and pinned seeds are not moved by creatures.
- Each kind behaves as listed: springtail hops (rest, hop of a few cells), woodlouse walks slowly, beetle walks fast, each leaves into the grass after a drawn distance or at a world edge; a ladybird starts at the foot of a shown stem with a cluster, climbs to just under it, waits, and flies off when a worker reaches that stem's column (or after `LADYBIRD_STAY_S`).
- A searching forager within `SPRINGTAIL_TOUCH` cells of a resting springtail catches it with chance `SPRINGTAIL_CATCH_P` per touch (one roll per springtail per ant); a catch makes the ant carry `"prey"` home through the existing prey path (books: counted once in `food_in` at unload), removes the springtail and emits `prey`.
- A worker on the surface with task `search` or `out` within `BEETLE_AVOID` cells ahead of a beetle turns round once per beetle (heading reversed, `col.avoids += 1`).
- Each creature is drawn on the plant-and-ant layer at its spot, facing its way, dimmed by light, only when in the view; the springtail is lifted on a hop arc, the ladybird drawn on its stem.
- Events: `creature` on arrival (with the creature as the followed object) and `chase` when a ladybird is chased off; the director's alive check knows creatures.
- `stats()` gives `creatures` (seen since start), `creature` (kind now or ""), `caught`, `chased`, `avoids`; added to the stat key list in `tests/test_colony.py`.
- pyflakes clean; `tests/test_creatures.py` passes on the Pi; perf within the phase's 10 percent rule; CI push run green.

## Steps

### 1. Creature model and spawning (`modules/antfarm/creatures.py` new, `config.py`, `colony.py`)

- Config (one line each, comments say provisional overnight):
  - `CREATURES_ON = True`, `CREATURE_GAP_S = (900.0, 1800.0)` sim s between two, `CREATURE_FIRST_S = (300.0, 900.0)` before the first after a start or load.
  - `CREATURE_KINDS = {"springtail": (0.35, ...), "woodlouse": (0.25, ...), "ladybird": (0.2, ...), "beetle": (0.2, ...)}`: weight, speed in cells per sim s (springtail 4.0 during a hop, woodlouse 0.8, ladybird 1.0 on the ground and 4.0 frame px per sim s on a stem, beetle 9.0), walk distance range in cells (springtail (40, 120), woodlouse (30, 80), beetle (150, 400)). Write it as a dict of small dicts if that reads better; the builder picks one shape and keeps it.
  - `SPRINGTAIL_REST_S = (1.0, 4.0)`, `SPRINGTAIL_HOP = (3, 8)` cells, `SPRINGTAIL_HOP_PX = 10` frame px peak, `SPRINGTAIL_TOUCH = 2`, `SPRINGTAIL_CATCH_P = 0.5`.
  - `LADYBIRD_STAY_S = (120.0, 300.0)`, `LADYBIRD_FLY_S = 2.0`, `BEETLE_AVOID = 6`.
  - `CREATURE_MIX = 0xC2EA` in `creatures.py` (own stream).
- `class Creature` with `__slots__`: `kind`, `fx` (float column), `x`, `y` (int cell, kept in step with `fx` and the surface row; the director reads `x`, `y`), `dir` (+1 or -1), `left` (cells still to walk), `state` (`"walk"`, `"rest"`, `"hop"`, `"climb"`, `"wait"`, `"fly"`, `"gone"`), `timer`, `lift` (frame px above the ground: hop arc, stem height, flight), `stem` (-1 or stem index), `tried` (set of ant ids that rolled a catch).
- `creatures.init(col)`: `col.creature = None`, `col.creature_rng = random.Random(world seed ^ CREATURE_MIX)`, `col.creature_wait` drawn from `CREATURE_FIRST_S`, counters `creatures`, `caught`, `chased`, `avoids` at 0. Called from `Colony.__init__` and after `colony_from_dict` (runtime only, nothing saved).
- `creatures.spawn(col)`: kind by weight; a ladybird needs a shown stem with a cluster (`col.clusters`, `AP.shown`), else the roll falls back to a woodlouse. Ground kinds start at a random column outside every keep (`col.nest.in_keep(x)` false; redraw a few times, then `food._outside_keep`), direction random, `left` from the kind's range.
- `creatures.step(col, dt)`: off when `CREATURES_ON` is false or the colony is ended. No creature: `creature_wait -= dt`, spawn at 0. A creature: move by state (step 2), mark `gone` past a world edge or when `left` runs out (a ground creature walks into the grass; drawn fading over 1 s is left out), then `col.creature = None` and a new wait from `CREATURE_GAP_S`. While a creature is in the storm shelter state (`col.weather` storm, as the plug rule reads it) none spawns.
- Colony: `creatures.step(self, dt)` right after `AP.step(self, dt)`.
- Tests (`tests/test_creatures.py`, new; a small fixture colony on seed 42 with `creature_wait` set to 0): one creature at a time over a long step loop; the gap after a creature lies in `CREATURE_GAP_S`; kinds over many spawns follow the weights roughly (each kind seen); a ground creature never starts in a keep; `col.rng.getstate()` is the same after `creatures.step` as before (own stream); `CREATURES_ON` false spawns nothing; a fresh `colony_from_dict` starts with no creature and a wait in `CREATURE_FIRST_S`.
- Check: `python3 -m pyflakes modules/antfarm/creatures.py modules/antfarm/config.py modules/antfarm/colony.py tests/test_creatures.py`, `timeout 300 python3 -m pytest -q tests/test_creatures.py`.

### 2. Behaviour and ants (`creatures.py`, `workers.py`)

- Walkers (woodlouse, beetle): `fx += dir * speed * dt`, `left -= |step|`, `x = int(fx)`, `y = world.surface[x] - 1` (above ground as `workers.above_ground` reads it: `y < world.surface[x]`). A column inside a keep is walked over like the mound (no stop).
- Springtail: `rest` for a drawn time, then `hop` of a drawn length at the hop speed, `lift` a parabola peaking at `SPRINGTAIL_HOP_PX` over the hop, then `rest` again; `left` counts hops' cells.
- Ladybird: walks on the ground to its stem's column (it spawns 10 to 30 cells away), then `climb` up the stem (`lift` is the path length, as an ant's `climb`) to the cluster's `s` minus 6 px, `wait` for `LADYBIRD_STAY_S`; then `fly`: `lift` rises at 20 frame px per sim s for `LADYBIRD_FLY_S`, then gone. Chase: during `climb` or `wait`, a worker above ground on the stem's column, or a worker climbing that stem (`a.task in ("climb", "milk")` and `a.perch` the stem), sends it to `fly` at once, `col.chased += 1`, `col.events.emit("chase", x, y)`.
- Beetle avoid: each step with a beetle, for workers with `task` in (`"search"`, `"out"`) above ground and `0 < (a.x - c.x) * c.dir <= BEETLE_AVOID` (ahead of it) and `abs(a.y - c.y) <= 2`: `a.heading` reversed to face away (0 east, 4 west; the builder checks the heading convention in `ants.py`) once per ant per beetle (the `tried` set), `col.avoids += 1`. Ants behind the beetle are left alone.
- Springtail catch: in `_run_forage` task `"search"`, right after the `FD.touching` miss and before the climb hook: `CR.catch(a, col)` returns True when a resting springtail lies within `SPRINGTAIL_TOUCH` cells and the ant's roll (once per ant per springtail, `tried`, on the creature stream) is under `SPRINGTAIL_CATCH_P`. On a catch: `a.carrying = "prey"`, `a.trail_t = 0.0`, `col.caught += 1`, `col.version += 1`, emit `prey` with the ant, creature gone, `go_home(a, col)`. A hopping springtail cannot be caught (it escapes by jumping).
- Arrival event: `col.events.emit("creature", c.x, c.y, c)` on spawn.
- Director: in `__init__.py` the alive lambda becomes `a is col.queen or a in col.workers or a is col.creature`.
- Config: `CAM_EVENTS["creature"] = (5.0, 90.0, 3)`, `CAM_EVENTS["chase"] = (5.0, 60.0, 3)`.
- `stats()`: `creatures`, `creature` (`col.creature.kind` or ""), `caught`, `chased`, `avoids`; add the keys to the stat key list in `tests/test_colony.py`.
- Tests (`tests/test_creatures.py`): a woodlouse walks at its speed and leaves after its distance; a beetle faster; a springtail alternates rest and hop and `lift` is 0 at rest and above 0 mid hop; a ladybird climbs to under its cluster and flies off when a worker is put on the stem's column (`chased` 1, a `chase` event); a ladybird with no worker flies off after its stay; a searcher next to a resting springtail with `SPRINGTAIL_CATCH_P` 1 carries `"prey"`, `caught` 1, the creature is gone; with 0 it never catches and rolls once only; the prey unloads into the store with `food_in` counted once (as `test_share.py` checks the books); a searcher ahead of a beetle turns once, one behind does not; the director follows a creature and drops it when it is gone.
- Pinned-seed tests that break because a creature now crosses: set `CREATURES_ON` false in that fixture (its premise has no creatures), never another seed. The first creature waits at least 300 sim s, so most short tests see none.
- Check: pyflakes on `creatures.py`, `workers.py`, `__init__.py`, `config.py`, the tests; `timeout 300 python3 -m pytest -q tests/test_creatures.py tests/test_colony.py`.

### 3. Drawing (`sprites.py`, `palette.py`, `render.py`)

- Palette: `creature` colours from the sheet (`docs/design/phases-9-11-sheets.py`, `SPRINGTAIL_C`, `WOODLOUSE_C`, `LADYBIRD_C`, `BEETLE_C`), one dict per kind.
- Sprites: the four grids from the sheet copied into `sprites.py` as text, parsed like the other fine grids, scaled to about 1.3x with nearest neighbour once at bank build (target widths 9, 16, 25, 32 frame px; the builder uses `pygame.transform.scale` with the rounded size), facing east as drawn and flipped for west, one copy per light level (`dim`, cached on first use as the other banks do). A ladybird on a stem uses the east sprite turned 90 degrees (facing up), and with open wings while flying is left out (the flying ladybird is the same sprite rising).
- Render: in `_build_blits`, after the ants: the creature, when there is one and its frame x is in the view span (`food_span` rule), at its cell's frame px (`2 * fx`, `2 * y + 1`) with its feet on the ground row, minus `lift` in y; a ladybird on a stem at `2 * x + bx` plus `AP.point(stem, lift)`, to the right of the stem (the left side is the ants'). Nothing else changes; no cache needed (one blit a frame).
- Tests (`tests/test_creatures.py`): each kind's sprite has the target width within 1 px and a flipped copy; a renderer on seed 42 with a woodlouse put in view gets one more blit near its frame point; a springtail mid hop is drawn higher than at rest; no blit when the creature is outside the view span.
- Check: pyflakes on `sprites.py`, `palette.py`, `render.py`, the test; `timeout 300 python3 -m pytest -q tests/test_creatures.py`.

### 4. Perf, screenshot, docs

- Perf (the block adds drawing and a per-tick loop while a beetle is out): `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json <scratch>/after.json` on the head and the same in a worktree of this plan's parent commit; record tick and draw medians, CPU, RSS against the phase's 10 percent rule. A perf run likely sees no creature (first wait 300 s or more); also time `creatures.step` with a beetle and 100 workers in a short script (under 0.05 ms a tick is the aim) and record it.
- Screenshot: one `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --screenshot .screenshots/phase-11-block-3/creatures.png` with a debug way to place one of each kind in view if one exists cheaply (an env var read only by the screenshot path is acceptable, or a small script drawing the four sprites at zoom 3 into `.screenshots/phase-11-block-3/sprites.png`; the builder picks the cheaper). Not a long run.
- decisions.md: the creature model (one at a time, not saved, own random stream, not cells), the numbers, perf numbers; owner-todo.md: device check "a creature crossing now and then: springtail hopping and caught, woodlouse, ladybird up a stem near aphids chased off, beetle with ants turning away; the director's creature shots".
- status.md: block 3 built, next review.
- After the step: push `dev`, wait once for the CI push run (`gh run list --branch dev --limit 3`, `gh run watch <id> --exit-status`), fix failing tests at most twice; record the run id in status.md.
- Check: pyflakes on files touched in this step.

## Time budget

About 30 minutes. No live-save check and no CI lifecycle run: the one balance effect is a caught springtail, at most a few `FOOD_LOAD`s per real hour against a daily intake of many loads (named in "Left out on purpose"). Two short `tools/perf.py` runs, one timing script, one screenshot or sprite sheet. No new-world grow runs, no extra seeds. Never fix a failing test by pinning another seed.

## Data model

None saved; save format unchanged.

- Runtime on the colony: `creature` (a `Creature` or None), `creature_rng` (`random.Random`), `creature_wait` (float sim s), counters `creatures`, `caught`, `chased`, `avoids` (ints, reset on load; stats only).
- `Creature` slots: `kind` str, `fx` float, `x` int, `y` int, `dir` int, `left` float, `state` str, `timer` float, `lift` float, `stem` int, `tried` set.

## Effects on other areas

- Runner, other modules, autostart: none.
- Simulation: searchers may catch a springtail (a prey load home), surface ants ahead of a beetle turn round, a ladybird reacts to ants; no change to food items, navigation or the grid. `col.rng` is untouched by spawning and moving (own stream); the catch roll is on the creature stream too.
- Drawing: one more blit a frame while a creature is in view.
- Director: two new event kinds; the alive check includes the creature.
- Saves: none.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (workflow, checks, no em dashes, no attribution in commits), `.claude/skills/build/SKILL.md`.
- Food books rule (grep decisions.md "books"): the caught springtail goes through the existing prey unload, counted once.
- Phase 11 block 2 rows in decisions.md (stems, `AP.point`, climber drawing on the left of the stem) and the plants rows (frame px, ground row).
- Light on the Pi: only `tests/test_creatures.py` and `tests/test_colony.py`; the rest on CI.

## Out of scope

- Threats, fights, alarm (phase 12); wind (block 4); the phase check (block 5).
- Creatures underground or in the nest.

## Left out on purpose

- Saving the creature: one passer at a time for a minute or two; a reload starting with none costs nothing.
- Creatures as cells or nav users: they walk the surface row only; the grid and nav stay unchanged.
- A live-save check: a caught springtail adds at most a few loads per real hour (0.35 of 2 to 4 creatures, half the touches caught).
- Open ladybird wings and a fade into the grass: extra sprites for a second of screen time.
- Ants chasing the ladybird by walking at it: the ant that reaches the stem is the chase; no new ant task.

## Decisions

- Looks: the four creatures as drawn on `docs/design/phase-11.png`, about 1.3x (owner, 2026-12-22). No new demo.
- One at a time, about 2 to 4 crossings per real hour, the director cuts to some; springtails hop and can be prey, woodlouse slow and ignored, ladybird up stems near aphids and chased off with no fight, ground beetle quick and avoided (owner, 2026-12-22).
- Provisional (overnight): kind weights 0.35 / 0.25 / 0.2 / 0.2; gap 900 to 1800 sim s, first 300 to 900; speeds and distances as in step 1; catch chance 0.5 within 2 cells for a resting springtail only, one roll per ant; ladybird stays 120 to 300 s, chased by a worker at its stem; beetle turns ants within 6 cells ahead; creatures not saved and on their own random stream; camera events `creature` and `chase` weight 5 at zoom 3; no live-save check. See `docs/owner-review.md`.

## Next blocks

- Block 4: wind (sway from cached frames, leaves and seed fluff drift and settle, settled leaves fade).
- Block 5: phase check (lifecycle and soak on CI, perf against the pre-phase numbers).

## Next steps

Review round 1: no blocking findings (`docs/plans/phase-11-block-3-review.md`). Next block: 4 (wind).

```
/clear
```
```
/model opus
```
```
/plan-next phase 11
```
```
pwsh scripts/run-block.ps1 -Phase "phase 11" -MaxBlocks 1 -OpusEffort medium
```
