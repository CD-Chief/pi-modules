# Phase 19 block 1: crossing entrances

## Why

- Goal (owner, 2026-12-31): ants wandering on the surface walk over an entrance, down one wall and up the other, instead of stopping there. Ants going home or out keep using it as now.
- Evidence, today, on a copy of the farm's save (80 workers, founding mouth x 542 to 547, extra exit x 480 to 489), 1200 sim s: of 840 arrivals of wandering ants (`search`, `trail`, `dump`) 0 crossed, 838 turned back and 2 went in.
- Cause 1: a searcher below the ground becomes `out` (`workers._run_forage`). Its field leads to the nearest ground, usually the side it came from, and its heading is then turned away from the mouth. A cleaner in `dump` does the same.
- Cause 2: trail is only laid above ground, so a follower at the rim finds no scent ahead and turns round in place (`Ant.follow`).
- Evidence, prototype of this plan, same save and length: 517 of 522 arrivals crossed (search 313 of 318, trail 191 of 191, dump 13 of 13), at both mouths, and a path was found every time. Making a path takes 2.1 ms (3.8 ms at most), about once in 2 sim s. Food in 0.992 against 1.051, workers 79 in both, tick 5.6 ms against 5.3: one run each, so these differences are not proven to be more than noise.
- Alternative: nav fields to the far side of each mouth. Rejected: one full-map field per mouth and side, rebuilt while ants dig, and a field cannot make an ant dip down the wall first.
- Risk: an ant stuck in a mouth, which would also hold up the storm plug. So the path is checked at each step, and dropping it falls back to today's behaviour.

## Goal

A wandering ant that reaches an open entrance climbs down the near wall a few rows, crosses the back wall, climbs up the far wall and goes on in the same direction with the same trip.

## Done when

- `tools/crossings.py` on a copy of the farm's save: at least 90 percent of the wandering arrivals cross, at each entrance.
- Homecoming ants still go in, and foragers still come out and head away from the mouth.
- A searcher deep in the shaft still walks out as task `out`.
- When the way is blocked, or the ant is called home, it stops crossing and is never stuck.
- A save made in the middle of a crossing loads and the ant finishes it; older saves load.
- CI is green on `dev` (known fails in `docs/status.md` aside).

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm tools tests/<file>` and `timeout 300 python3 -m pytest -q <the files named in the step>`.

1. **The path.** New `modules/antfarm/crossing.py` (no pygame), `config.py`, `ants.py`, `state.py`, new `tests/test_crossing.py`.
   - `mouth_at(nest, x)`: `(x0, x1, keep)` of the founding mouth (only when `nest.opened`) or an open exit (`nest.open_exits()`) with `x0 - 1 <= x <= x1 + 1`, else None.
   - `plan(col, a)`: the cells to walk, or None.
     - `rim = max(surface[x0 - 1], surface[x1 + 1])`. None when `a.y > rim + CROSS_DEEP`.
     - Near side: the rim closer to the ant. The far side is the other one.
     - Row `r = rim + rng.randint(*CROSS_DIP)`, with `col.rng`. On that row take the longest run of walkable cells at or below the surface within 4 columns of the mouth. Its two ends are the near and the far wall cell.
     - Three legs: ant to near wall cell, to far wall cell, to the first column outside `keep` on the far side at `surface - 1`. Without a run or a leg: None.
     - A leg is a Dijkstra search with `heapq` over `ants.moves`, cost 10 straight and 11 diagonal (so a level row is walked straight, not in zigzag), inside the box `keep[0] - 4 .. keep[1] + 4`, `rim - 8 .. rim + 8`.
   - `begin(a, col)`: sets `a.over` to the path as a list of `[x, y]`; False when there is none.
   - `walk(a, dt, col)`: True while the ant is crossing. Drops the first cell once the ant is on it, then calls `a.walk_to` for the next one. Sets `a.over = None` and returns False when the path is finished, the next cell is more than one step away, or `walk_to` returns None before the ant is there.
   - `Ant.over` (slot, None). `state.py`: `ANT_DEFAULTS` `"over": None`, `SHIFT_PAIRS["ant"]` gets `"over"`.
   - Tests: a path over the founding mouth and over an exit from both sides (each cell a legal move, dips at least one row below the rim, ends outside the keep on the other side); no path from deep in the shaft, over a planned exit, or with the mouth plugged; the save round trip with a path; a save without the key. Run `tests/test_crossing.py` and `tests/test_migrate.py`.
2. **Who crosses.** `workers.py`, `tests/test_crossing.py`.
   - `_run_forage`, task `search`: `_hungry_out` first, as now (it sends the ant home). Then, while `CX.walk` is True, only the trip timer runs (at 0 the ant goes home) and nothing else happens: no food, trail or stem checks. An ant that is not above ground and carries nothing tries `CX.begin`; only when that fails it becomes `out` as today.
   - `_run_trail`: the same while crossing. Before `a.follow`: an ant above ground in the column just outside a mouth (`x0 - 1` or `x1 + 1`) whose heading points into it starts a crossing. When the path ends where the trail is below `PHER_SENSE` it becomes a searcher (`_lost`), else it follows on.
   - `_run_clean`, task `dump`: the same as `search`, without the hunger check and with its timer standing still, since refuse is only dropped above ground. In a shelter or behind the rain plug it goes to `corner` as now, never across.
   - `update`: beside the `a.stand = None` line, `a.over = None` for any task but `search`, `trail` and `dump`. This covers recall, alarm, prey, rescue and going home in one place.
   - `a.side` stays as it is: the forager keeps its favourite side for its next trip.
   - Tests: a searcher from each side of each kind of mouth comes out on the other side, still `search`, with its trip timer and its heading outward; a follower with trail on both sides still follows, one without becomes a searcher; a dumper crosses with its refuse; a mouth plugged half way and a recall half way both end the crossing and the ant gets home; an ant with task `home` goes in; `test_searcher_walks_out_of_the_shaft` and `test_forager_leaving_a_mouth_heads_away_from_it` pass unchanged. Run `tests/test_crossing.py` and `tests/test_forage.py`.
3. **Tool, check, push.** New `tools/crossings.py`, `tests/test_crossing.py`, README (tools list), `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - `tools/crossings.py SAVE [--limit 900] [--json PATH]`, after `tools/worms.py` (`raids.restore`: seasons off, dry weather, the save is never written).
   - How it counts, after each tick: a mouth's zone is `x0 - 1 .. x1 + 1`, less than 7 rows below the surface. An arrival is an ant that was above ground outside every zone the tick before; keep its side and its task. It ends when the ant leaves the zone: `crossed` (above ground, other side), `back` (above ground, same side) or `in` (below ground).
   - It prints those three per mouth and task, the share crossed of the wandering arrivals per mouth, food in and used, workers before and after, tick mean and worst.
   - Test: the tool runs on the test save for a few ticks.
   - One run on a scratch copy of `/home/pi/farm-data/antfarm/save.json`; it takes about a minute. Below 90 percent at either mouth: look for the cause, do not lower the number.
   - One screenshot of an ant on the wall of a mouth into `.screenshots/phase-19-block-1/`.
   - Owner to-do (device check): on the farm, after the next update, watch both entrances for a few minutes; wandering ants should cross, and none should stand still in a mouth.
   - Push `dev`, wait once for the CI push run.

