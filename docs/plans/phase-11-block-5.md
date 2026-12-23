# Phase 11 block 5: the phase check

## Why

- Goal: the roadmap's "Done when" for phase 11 (`docs/roadmap.md`): shrubs with roots, ants climb to aphids and milk them, creatures and blowing leaves now and then, lifecycle and soak still pass, CPU and memory no higher than before (owner 2026-12-22: up to 10 percent more CPU or draw time is allowed; past that, cut the feature back).
- Evidence: blocks 1 to 4 are built and reviewed (review files round 1 clean each). Block 4's perf in wind is over the rule (draw2 2.93 to 3.74 ms, +27 percent; CPU 11.54 to 13.51, +17 percent; `docs/plans/phase-11-block-4-review.md` finding 1). The build showed the cost is the leaves forcing a full compose and blit every frame, not the sway builds. Block 3 left three planned tests unwritten (review finding 2). No lifecycle or soak run has been judged on the phase's last code.
- How: cut the leaf cost by moving leaves on a fixed step (5 a second) instead of every frame, write the three missing tests, measure the whole phase against the pre-phase commit fa8c6ba in rain and in wind, start lifecycle and soak on CI for the review to judge, and write the phase summary for the owner's merge.
- Alternative: fewer leaves (`DRIFT_MAX` 4) keeps every frame a redraw while any leaf is in the air, so it barely helps; dropping leaves goes against the approved look. The step keeps the look (8 leaves) and cuts redraws about fourfold.
- Risk: leaves at 5 steps a second may look jerky on the device; the step is one config line (device check). The lifecycle run's levels rule already failed before the phase (33 percent, run 51279644889; open owner item), so the review judges it against that, not as new.
- How we will know: `tests/test_wind.py` and `tests/test_creatures.py` pass; perf numbers in `docs/decisions.md` against fa8c6ba; the review reads the CI push, lifecycle and soak runs.

Not a light plan: 5 steps.

## Goal

