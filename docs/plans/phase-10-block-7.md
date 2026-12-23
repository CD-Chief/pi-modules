# Phase 10 block 7: the phase check on CI (three worlds to 60 workers)

## Why

- Goal: the roadmap's "Done when" for phase 10 (`docs/roadmap.md`): "three seeded worlds grown to 60 workers show clearly different nests with irregular chambers; the dug area grows with the colony; lifecycle and soak pass." Blocks 1 to 6 built the rules; nothing yet grows whole nests and looks at them, because a grow run to 60 workers is too long for the Pi (blocks 1 and 5 left it for this block).
- Evidence: a run to 60 workers is about colony day 300 (fix 4's lifecycle run: 42 workers at day 250, 81 at day 400), about 2.6 M ticks at `--speed 1000` (0.1 sim s a tick, 864 sim s a colony day). The CI lifecycle job runs 6 M ticks within its 180 minute limit, so three such runs fit as a parallel matrix on CI. The stats already carry `dug`, `rooms`, `room_cells`, `workers`, `spurs`, `exits`, `pantry`, `backfills`; the save carries the cells and the room sites.
- How: a stop flag `--until-workers N` for headless runs, a standard-library-plus-pygame tool `tools/nests.py` that reads a save and its stats, draws a nest map and judges one world or compares several, and a manual CI job `nests` (matrix seeds 1, 2, 3, then a judge job over the three).
- Alternative: screenshots through `main.py --screenshot` after the run. Rejected as the main artifact: the director picks the view, so a shot may show the sky; a map drawn from the cells shows the whole nest every time. The tool still writes a zoom 1 shot of the founding entrance via `--camera` for the look.
- Risk: dispatch inputs come from the workflow file at the ref, so the new choice `nests` works with `gh workflow run checks.yml --ref dev`; if GitHub refuses the choice value because `main`'s file lacks it, the build writes the exact command for the owner. A seed may stall below 60 workers (the cap of ticks ends the run; the judge then says FAIL with the worker count, which is a finding, not a reason to change seeds).
- How we will know: unit tests on small synthetic worlds for every judge rule; the review reads the three CI runs (nests, lifecycle, soak).

Not a light plan: it adds a CI job and a tool (5 steps).

## Goal

One manual CI run grows seeds 1, 2 and 3 to 60 workers, uploads a nest map, a zoom 1 shot and a metrics file per seed, and judges them: different nests, irregular chambers, dug area growing with the colony. The lifecycle and soak jobs run on the same `dev` commit. The review judges all three runs; then phase 10 is done and the merge to `main` waits for the owner.

## Done when

- `python3 main.py --until-workers N ...` (headless, with `--ticks` as the cap) stops at the first stats flush where the colony's `workers` stat is N or more; with `--persist` the save is written on exit as today. Without the flag nothing changes.
- `python3 tools/nests.py measure DATA_DIR --out DIR` writes `DIR/nest.png` (the world's cells, 1 px a cell, soil by layer, open cells light, rooms tinted by shape, the founding chamber and exits marked) and `DIR/nest.json` (metrics, below), and prints one line of metrics.
- `python3 tools/nests.py judge DIR1 DIR2 DIR3` prints one PASS or FAIL line per check and exits 1 if any fails:
  - `workers`: each world reached `WORKERS_MIN` 60.
  - `irregular`: in each world every finished grown room (`seed` key present) fills under `FILL_MAX` 0.90 of its bounding box, and the grown rooms' heights (rows of the box) are not all the same.
  - `different`: for every pair of worlds, the open nest cells, shifted so the founding entrance column is 0 and the surface row of that column is 0, overlap with Jaccard under `JACCARD_MAX` 0.5; and the pair differs in room count or in the room shape sequence.
  - `grows`: in each world's stats, `dug` at the first row with workers at or past 20, 40 and 60 strictly rises, and `room_cells` at 60 is at least `ROOM_GROW` 1.5 times that at 20.
- Metrics in `nest.json`: seed, workers, colony day, dug, room_cells, rooms (finished), shapes (list of shape or "old"), fill per grown room, spurs, exits, pantry, backfills, dug per worker, and the `dug` and `room_cells` rows at 20, 40 and 60 workers.
- CI: `workflow_dispatch` job choice `nests` (input `ticks` used as the cap, default for this job 4,500,000 through a new input `until_workers`, default 60); job `nests` with `strategy.matrix.seed: [1, 2, 3]`, `fail-fast: false`, `timeout-minutes: 180`, runs main.py then `tools/nests.py measure`, uploads `nests-<seed>-<run>` (the map, the shot, nest.json, stats); job `nests-judge` (`needs: nests`, `if: always()`) downloads the three and runs `judge`.
- pyflakes clean; `tests/test_nests_tool.py` and `tests/test_recorder.py` pass; CI push run green.

## Steps

1. Stop at a worker count (`main.py`, `tests/test_recorder.py`).
   - `--until-workers N` (int, default 0: off). `Recorder.run_ticks(n, dt, until=None)`: after each `flush()`, if `until` is given and returns True, stop. main passes `until=lambda: module.stats().get("workers", 0) >= N` only when N > 0 (the module's flat stats carry `workers`; if not, read `module.colony.stats()["workers"]` and say which in the commit). Stats are built once per flush already; do not call `stats()` every tick.
   - Test: a stub module whose `workers` stat rises; the run stops at the first flush past N and well before the tick cap; without the flag it runs every tick.
   - Check: `python3 -m pyflakes main.py tests/test_recorder.py`; `timeout 300 python3 -m pytest -q tests/test_recorder.py`.

2. Nest metrics and map (`tools/nests.py`, `tests/test_nests_tool.py`).
   - `load(data_dir)`: `runner.savefile.read(path, lambda d: (state.restore(d), state.end_of(d)))` on `DATA_DIR/antfarm/save.json`, as `modules/antfarm/__init__.py` does (add the repo root to `sys.path` as the other tools do, if they do; otherwise as `tools/perf.py` does); stats rows from `DATA_DIR/antfarm/stats.jsonl` with `tools/lifecycle.load` (reads rotated parts).
   - `metrics(world, colony, rows)`: the fields of Done when. Open nest cells: `world.cells == TUNNEL` (below the surface). Room fill: cells of the room that are open over its bounding box area. Entrance column: `WK.entrance_x(nest)`.
   - `draw_map(world, colony, path)`: a pygame Surface of `GRID_W x GRID_H` from a numpy colour table on `world.cells` (`pygame.surfarray.blit_array`, no per-cell Python loop), then rooms tinted (gallery, hall, pantry, old) and marks for the founding chamber and exits; saved with `pygame.image.save`. Colours from `modules/antfarm/palette.py` where it has them.
   - `measure` subcommand writes nest.png and nest.json and prints a metrics line.
   - Tests: a world from `World` with a few rooms carved by hand into a small colony stub (no grow run): fill below 0.9 for a lobed room and 1.0 for a rectangle; the metrics rows at 20, 40, 60 from a stats list; the map file is written with the world's size. Use the smallest real objects that work; no sim run longer than a few hundred ticks.
   - Check: `python3 -m pyflakes tools/nests.py tests/test_nests_tool.py`; `timeout 300 python3 -m pytest -q tests/test_nests_tool.py`.

3. The judge (`tools/nests.py`, `tests/test_nests_tool.py`).
   - `judge` subcommand over two or more DIRs reading nest.json and the shifted open cells (store them in nest.json as a sorted list of `[dx, dy]`, or in a small `cells.npy`; pick the smaller, say which).
   - Constants at the top as in `tools/lifecycle.py`: `WORKERS_MIN` 60, `FILL_MAX` 0.90, `JACCARD_MAX` 0.5, `ROOM_GROW` 1.5. One PASS or FAIL line per check with the numbers; exit 1 on any FAIL; exit 2 with fewer than 2 worlds.
   - Tests: each rule passes and fails on hand-made metrics (two identical worlds fail `different`; a rectangle room fails `irregular`; flat `dug` fails `grows`; 59 workers fails `workers`).
   - Check: as step 2.

4. CI job (`.github/workflows/checks.yml`).
   - Add `nests` to the `job` choice and an input `until_workers` (default "60"). Job `nests`: `if: github.event_name == 'workflow_dispatch' && inputs.job == 'nests'`, same container and packages as `lifecycle`, checkout `inputs.ref`, matrix seed 1, 2, 3, then:
     `python3 main.py --seed ${{ matrix.seed }} --new-world --persist --ticks ${{ inputs.ticks }} --until-workers ${{ inputs.until_workers }} --speed 1000 --data-dir nest-data`,
     `python3 main.py --seed ${{ matrix.seed }} --persist --ticks 1 --data-dir nest-data --camera 1,<entrance x>,<surface y> --screenshot nest-out/shot.png` (the entrance from `tools/nests.py measure` printing it, or a `camera` subcommand that prints `Z,X,Y`; the builder picks the simpler and says which),
     `python3 tools/nests.py measure nest-data --out nest-out`, upload `nest-out` and the stats as `nests-${{ matrix.seed }}-${{ github.run_number }}`, retention 14 days.
   - The `ticks` default stays 6,000,000 (lifecycle); the nests job uses `inputs.ticks` as its cap, so the build dispatches it with `-f ticks=4500000`.
   - Job `nests-judge`: `needs: nests`, `if: always() && inputs.job == 'nests'`, downloads the three artifacts (`actions/download-artifact@v4`, `pattern: nests-*`), runs `python3 tools/nests.py judge <the three dirs>`.
   - The `tests` job and lint must still run on push only; nothing in this step changes them.
   - Check: `python3 -c "import yaml"` is not guaranteed on the Pi; read the file back and check indentation by eye; the CI push run shows a parse error at once if any.

5. Docs, push, start the phase runs.
   - `docs/decisions.md` rows (the judge numbers, the flag, provisional), `docs/status.md`, `docs/owner-review.md` (build note if any choice changed), Next steps in this plan. Push `dev`.
   - Start, without waiting: `gh workflow run checks.yml --ref dev -f ref=dev -f job=nests -f ticks=4500000 -f until_workers=60`, `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`, `gh workflow run checks.yml --ref dev -f ref=dev -f job=soak`. Note the three run ids (`gh run list --branch dev --limit 6`) and the push run id in status. Wait once for the push run (tests) as the workflow says; do not wait for the three long runs: the review judges them.
   - If dispatch with `job=nests` is refused, write the exact commands to `docs/owner-todo.md` and `docs/owner-review.md` and go on.

## Live-save check

None: no balance change (a CLI flag, a tool, a CI job).

## Time budget

No headless grow run on the Pi. The only runs on the Pi are the two test files (a few seconds of sim each). No `tools/perf.py` (no drawing or tick change). The three grow runs, the lifecycle and the soak run on CI, started by the build and judged by the review. Never pin another seed to make a judge rule pass: a failing world is a finding.

## Data model

None in the save. New files: `nest.json` per world (CI artifact only), as in Done when.

## Effects on other areas

- Runner: `main.py` gains one flag; default behaviour unchanged (`--until-workers 0`).
- CI: one manual job pair; push runs unchanged.
- Performance, autostart, the live farm: none.

## Skills and rules the builder must load and keep

- CLAUDE.md (no em dashes, plain commit messages, no attribution lines; checks per step only on the step's test files).
- `.claude/skills/build/SKILL.md`.
- Tools stay standard library plus pygame and numpy (already used); no new dependency.

## Out of scope

- Changing any digging rule or number because a world fails the judge: that is a fix block after the review.
- Merging `dev` into `main` (owner).
- Deploying to the live farm.

## Left out on purpose

- A judge of "looks like a real nest" beyond fill and difference: looks are the owner's call on the maps and shots.
- Running the grow worlds on push: about two hours of runner time each push.
- A fourth or fifth seed: the roadmap names three.

## Decisions

- Judge numbers `WORKERS_MIN` 60, `FILL_MAX` 0.90, `JACCARD_MAX` 0.5 (aligned at the founding entrance), `ROOM_GROW` 1.5 and dug rising at 20, 40, 60 workers; tick cap 4.5 M; seeds 1, 2, 3; a map drawn from the cells as the main artifact plus one zoom 1 shot. Provisional (overnight); recorded in `docs/owner-review.md`.

## Next blocks

None in phase 10. After the review: phase 10 done, merge waits for the owner; then phase 11 block 1 (shrubs with roots).

## Next steps

Review done (round 2): no blocking findings. Phase 10 is done; the merge to `main` waits for the owner. Open owner decisions: the judge loosened to Jaccard 0.6 (`docs/owner-review.md`), the phase 9 lifecycle "levels off" rule.

Next block: phase 11 block 1 (shrubs with roots).

```
/clear
```
```
/model opus
```
```
/plan-next 11
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-11-block-1.md -OpusEffort medium
```