## Time budget

One headless run on the Pi, about a minute (`tools/crossings.py`). No perf run: the tool prints tick times, and drawing does not change. No CI lifecycle run: no food, growth or lifecycle rule changes, and food in is read from the tool.

## Data model

Save format 1, additive:

| Where | Key | Default | Meaning |
| --- | --- | --- | --- |
| ant | `over` | None | cells `[x, y]` still to walk to get across an entrance, next one first |

Constants (`config.py`):

| Constant | Value | Meaning |
| --- | --- | --- |
| `CROSS_DIP` | (1, 3) | rows below the rim an ant climbs down, drawn per crossing |
| `CROSS_DEEP` | 4 | deeper than this below the rim an ant walks out as before |

## Effects on other areas

- Foraging: searchers now reach both sides of an entrance on one trip. Compare food in and used with the numbers in Why.
- Random draws: each crossing draws from `col.rng`, so a seeded run differs from before. A test that fails because of it gets its cause fixed, not another seed.
- Storm plug: `shelter.everyone_in` waits for ants in a mouth. Recall sends searchers, followers and dumpers home, which ends a crossing.
- Camera, captions, runner, autostart: none. The tasks keep their names, so an ant crossing still reads "searching for food".

## Skills and rules for the builder

- Skill `build`; no topic skill applies.
- CLAUDE.md: work on `dev`, light checks only, no attribution in commits, no em dashes, the farm's data never goes to GitHub.

## Out of scope

- Phase 19 block 2 (real food in the nest) and block 3 (breaking food down): planned later, each on its own.
- Guards at the entrances (phase 20 block 1); they must not block the crossing.

## Left out on purpose

- Test workers (`--test-workers`): they walk at random and have no trips.
- Ants in alarm, attacking or fetching help: they have a goal and use their own fields.
- Trail scent inside the mouth: it would leak into the shaft (decision of 2026-12-09, phase 5 block 2).
- A chance to turn back or go in at the rim: the owner wants them to cross.
- A `crossings` number in the farm's stats: the tool answers it.

## Decisions

- Owner, 2026-12-31: the roadmap text is approved, there is no look to choose (so no demo), and only this block is planned.
- Planner: a short path per ant instead of nav fields (see Why); a dip of 1 to 3 rows, drawn each time, so the ants do not all take the same line; cleaners carrying waste cross too, since they wander on the surface the same way.

## Next steps

Block 1 is reviewed with no blocking findings. Next is block 2 (real food in the nest); its looks need the owner's approval, so an unattended run with `-NoQuestions` stops at the questions.

```
/clear
```
```
/model opus
```
```
/plan-next phase 19
```

Or unattended, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 19" -MaxBlocks 1 -OpusEffort medium
```

Detached, no questions:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 19" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-19.log 2>&1 &
```