Phase 11 meets its load rule or records why not, its loose test ends are closed, and the lifecycle and soak runs on the final `dev` code are started on CI. After the review, phase 11 is done and the merge to `main` waits for the owner (as phase 10's does).

## Done when

- `Drift.step` moves items in the air only when at least `DRIFT_STEP_S` (0.2 real s) has passed since the last move, by the whole elapsed time (capped at 0.2 s as today), and returns False between moves unless a fade step changed; spawning keeps its own timing. A test with a fake clock shows: at 30 calls a second with leaves in the air, `step` returns True on about 5 of 30 calls, and a leaf still covers the same distance per real second (within 5 percent) as before the change.
- `tests/test_creatures.py` has the three tests the block 3 plan listed: a caught springtail unloads into the store with `food_in` counted once; the director drops the creature shot once the creature is gone; a ladybird is chased by a worker climbing its stem (`task` climb, `perch` the stem).
- Perf (`tools/perf.py --save tests/data/save-400x240.json.gz --warm 0`) in rain and in wind on fa8c6ba and on the head, numbers in `docs/decisions.md`; draw1, draw2 and CPU within 10 percent of fa8c6ba in both, or the gap recorded with the levers tried.
- Lifecycle and soak dispatched on CI on the pushed head, run ids in `docs/status.md` (the build does not wait for them).
- `docs/status.md` has a phase 11 summary (what is built, open minors, device checks, merge waiting for the owner); `docs/owner-todo.md` lists the phase 11 device checks; roadmap phase 11 notes "built, phase check in review".
- pyflakes clean on the changed files; CI push run green.

## Steps

### 1. Leaves on a fixed step (`modules/antfarm/config.py`, `modules/antfarm/wind.py`, `tests/test_wind.py`)

- Config: `DRIFT_STEP_S = 0.2` (real s between two leaf moves; comment: provisional overnight, phase 11 block 5, cuts full redraws in wind).
- `Drift.step`: keep `self.last` as the time of the last move. If `now - self.last < DRIFT_STEP_S` (and `self.last` is set), skip moving items in the air; still run the fade check of settled leaves (a fade step change still returns True) and the spawn timer as today. On a move, `dt = min(0.2, now - self.last)` as today, then set `self.last = now`. The wobble (`it[4]`, `sin`) uses the same dt, so it is step-rate independent as before; if the builder finds the `+= sin(...) * 0.4` line is per call and not per dt, scale it by `dt / DRIFT_STEP_S` so the wobble size stays as it looks now at about 5 moves a second, and say so in the commit.
- The renderer needs no change: a False return already skips the redraw (`render.py` near line 648). Check that nothing else forces a redraw each frame while leaves are in the air (the "leaf leaving the view forces one redraw" rule stays inside `step`).
- Tests (`tests/test_wind.py`): the two cases of Done when (True on about 5 of 30 calls a second; distance per real second the same within 5 percent against a step of 1/30 s with `DRIFT_STEP_S` set to 0 by monkeypatch); existing drift tests still pass (if one counts moves per call, give it calls 0.2 s apart and say which in the commit).
- Check: `python3 -m pyflakes modules/antfarm/wind.py modules/antfarm/config.py tests/test_wind.py`; `timeout 300 python3 -m pytest -q tests/test_wind.py`.

### 2. The three missing creature tests (`tests/test_creatures.py`)

- Prey books: a springtail caught by a worker (use the existing `test_catch` set-up with the roll forced to a catch), then walk that ant home or place it at the nest entrance with `carrying` "prey" and call the unload path the code uses (the one `FD.take` prey uses; read `workers.py` for its name); assert the store rose by one load (`FOOD_LOAD`, or `prey_left` when set) and `food_in` rose once, not twice.
- Director drop: start a creature, emit its `creature` event to a director (the `test_director_alive` set-up), end the creature (`col.creature = None` through the code's own leave path), and assert the director's alive check for that shot is False and the director moves off it on its next update.
- Climbing chaser: a ladybird waiting on its stem and a worker with `task` climb and `perch` that stem index; one `CR.step` sets the ladybird to fly, counts `chased` once and emits `chase`.
- No sim runs longer than a few hundred ticks; tests use the existing fixtures.
- Check: `python3 -m pyflakes tests/test_creatures.py`; `timeout 300 python3 -m pytest -q tests/test_creatures.py`.
- If a test shows a real bug, fix the cause in the code in this step and say so in the commit; do not loosen the test.

### 3. Phase perf against the pre-phase commit (no code; `docs/decisions.md`)

- Base: `git worktree add <scratch dir>/base fa8c6ba` (the plan commit of block 1, code as at the end of phase 10). Run from the base worktree, then from the head, one run at a time, nothing else heavy running:
  `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json .screenshots/phase-11-block-5/<base|head>-rain.json`, and the same with `--weather wind` (`<base|head>-wind.json`). Four runs of about a minute each; these are perf runs, not the block's one headless sim run.
- Record one row in `docs/decisions.md`: tick med, draw1 med, draw2 med, CPU, RSS for the four runs, with the percent change of head against base for draw1, draw2 and CPU in each weather.
- If wind is still over 10 percent on draw2 or CPU: try `DRIFT_STEP_S` 0.3 once (one more wind run), keep whichever is closer to the rule, record both. Do not cut leaves or sway further; the rest goes to the owner as a decision (step 5). If rain is over 10 percent, record it with the per-block numbers already in `docs/decisions.md` (blocks 1 to 4) as the trail; no new lever in this block.
- Remove the worktree after (`git worktree remove <scratch dir>/base`).

### 4. Push and start the phase runs on CI (`docs/status.md`)

- Push `dev` (`git push origin dev`), wait once for the push run (`gh run list --branch dev --limit 3`, `gh run watch <id> --exit-status`); fix failing tests at most twice (fix the cause, never pin another seed).
- Then dispatch, without waiting: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` and `gh workflow run checks.yml --ref dev -f ref=dev -f job=soak`. Write the push run id and both dispatched run ids in `docs/status.md`.
- If dispatch is refused, write the two commands in `docs/owner-todo.md` and `docs/owner-review.md` and go on.

### 5. Phase summary (`docs/status.md`, `docs/roadmap.md`, `docs/owner-todo.md`, `docs/owner-review.md`, `docs/decisions.md`)

- `docs/status.md`, phase 11 section: one paragraph: what the phase built (shrubs and roots, aphids and climbing, creatures, wind), saved keys added (block 2's ant and colony keys, read with defaults), the perf table of step 3 in one line, the CI run ids, the open minors from the four reviews (one line each: draw2 noise in block 1, climbs 16 percent of trips, beetle turns same-way ants, wind perf, no in-world creature or climber screenshot), and "merge to `main` waits for the owner, after phase 10's". Keep the page under 500 words: shorten older phase 11 bullets into that paragraph rather than adding to them.
- `docs/roadmap.md` phase 11: add one line "Built (blocks 1 to 4), phase check block 5; merge waits for the owner."
- `docs/owner-todo.md`: one phase 11 device check list: sapling crown behind tall grass (zoom 1 and 2), a climber on its blade and a milking drop, each creature kind seen once in the world, leaves in wind look smooth enough at 5 steps a second (`DRIFT_STEP_S`), CPU in wind on the device; plus the merge command for the owner (`git checkout main && git merge --no-ff dev -m "Merge dev into main"`, after the review and the phase 10 merge).
- `docs/owner-review.md`: append the entry for this block's provisional choice (Decisions), and, if step 3 leaves wind over the rule, the question "accept the wind cost or cut leaves or sway" with the numbers and the levers (`DRIFT_STEP_S`, `DRIFT_MAX`, `SWAY_FRAMES`).
- Check: none (docs only); read status.md back for length and for stale "Next:" lines.

## Live-save check

None: no balance change (food, growth, lifecycle are untouched; the drift step is drawing only).

## Time budget

About 30 minutes. No headless sim run on the Pi beyond the perf runs of step 3 (four or five runs of about a minute, `tools/perf.py`, because step 1 changes draw cost). No grow runs, no extra seeds. CI lifecycle and soak are started by the build and judged by the review; the build waits only for the push run.

## Data model

Config only: `DRIFT_STEP_S = 0.2`. No save change, no stats change.

## Effects on other areas

- Renderer: fewer full redraws in wind while leaves are in the air; the look of leaves moves at 5 steps a second instead of the frame rate. Calm and rain are unchanged.
- Runner, other modules, autostart: none.

## Skills and rules the builder must load and keep

- CLAUDE.md Checks and Workflow (pyflakes plus only `tests/test_wind.py` and `tests/test_creatures.py` on the Pi; push `dev`, wait once for CI).
- No em dashes in docs or comments; plain commit messages without attribution.
- Drawing stays off the sim: no colony random draws, nothing saved.
- Never fix a failing test by pinning another seed.

## Out of scope

- The beetle turning same-way ants (block 3 finding 1): a behaviour change, minor, left for the owner.
- Climbs per trip 16 percent against the limit of 10 (block 2): provisional, owner item.
- The lifecycle levels rule (halves): open owner item from phase 9 fix 4.
- Merging to `main`: the owner does it.

## Left out on purpose

- `DRIFT_MAX` lower: every frame with a leaf in the air would still redraw, so it saves little.
- `SWAY_FRAMES` 2: block 4 showed the sway step changes nothing; the leaves are the cost.
- An in-world screenshot of a creature or climber: rare events need a long run; device check instead.
- A new grow run on the Pi: the CI lifecycle run covers it.

## Decisions

- Leaves move on a fixed step of 0.2 real s (`DRIFT_STEP_S`), about 5 moves a second, to bring wind under the 10 percent load rule while keeping the approved 8 leaves; one more try at 0.3 if still over; past that the owner decides. Provisional (overnight); no demo (motion rate only, the look of each leaf is unchanged); see `docs/owner-review.md`.

## Next blocks

- None in phase 11. After the review: the owner merges phases 10 and 11 to `main`; phase 12 starts only when the owner asks (`docs/status.md` Next).

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-11-block-5.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-11-block-5.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-11-block-5.md -OpusEffort medium -NoQuestions > .run-block/phase-11-block-5.log 2>&1 &
```
