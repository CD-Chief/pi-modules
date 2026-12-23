# Phase 12 block 1: worker poses (antennae, cleaning, resting low, grooming)

## Why

- Goal: the farm should look alive close up (owner, 2026-12-23, roadmap phase 12). Block 1 is the workers. Look approved by the owner, 2026-12-23: `docs/design/phase-12-block-1.gif` (still `phase-12-block-1-still.png`, drawn by `docs/design/phase-12-anim-sheet.py`): antenna up, forward and tapping; cleaning with the front leg over the antenna and a head dip; resting low on the floor with legs tucked (never floating); grooming a nestmate by head bobs; ants out of step with each other.
- Evidence: a standing worker today is one of two walk frames (`SpriteBank.worker_side[frame]`); a resting ant (`task == "rest"`, `IDLE_S` 10 to 40 s) and a paused ant (`pause > 0`, `PAUSE_S` 0.3 to 2 s) show the same still sprite. Only court tenders twitch (`_run_court`, phase 9 block 3).
- How: draw-only poses, like the brood wriggle of phase 11 block 8 (`brood.anim_pick`, `Renderer._anim_update`). A new pure module `poses.py` picks a few standing workers in view on the renderer's clock and own rng, and says which pose frame each shows; the sprite bank holds the pose grids, built from the side sprite by the sheet's pixel edits and turned by `side_views` for floors, walls and ceilings. The sim, the colony rng and the save do not change.
- Alternative: poses as sim tasks (a "clean" or "groom" task in `workers.py`). Rejected: it would change walks and timing (balance, live-save check) for a look-only feature.
- Risk: (1) draw cost: a pose frame swap forces a blit rebuild, as an ant step does; capped at `POSE_MAX` animated ants in view, frames last at least 0.2 s, perf measured in step 4. (2) A pose shown on an ant that starts walking: entries are dropped as soon as the ant moves or stops being eligible, checked on every build.
- How we will know: `tests/test_poses.py` passes (caps, eligibility, drop on move, out of step, grooming pairs face each other, frames by clock); perf within 10 percent of the phase start (block 8 numbers); a zoom 4 screenshot strip of a chamber made with the game's own renderer.

Not a light plan: 4 steps, but drawing in the hot path.

## Goal

Standing workers in view now and then wave and tap an antenna, clean an antenna with the front leg and a head dip, or (two resting nestmates side by side) one grooms the other with head bobs while the other holds its antenna up. Resting workers on a floor often settle low with legs tucked, lifting the antenna now and then. A few at a time, each at its own moment, never on a walking, carrying, climbing or sharing ant.

## Done when

