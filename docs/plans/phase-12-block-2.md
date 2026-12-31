# Phase 12 block 2: queen and brood (laying, cleaning, tenders, a callow coming out)

## Why

- Goal: the farm looks alive close up (owner, 2026-12-23, roadmap phase 12). Block 2 is the queen and the brood. Look approved by the owner, 2026-12-23: `docs/design/phase-12-block-2.gif` (still `phase-12-block-2-still.png`, drawn by `docs/design/phase-12-anim-sheet-2.py`): queen laying (gaster draws in twice, tip dips, an egg set down); queen cleaning (front leg over the antenna, head dip); tenders grooming her at gaster and head, out of step; a callow coming out (a nurse bites the cocoon's end, the pale head shows, it pulls out a little at a time with legs kicking, the empty case stays, it stands finding its feet, then only the antenna moves; about 6 s); the director cuts to a hatching now and then, with a cooldown, not to every one.
- Evidence: the queen shows her two side frames only; she stands still through `LAY_S` (6 to 10 s) and the egg just appears. Court tenders twitch one frame every `GROOM_S` (`workers._run_court`). A hatch (`Colony.hatch`) turns a pupa into a worker and a `case` item in one tick, and the new worker walks off at once; the `hatch` director event fires on every hatch and the cut lands after the current hold (20 to 30 s), long after anything happened.
- How: the same draw-only path as block 1. Queen pose grids and a callow side set in the sprite bank, built from the sheet's pixel edits; `poses.py` gains the queen's cleaning, the laying frames (read from the queen's own `timer`, no state), a looping tend sequence for court tenders, a nurse `tear` entry, and the emergence frame (read from the new ant's `emerge` countdown). One small sim change makes the emergence honest: a new worker stands still for `EMERGE_S` (6 s) after it hatches, so it is still there while it comes out. The director's hatch cut gets a cooldown and cuts in at once (preempt), so the shot lands while the callow is coming out.
- Alternative: a draw-only emergence with no hold. Rejected: the new worker walks off in the first tick, so the callow would come out of a cocoon while the real ant is already elsewhere. A nurse that walks to the cocoon as a sim task: rejected (a new task, timings, live-save check) for a look.
- Risk: (1) the 6 s hold shifts the colony rng sequence after each hatch, so a seeded test that counts steps after `col.hatch` may move: fix the cause (a test that needs a free ant at once sets `a.emerge = 0`), never pin another seed. (2) Draw cost: the queen frame, tenders and an emergence each force a blit rebuild on frame change; only in view, frames last at least 0.13 s; perf in step 5. (3) A refuse carrier takes the case within the 6 s: the emergence then draws its own case (the item is hidden only while the emergence runs), so nothing breaks.
- How we will know: `tests/test_queen_poses.py` and `tests/test_emerge.py` pass; CI push run green; perf within 10 percent of the block 1 numbers; a zoom 4 screenshot strip of the queen's chamber made with the game's renderer.

Not a light plan: 5 steps, a sim change and drawing in the hot path.

## Goal

The queen cleans an antenna now and then while she rests, and her gaster draws in twice and the tip dips just before each egg. Court tenders groom her with head bobs, each out of step with the others. A new worker comes out of its cocoon over about 6 s where it hatched: the cocoon first, a nurse nearby biting at it, the pale head showing, the callow pulling out with legs kicking, the empty case left behind, the callow finding its feet and moving its antenna, then walking off. Now and then the director cuts in to watch one.

## Done when

- `SpriteBank.queen_pose[name]` holds a `side_views` dict for each of `q_c1`, `q_c2`, `q_cdip`, `q_sqz`, `q_tip` (22 x 8 like the queen side sprite, each differs from `QUEEN_SIDE_FINE_TEXT[0]`); `SpriteBank.callow_side[name]` holds `side_views` for `base`, `walk2`, `up` in the worker callow colours. `sprite_for(queen, "q_c1")` returns the queen pose surface; a worker pose name on the queen and a queen pose name on a worker are ignored (today's sprite); block 1 tests pass.
- `poses.queen_frame(q, now, state, rng)`: laying frames during the last `LAY_PULSE` (1.27 s) of a standing lay (`task == "lay"`, `timer >= 0`), cleaning `Q_CLEAN` now and then while `task == "rest"` and standing (rate `QPOSE_RATE`), None otherwise and always for a winged, dead or back-wall queen.
- Court tenders standing in their slot facing the queen show `TEND` (looping, 4.0 s) from a per-tender random offset; the entry ends when the tender moves or leaves `court`.
- A worker with `emerge > 0` stands still (no `WK.update` work, no colony rng draws) and counts it down; `Colony.hatch` sets `emerge = EMERGE_S` (6.0) on born workers; test workers and loaded saves without the key have 0. `poses.emerge_frame(a)` gives the stage, the px shown and the callow frame for `EMERGE_S - a.emerge`, matching the sheet's `emerge_frame` at 15 fps.
- The renderer draws, for a worker with `emerge > 0` in view: the cocoon (tearing), then the case behind its tail with the callow's front `out` px showing, then the whole callow (`walk2`/`base` kicking, then `base`/`up`); the hatch's real `case` item is hidden while that runs. The nearest eligible standing worker on the same row within `NURSE_CELLS` on the callow's head side, if any, gets a `tear` entry (gdown bobs while tearing, facing the callow).
- `Colony.hatch` emits `hatch` with the new ant only when `HATCH_CAM_S` (900 sim s) has passed since the last one it emitted; `hatch` is in `CAM_PREEMPT`.
- A still scene adds no redraws (sig unchanged); pyflakes clean; the two new test files pass; CI push run green; `tools/perf.py` draw1 and draw2 within 10 percent of block 1 (draw1 3.481, draw2 3.587 ms) or the rise recorded; screenshots in `.screenshots/phase-12-block-2/`.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/test_queen_poses.py tests/test_emerge.py` and the one test file the step names (`timeout 300 python3 -m pytest -q <file>`). Step 1 also runs `tests/test_poses.py` and `tests/test_sprites.py`, which it must not break.

1. **Queen and callow sprites.** Files: `modules/antfarm/sprites.py`, `tests/test_queen_poses.py` (new).
   - Build at module level from `QBASE = parse(QUEEN_SIDE_FINE_TEXT[0])` with `edit_grid`, copying the sheet's cell lists verbatim (approved look): `Q_TIP` (the sheet's `Q_DIP`, gaster tip down), `Q_SQZ`, `Q_C1`, `Q_C2`, `Q_CDIP` (the sheet's `Q_DIPHEAD`); `QUEEN_POSE_GRIDS = {"q_tip": ..., "q_sqz": ..., "q_c1": ..., "q_c2": ..., "q_cdip": ...}`. `CALLOW_GRIDS = {"base": WORKER_SIDE_FINE_TEXT[0], "walk2": WORKER_SIDE_FINE_TEXT[1], "up": WORKER_POSE_GRIDS["up"]}` (parsed).
   - `SpriteBank.__init__`: `self.queen_pose` (queen colours) and `self.callow_side` (colours `wk["callow"]` mapped as the sheet's `CCOLS`: B body, T thorax, s sheen, L leg; check the letters the worker side grid uses and map them to the callow keys the nanitic code already uses), each `{name: {k: surface for k, g in side_views(grid).items()}}`. Also `self.emerge_cocoon` (the `COCOON_FINE_TEXT0` sprite in brood colours) and `self.emerge_case` (the `CASE_FINE_TEXT` sprite) unless the bank already has these at full light; reuse when it does.
   - `sprite_for`: a pose name found in `queen_pose` applies only to the queen (not winged, side surface), a name in `worker_pose` only to born workers; any other combination returns today's sprite. `callow_sprite(ant, name, face)` returns `callow_side[name][((-nx, -ny), face)]`.
   - Tests: grids 8 x 22; each queen pose differs from the base; `sprite_for(q, "q_c1")` is `queen_pose["q_c1"][((0, 1), f)]` for her facing on a floor; `sprite_for(q, "up")` and `sprite_for(worker, "q_c1")` are today's sprites; the callow base surface differs in colour from the worker base surface.
2. **Callow hold and the hatch cut.** Files: `modules/antfarm/ants.py`, `modules/antfarm/state.py`, `modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/config.py`, `tests/test_emerge.py` (new).
   - `Ant.__slots__` gains `emerge` (0.0 in `__init__`); `state.ANT_DEFAULTS["emerge"] = 0.0` (saved additively, old saves load).
   - `Colony.hatch`: `a.emerge = C.EMERGE_S`. `workers.update` (the `WK.update` the colony loop calls for non-test workers): at the top, `if a.emerge > 0: a.emerge = max(0.0, a.emerge - dt); return False` (age still advances in the colony loop). Check that no other per-tick path (roles, sharing, nurse picks, refuse jobs) moves or tasks an ant with `emerge > 0`; where one picks ants (for example a sharing partner), skip it while `emerge > 0`.
   - Hatch cut: `Colony.hatch_cam_t = -inf` (runtime only, not saved); in `hatch` emit `("hatch", x, y, a)` only when `self.events.t - self.hatch_cam_t >= C.HATCH_CAM_S`, then set it. Add `"hatch"` to `CAM_PREEMPT`.
   - Config, a "phase 12 block 2, queen and brood" group: `EMERGE_S = 6.0`, `HATCH_CAM_S = 900.0`, plus step 3's numbers.
   - Tests: after `col.hatch([...])` the new worker keeps x, y and task for `EMERGE_S - 0.1` s of `col.update` ticks and then moves or takes a task within a few more seconds; its `emerge` round-trips through `state` save and load, and a dict without the key loads with 0; two hatches 10 s apart emit one `hatch` event, one `HATCH_CAM_S` later emits again; a director given a fresh `hatch` event during a close-up younger than `CAM_HOLD_S` cuts to it on its next step. Then run the existing files that call `col.hatch` (`tests/test_level.py`, `tests/test_refuse.py`, `tests/test_keen.py`, `tests/test_director.py`) once; a failure from the hold is fixed in the test's setup (`a.emerge = 0` after hatch) only where the test is about something other than the hold.
3. **Queen, tender, nurse and emergence frames.** Files: `modules/antfarm/poses.py`, `modules/antfarm/config.py`, `tests/test_queen_poses.py`.
   - Sequences (from the sheet at 15 fps, frames / 15 s): `LAY_PULSE = (("q_sqz", 0.27), ("q_tip", 0.33), ("q_sqz", 0.27), ("q_tip", 0.4))` (1.27 s, ending when the egg appears); `Q_CLEAN = (("q_c1", 0.2), ("q_c2", 0.2), ("q_c1", 0.2), ("q_c2", 0.2), ("q_cdip", 0.33), ("q_c1", 0.2), ("q_c2", 0.2))`; `TEND = ((None, 0.4), ("gdown", 0.27), (None, 0.2), ("gdown", 0.27), (None, 0.2), ("gdown", 0.27), (None, 2.4))` (looping, 4.0 s).
   - `queen_frame(q, now, state, rng)`: if `q.task == "lay"` and `q.timer >= 0` and standing on a side surface: the `LAY_PULSE` frame at `LAY_PULSE_LEN - q.timer` when `q.timer <= LAY_PULSE_LEN`, else None (read from the sim timer, no state). If `q.task == "rest"` and standing: keep `state["queen"]` = (start, until) for one `Q_CLEAN` run; every `POSE_CHECK_S` start one with chance `QPOSE_RATE * POSE_CHECK_S`; drop it when the queen's (x, y, normal, task) change. None for a winged, dead or back-wall queen.
   - `tend_pick(state, col, now, rng)`: for each worker with `task == "court"`, standing (`pause > 0` or not walking this tick: (x, y) equal to its `court_slot`), a `"tend"` entry in `state["act"]` with `start = now - rng.uniform(0, TEND_LEN)` (out of step), `until = inf`, dropped by the usual moved or task check (extend `_still_ok`: a `tend` entry needs `task == "court"` and does not need `eligible`). `frame` loops `TEND` by `(now - start) % TEND_LEN`. Tend entries do not count toward `POSE_MAX`; `pick` skips ants that hold any entry.
   - `emerge_frame(a)`: `k = int((C.EMERGE_S - a.emerge) * 15)` clamped to 0..89; returns `(stage, out, callow, tearing)` exactly as the sheet's `emerge_frame`: stage `"cocoon"` for k < 20, `"out"` while `out = min(14, (k - 20) // 3 + 1) < 14`, then `"free"`; callow frame `walk2` on odd `k // 2` while kicking (20 <= k < 70) else `base`, and once free and not kicking `up` on even `k // 6` else `base`; `tearing = k < 20 or (20 <= k < 56 and (k // 3) % 2 == 0)`, the nurse shows `gdown` when tearing and `(k // 2) % 2 == 0`. For nanitics (`small`) the out px scale to their sprite width.
   - `nurse_pick(state, emerging, ants, now)`: for each emerging ant without a nurse, the nearest `eligible` worker without an entry on the same `y` and floor normal, 1 to `NURSE_CELLS` columns on the callow's facing side; a `"tear"` entry facing the callow, `until` the emergence's end; the frame comes from the callow's `emerge_frame` (the entry keeps the callow).
   - `sig` includes the queen frame, tend, tear and emergence frames.
   - Config: `QPOSE_RATE = 1 / 40`, `NURSE_CELLS = 6`.
   - Tests (fake clock, `random.Random(1)`, plain `Queen` and `Ant` objects): the lay frames walk `LAY_PULSE` as `timer` falls from 1.27 to 0 and are None above it; a walking queen (`timer < 0`) shows none; a resting queen starts a cleaning within 600 checks and it ends after `Q_CLEAN` length; two tenders get different offsets and loop with period 4.0; a tender that leaves its slot loses its entry; `emerge_frame` at `emerge` 6.0, 4.6, 3.0, 1.0 gives cocoon, out with the sheet's px, free kicking, free standing; a nurse 3 columns ahead gets `tear`, one 8 columns off or behind does not.
4. **Renderer.** Files: `modules/antfarm/render.py`, `tests/test_queen_poses.py`.
   - `_pose_update`: also call `tend_pick`, `nurse_pick` (emerging = born workers in view with `emerge > 0`) and `queen_frame` (store the queen's frame in `self.queen_pose_f`); fold them into the sig.
   - `_build_blits`: the queen uses `bank.sprite_for(q, self.queen_pose_f)`; tenders and nurses go through the block 1 pose path (`tear` frames from `emerge_frame` of its callow). An emerging worker is drawn instead of its normal sprite: the cocoon (stage `cocoon`) or the case (later stages) placed behind its tail so the callow's final sprite sits where the ant really is (the sheet's offsets: cocoon left is 9 px behind the callow's left edge, bottom on the floor), and in stage `out` only the front `out` px of `callow_sprite(a, frame, face)` (a `subsurface` of the cached surface, made once per (frame, out, face) and cached, not every draw). Skip the `case` item at the ant's (x, y) with `t < EMERGE_S` while the ant is emerging. Walls and ceilings: draw only the plain callow sprite (no cocoon), as hatch cells are floors in practice.
   - Tests: a renderer with a small colony and a hatched worker: the blit list holds the cocoon sprite at `emerge = 6.0` and no case item at that cell; at `emerge = 3.0` the callow sprite (not the worker's); at `emerge = 0` the ordinary sprite and the case item; the queen in a lay with `timer = 0.5` blits the `q_sqz` or `q_tip` surface; `draw` returns False on a second call with nothing changed.
5. **Perf, screenshots, docs.** Files: `docs/decisions.md`, `docs/status.md`, `docs/owner-review.md` (append only if the build makes a new choice), `docs/owner-todo.md`, `docs/roadmap.md` (mark block 2 built).
   - `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json .screenshots/phase-12-block-2/perf.json` once (the block's one headless run); compare with block 1 (tick 0.912, draw1 3.481, draw2 3.587, CPU 11.87, RSS 156.9). Over 10 percent on draw1 or draw2: record it and name the cause; do not tune in a second run.
   - Screenshots: a scratch script in the scratchpad (not committed) that loads `tests/data/save-400x240.json.gz`, forces the queen's lay and cleaning frames, two tenders, and a hatched worker at `emerge` 6.0, 4.0, 2.0, 0.5 with a nurse, and draws with the game's renderer at zoom 4 into `.screenshots/phase-12-block-2/queen.png` (one strip).
   - Decisions row: grids, sequences, rates, the hold and its save key, the hatch cut, perf numbers, build choices beyond the plan. Owner-todo: device check "queen's chamber at zoom 3 or 4: laying pulse, cleaning, tenders out of step, a callow coming out; a hatch cut now and then, not too often".

## Live-save check

None. The 6 s hold after a hatch delays one new worker's first steps by 6 sim s out of a life of weeks; food, growth and lifecycle numbers do not change in any way a run could measure. CI's full suite covers the seeded tests.

## Time budget

About 30 minutes. One headless run on the Pi: the step 5 `tools/perf.py` (about 3 minutes). No new-world runs, no lifecycle run. Screenshots by the scratch script only.

## Data model

- Saved: `Ant.emerge` (float, sim s left of the post-hatch hold), default 0.0 in `state.ANT_DEFAULTS`. Additive, format 1 unchanged.
- Runtime only: `Colony.hatch_cam_t`; renderer `poses["queen"]`, tend and tear entries in `poses["act"]`, `queen_pose_f`, the emergence subsurface cache. Sprite bank: `queen_pose`, `callow_side`, the emergence cocoon and case if new.

## Effects on other areas

- Runner, other modules, autostart: none.
- Sim: a born worker holds still for 6 s after it hatches; the director cuts in for a hatch at most every 15 sim minutes. No change to food, laying, growth or roles.
- Performance: frame swaps on the queen, up to 4 tenders, and emergences in view; measured in step 5.
- `tools/sprite_preview.py` keeps working (default args).
- Block 3 (surface) reuses `poses.py` and `edit_grid`.

## Skills and rules the builder must load and keep

- CLAUDE.md (no em dashes, plain commits with no attribution, light checks only, push `dev` at the end, wait once for the CI push run).
- `.claude/skills/build/SKILL.md`.
- Pygame 2.1.2: no APIs newer than 2.1.2. No new dependencies.
- Never draw from the colony's `rng` for looks; the renderer's `pose_rng` only. The hold itself draws nothing.
- Test workers (`role == "test"`) never hold, emerge or pose.
- A failing seeded test is fixed at its cause, never by pinning another seed.

## Out of scope

- Surface creatures and aphids (block 3).
- Nurses walking to a cocoon or helping as a sim task; grooming as hygiene.
- The brood wriggle and twitch (phase 11 block 8, unchanged).

## Left out on purpose

- The nurse backing off as the callow comes out (the sheet moves it): it is a real ant and draw-only poses do not move ants; it stays in place and stops biting.
- Emergence on walls and ceilings: hatch cells are pile stand cells on floors; a plain callow sprite covers the odd case.
- An egg drawn at the queen's tail: the egg goes to the pile layout as today, which is next to her.

## Decisions

- Look: approved by the owner, 2026-12-23 (`docs/design/phase-12-block-2.gif`, still `phase-12-block-2-still.png`).
- Provisional (overnight): the 6 s sim hold after a hatch (`emerge`, saved additively) instead of a draw-only emergence; the hatch cut every 900 sim s at most and as a preempting cut; queen cleaning about every 40 s of rest (`QPOSE_RATE`); tenders loop `TEND` from a random offset; a nurse only when an idle standing worker is within 6 columns ahead of the callow; callow colours from the worker `callow` palette. See `docs/owner-review.md`.

## Next blocks

- Block 3: surface (walking legs and idle moves for the four creatures, aphids shifting, honeydew drop). Look approved: `docs/design/phase-12-block-3.gif`.
- Then a phase check (perf against the phase start) if blocks 1 to 3 leave draw time over the 10 percent rule.

## Next steps

Review done (round 2, no blocking findings). Next block: phase 12 block 3 (surface).

```
/clear
```
```
/model opus
```
```
/plan-next 12
```
```
pwsh scripts/run-block.ps1 -Phase 12 -OpusEffort medium -MaxBlocks 1
```