- `SpriteBank.worker_pose[name]` holds a `side_views` dict of surfaces for each pose grid (`up`, `fwd`, `tap`, `c1`, `c2`, `c3`, `dip`, `low`, `low2`, `gdown`), each 14 x 7 like the side sprite; `low` and `low2` have leg or body pixels on the bottom row (rests on the floor) and nothing on rows 0 and 1; every pose differs from `WORKER_SIDE_FINE_TEXT[0]`.
- `SpriteBank.sprite_for(ant, pose=None, face=None)`: with `pose` None it returns exactly what it returns today (existing identity tests pass); with a pose name it returns the pose surface for the ant's contact and facing (`face` 0 or 4 overrides the floor and ceiling facing); on the back wall (normal (0, 0)) it ignores the pose.
- `poses.pick(state, ants, now, rng, view)` and `poses.frame(entry, now)`: at most `POSE_MAX` animated poses (`idle`, `clean`, `groom` counts 2) and `POSE_LOW_MAX` low rests at once; only eligible ants (worker, `role != "test"`, not `small`, `carrying is None`, `climb == 0`, `share_t <= 0`, normal not (0, 0), standing: `pause > 0` or `task == "rest"`; `low` and `groom` need `task == "rest"` and normal (0, -1)); an entry ends when its time is up or the ant's (x, y, normal) differs from its start or it stops being eligible; starts are spread (two ants never start the same pose on the same check unless rolled); a groom pair is two eligible resting ants on one floor row within `GROOM_CELLS` columns, the groomer facing the other and the other facing back.
- The renderer draws the pose frames in `_build_blits` and marks the frame changed only when a shown pose frame changes (a still scene adds no redraws); test workers and the queen never get poses.
- pyflakes clean; `tests/test_poses.py` passes; CI push run green; `tools/perf.py` draw1 and draw2 medians within 10 percent of the block 8 numbers (draw1 3.974, draw2 4.199 ms), or the rise recorded; screenshots in `.screenshots/phase-12-block-1/`.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/test_poses.py` and `timeout 300 python3 -m pytest -q tests/test_poses.py` (step 1 also `tests/test_sprites.py`, which it must not break).

1. **Pose sprites.** Files: `modules/antfarm/sprites.py`, `tests/test_poses.py`.
   - Move the sheet's `edit(base, clear, put, shift)` helper into `sprites.py` as `edit_grid`, and build the pose grids at module level exactly as `docs/design/phase-12-anim-sheet.py` does from `parse(WORKER_SIDE_FINE_TEXT[0])`: `A_UP`, `A_FWD`, `A_TAP`, `C1`, `C2`, `C3`, `DIP`, `REST`, `REST2`, `G_DOWN`, stored as `WORKER_POSE_GRIDS = {"up": ..., "fwd": ..., "tap": ..., "c1": ..., "c2": ..., "c3": ..., "dip": ..., "low": REST, "low2": REST2, "gdown": G_DOWN}`. Copy the cell lists verbatim (approved look). The sheet may later import them from `sprites.py`; leave the sheet as it is in this block.
   - `SpriteBank.__init__`: `self.worker_pose = {name: {k: to_surface(g, wc) for k, g in side_views(grid).items()} for name, grid in WORKER_POSE_GRIDS.items()}` (10 x 8 = 80 surfaces of 14 x 7 px).
   - `sprite_for(ant, pose=None, face=None)`: after the facing is worked out as today, if `pose` is set and the ant is on a side surface, return `self.worker_pose[pose][((-nx, -ny), f)]` where `f` is `face` when given and the contact is a floor or ceiling (`nx == 0`), else today's facing. `pose` is ignored for the queen, nanitics (`small`) and the back wall. Keep `hface` updates as today (a pose does not change `hface`).
   - Tests (`tests/test_poses.py`): every pose grid is 7 x 14; `low` and `low2` rows 0 and 1 empty and bottom row not empty; every pose differs from the base grid; `sprite_for(a)` unchanged (is `worker_side[0][...]`); `sprite_for(a, "up")` is `worker_pose["up"][((0, 1), 0)]` on a floor facing east, the face override gives the W surface; on a wall the pose surface is the rotated one; a queen and the back wall ignore the pose.
2. **Pose picker.** Files: `modules/antfarm/poses.py` (new, no pygame), `modules/antfarm/config.py`, `tests/test_poses.py`.
   - Sequences, from the sheet at 15 fps (frames / 15 s), as tuples of (frame name or None for the base sprite, seconds): `IDLE` = (None 0.8), (up 0.27), (None 0.4), (fwd 0.33), (tap 0.2), (fwd 0.13), (tap 0.2), (fwd 0.2); `CLEAN` = (c1 0.2), (c2 0.2), (c1 0.2), (c2 0.2), (c3 0.2), (c1 0.2), (c2 0.2), (dip 0.27), (c1 0.2), (c2 0.2); `GROOMER` = (gdown 0.27), (None 0.2) four times; `GROOMED` = (up, the groomer's length); `LOW` = (low, rest of the entry) with a (low2 0.67) lift at a rolled moment. Drop the sheet's long leading and trailing base frames: the gaps between poses come from the rates. The 0.13 s frame is the one exception to the 0.2 s floor; keep it (approved look).
   - `pick(state, ants, now, rng, view)`: `state` is a dict kept by the renderer; `ants` the colony's workers; `view` the frame rect (x, y, w, h). Keeps `state["act"] = {id(ant): entry}`, entry a small tuple or dict: `(kind, start, until, ant, x, y, normal, face, lift_at)`. On every call drop entries past `until` or whose ant moved (x, y or normal differ) or is no longer eligible (rule in Done when). Every `POSE_CHECK_S` (0.5 s) of `now`: for each eligible ant in view (frame x `2 * a.x` within the view plus 16 px) without an entry, in a shuffled order (`rng.shuffle` of the candidate list, so the list order gives no bias): a resting ant on a floor may start `low` with chance `POSE_LOW_P` per check (when under `POSE_LOW_MAX`; `until` = now + `rng.uniform(*POSE_LOW_S)`, `lift_at` a time inside it); otherwise any eligible ant may start `idle` or `clean` (weights `POSE_KIND_W`) with chance `POSE_RATE * POSE_CHECK_S`, or a resting floor ant with a partner (eligible, resting, same `y`, `abs(dx)` 6 to `GROOM_CELLS`, no entry) may start `groom` with chance `GROOM_P` per check; while under `POSE_MAX` animated poses. A groom adds two entries (groomer `GROOMER`, partner `GROOMED`), the groomer's `face` towards the partner and the partner's towards the groomer (0 east, 4 west), same `until`. A `low` ant may also be a groom partner (it then switches to `GROOMED`, standing up).
   - `frame(entry, now)`: the frame name (or None for the base sprite) the sequence shows at `now - start`; `low` gives `low2` during `lift_at` to `lift_at + 0.67` and `low` otherwise. `sig(state, now)`: a tuple of (id, frame) for the active entries, for the renderer's change test.
   - Config, a "phase 12 block 1, worker poses" group: `POSE_CHECK_S = 0.5`, `POSE_MAX = 4`, `POSE_RATE = 1 / 30` (per s per standing eligible ant), `POSE_KIND_W = (("idle", 3), ("clean", 2))`, `POSE_LOW_P = 0.15`, `POSE_LOW_MAX = 6`, `POSE_LOW_S = (8.0, 30.0)`, `GROOM_CELLS = 9`, `GROOM_P = 0.05`, `POSE_MARGIN_PX = 16`.
   - Tests (fake clock, `random.Random(1)`, plain `Ant` objects with `role` "idle" and the fields set by hand; no colony needed): never more than `POSE_MAX` animated and `POSE_LOW_MAX` low over 2000 checks with 30 standing ants; a test worker, a carrying ant, a climbing ant, a sharing ant, a walking ant (pause 0, task "go") and an ant on the back wall never get an entry; moving an ant one cell drops its entry on the next call; `frame` walks `CLEAN` in order at the right times and returns None after `until`; with two resting ants 7 cells apart on one row a groom starts within 2000 checks and their faces point at each other; two ants 12 cells apart never groom; starts differ in time across ants (not all on one check).
3. **Renderer.** Files: `modules/antfarm/render.py`, `tests/test_poses.py`.
   - `Renderer.__init__`: `self.poses = {}` and `self.pose_rng = random.Random((seed or 0) + 47)` (not the colony's rng, not `anim_rng`). `self.pose_sig = ()`.
   - `_pose_update(rect)` next to `_anim_update`: calls `poses.pick(self.poses, col.workers, now, self.pose_rng, rect)` (no queen: block 2), then `sig = poses.sig(...)`; True when `sig != self.pose_sig`. In `draw`, OR it into `ants_changed` as `_anim_update` is.
   - `_build_blits`: build `act = self.poses.get("act", {})` once; in the ant loop, after the climb branch, `e = act.get(id(a))`, and if set `s = bank.sprite_for(a, poses.frame(e, now), e face)` else today's call. Nothing else in the loop changes (a posed ant carries nothing, so no carry blits).
   - Tests: a `Renderer` with a small colony (the fixture other render tests use, `mono` a fake clock) and two born workers resting on a floor: with a forced entry (set `r.poses["act"]` by hand) the blit list holds the pose surface for that ant; after the entry ends the base sprite is back; `draw` returns False on a second call at the same fake time with no ant change, and True when the clock reaches the next pose frame.
4. **Perf, screenshots, docs.** Files: `docs/decisions.md`, `docs/status.md`, `docs/owner-review.md`, `docs/owner-todo.md`, `docs/roadmap.md` (mark block 1 built).
   - `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json .screenshots/phase-12-block-1/perf.json` once (the block's one headless run); compare with the block 8 numbers in decisions (tick 1.102, draw1 3.974, draw2 4.199, CPU 12.99, RSS 156.9). Over 10 percent on draw1 or draw2: lower `POSE_MAX` to 3 and `POSE_RATE` to 1 / 45 in config without a second run, and record both.
   - Screenshots: a scratch script in the scratchpad (not committed) that loads `tests/data/save-400x240.json.gz`, finds a chamber with resting workers, forces each pose frame on two or three of them (set `poses["act"]` by hand) and draws with the game's renderer at zoom 4 into `.screenshots/phase-12-block-1/poses.png` (one strip: idle frames, cleaning frames, low, groom pair).
   - Decisions row: pose grids, sequences, rates and caps, renderer rng seed, perf numbers, build choices beyond the plan. Owner-todo: device check "worker poses on the farm at zoom 3 or 4: antenna, cleaning, resting low, grooming; not too busy". Owner-review: append only if the build makes a new choice.

## Live-save check

None: draw-only. The colony rng, tasks, timings and saved data do not change.

## Time budget

About 30 minutes. One headless run on the Pi: the step 4 `tools/perf.py` (about 3 minutes). No new-world runs, no lifecycle run. Screenshots by the scratch script only.

## Data model

None saved. Renderer-only state: `Renderer.poses` (`{"act": {id(ant): entry}, "next": float}`), `Renderer.pose_rng`, `Renderer.pose_sig`. Sprite bank: `worker_pose`.

## Effects on other areas

- Runner, other modules, autostart: none.
- Sim and balance: none (no colony rng draws, no task changes).
- Performance: a pose frame swap rebuilds the blit list like an ant step; at most 4 animated plus 6 low rests near the view; measured in step 4.
- `tools/sprite_preview.py` calls `sprite_for(ant)` and keeps working (default args).
- Phase 12 block 2 (queen cleaning, tenders grooming her, the callow) reuses `poses.py` and `edit_grid`.

## Skills and rules the builder must load and keep

- CLAUDE.md (no em dashes, plain commits with no attribution, light checks only, push `dev` at the end, wait once for the CI push run).
- `.claude/skills/build/SKILL.md`.
- Pygame 2.1.2: no APIs newer than 2.1.2. No new dependencies.
- Never draw from the colony's `rng` for looks (seeded tests would move); the renderer's `pose_rng` only.
- Test workers (`role == "test"`) never get poses, so the render tests that pin sprites keep passing.

## Out of scope

- The queen's cleaning and laying, tenders grooming her, the callow coming out (block 2).
- Surface creatures and aphids (block 3).
- Grooming or cleaning as sim behaviour (tasks, time spent, hygiene).

## Left out on purpose

- Jaws working when digging or feeding a nestmate (roadmap list): not in the approved demo, and a jaw is one pixel at this scale; parked for a later look demo if the owner wants it.
- Poses on nanitics: their sprite is a different, smaller grid; the nanitic stage is the first days only. Block 2's callow covers new adults.
- Poses on the back wall (top view): the approved look is the side profile only; few ants stand on the back wall.
- Court tenders' twitch stays as it is: they groom the queen, which is block 2.

## Decisions

- Look: approved by the owner, 2026-12-23 (`docs/design/phase-12-block-1.gif`, still `phase-12-block-1-still.png`).
- Provisional (overnight): rates and caps (`POSE_MAX` 4, `POSE_RATE` 1 / 30 per s, idle 3 to clean 2, `POSE_LOW_P` 0.15 per check with at most 6 low, 8 to 30 s; groom partners within 9 columns on one row, `GROOM_P` 0.05), poses only on resting or paused born workers on side surfaces, test workers and nanitics left out. See `docs/owner-review.md`.

## Next blocks

- Block 2: queen and brood (queen laying and cleaning, tenders grooming her out of step, a callow coming out of its cocoon with a nurse; director cuts to a hatching with a cooldown). Look approved: `docs/design/phase-12-block-2.gif`.
- Block 3: surface (walking legs and idle moves for the four creatures, aphids shifting, honeydew drop). Look approved: `docs/design/phase-12-block-3.gif`.
- Then a phase check (perf against the phase start) if blocks 1 to 3 leave draw time over the 10 percent rule.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-12-block-1.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-12-block-1.md
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-12-block-1.md -NoQuestions > .run-block/phase-12-block-1.log 2>&1 &
```
