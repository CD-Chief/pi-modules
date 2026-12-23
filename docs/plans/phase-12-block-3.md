# Phase 12 block 3: surface (creature legs and idle moves, aphids shifting, honeydew drop)

## Why

- Goal: the farm looks alive close up (owner, 2026-12-23, roadmap phase 12). Block 3 is the surface. Look approved by the owner, 2026-12-23: `docs/design/phase-12-block-3.gif` (still `phase-12-block-3-still.png`, drawn by `docs/design/phase-12-anim-sheet-3.py`): walking legs for all four creatures, each at its own pace; springtail antenna twitch and a crouch before a hop; woodlouse antennae feeling ahead; ladybird tipping up the back of its wing cases with the pale wing showing, fully open before it flies off its stem; beetle antennae sweeping; aphids shift a pixel now and then; a honeydew drop when stroked.
- Evidence: `SpriteBank.creature(kind, light, left, up)` has one frame per creature, so creatures glide with still legs; a resting springtail and a waiting ladybird never change. Aphids are painted into the flora layer and its sway frames (`render._paint_flora`), so they can never move without a layer repaint.
- How: the block 1 and 2 path. Creature pose grids in `sprites.py` copied from the sheet's edits with `edit_grid`; `poses.creature_frame` picks the frame from the creature's state and timers plus the real clock (draw only, no sim change); the renderer draws aphids as small cached blits instead of painting them into the flora layer, so one can shift a pixel and a drop can show under the stroked one.
- Alternative: keep aphids in the flora layer and repaint it on a shift. Rejected: a flora repaint is the most expensive draw path (and 8 sway frames). An overlay blit on top of the painted aphid: rejected, the old pixels stay and smear.
- Risk: (1) more blit rebuilds: aphid blits follow the sway frame, so the blit list rebuilds on each sway step (0.4 s) while a cluster is in view in wind; today that happens only with a climber on a stem. Measured in step 4. (2) Creature frames add redraws while a springtail rests or a ladybird waits; only in view, frames last at least 0.13 s. (3) Scaling: creature grids are scaled to `CREATURE_WIDTHS`; padded grids (the sheet adds top rows) change the height, so the feet must stay on the ground row (bottom aligned, as today).
- How we will know: `tests/test_surface_poses.py` passes; CI push run green; perf within 10 percent of the block 2 numbers or the rise recorded; a zoom 4 screenshot strip with each creature in two frames and a cluster with a shifted aphid and a drop.

Not a light plan: 4 steps, but drawing in the hot path and the aphids move out of the flora layer.

## Goal

The four passing creatures move their legs while they walk, each at the sheet's pace, and show their idle move: a resting springtail twitches its antenna and crouches just before it hops; a woodlouse feels ahead with its antennae as it walks; a beetle sweeps its antennae as it runs; a ladybird waiting on its stem lifts the back of its wing cases now and then and opens them fully just before and while it flies off. Aphids on a stem shift a pixel now and then, and while an ant strokes a cluster a honeydew drop shows under the aphid nearest to it.

## Done when

- `sprites.CREATURE_POSE_GRIDS[kind][name]` holds the sheet's grids (names below), each padded like the sheet; `SpriteBank.creature(kind, light, left, up, frame=None)` returns today's sprite for `frame=None` (cache key unchanged for it) and the scaled pose sprite otherwise, scaled to `CREATURE_WIDTHS` like today; every pose grid differs from its base.
- `poses.creature_frame(cr, now, t0)` returns the frame name for the creature's state (table in step 2) and None for an unknown kind or `state == "gone"`.
- `poses.aphid_shift(state, clusters, now, rng, span)` keeps at most `APHID_SHIFT_MAX` (1) shifted aphid per cluster in `span`, each for `APHID_SHIFT_S` (1.0 to 2.0 s), started with chance `APHID_SHIFT_RATE * POSE_CHECK_S` per check; `poses.aphid_drop(cl, stem, workers)` gives the aphid index nearest a worker with `task == "milk"` on that stem in the second half of its stroke (`climb_t <= MILK_S / 2`), else None.
- The renderer draws creatures with `creature_frame`, aphids as blits (with the sway offset, the shift and the drop) and no longer paints aphids into the flora layer or its sway frames; a still scene adds no redraws; creature and aphid frames are in the sig only for things in view plus `POSE_MARGIN_PX`.
- pyflakes clean; `tests/test_surface_poses.py`, `tests/test_creatures.py`, `tests/test_aphids.py` pass; CI push run green; `tools/perf.py` draw1 and draw2 within 10 percent of block 2 (draw1 3.947, draw2 4.603 ms) or the rise recorded with its cause; screenshots in `.screenshots/phase-12-block-3/`.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/test_surface_poses.py` and the test files the step names (`timeout 300 python3 -m pytest -q <files>`).

1. **Creature pose sprites.** Files: `modules/antfarm/sprites.py`, `tests/test_surface_poses.py` (new).
   - Copy the sheet's grids verbatim (approved look) at module level, built with `edit_grid` from `parse(CREATURE_TEXT[kind])` padded with empty top rows as the sheet's `grid(kind, pad_top)` does (springtail 1, woodlouse 1, ladybird 2, beetle 1), and a `_legs(g, row_cells)` helper equal to the sheet's `legs`. Names: springtail `base`, `walk`, `ant`, `crouch`; woodlouse `base`, `walk`, `up`, `walk_up` (the `up` antenna edit applied to the `walk` grid); ladybird `base`, `walk`, `lift`, `open`; beetle `base`, `walk`, `up`, `dn`, `walk_up`, `walk_dn` (antenna edits on the `walk` grid). The `base` grid is the padded plain grid (same look as today; a `frame=None` call still draws today's unpadded sprite).
   - Ladybird `v` (the pale flying wing): add `"v": _rgb("#ced2dc")` to `palette.CREATURE["ladybird"]` (the sheet's (206, 210, 220)).
   - `creature_sprite(kind, light, left, up, frame=None)`: with a frame, use `CREATURE_POSE_GRIDS[kind][frame]`; scale by the width rule as today (the padded height comes out of the same aspect rule). `SpriteBank.creature(..., frame=None)` caches on `(kind, level, left, up, frame)`; the `frame=None` key stays as today.
   - Tests: every pose grid has the base grid's size; each non-base grid differs from `base`; `bank.creature("beetle", 1.0, False, False, "walk")` is a different surface from `frame=None` and has width 32; a left pose sprite is the mirror of the right one (compare pixel columns); `bank.creature(k)` with no frame keeps today's size for all four kinds.
2. **Creature and aphid frames.** Files: `modules/antfarm/poses.py`, `modules/antfarm/config.py`, `tests/test_surface_poses.py`.
   - Sequences at 15 fps from the sheet (frames / 15 s): `CR_WALK = {"springtail": 0.27, "woodlouse": 0.4, "ladybird": 0.27, "beetle": 0.27}` (one leg cycle: base then walk, half each); `SP_TWITCH = (("base", 0.67), ("ant", 0.13), ("base", 0.2), ("ant", 0.13), ("base", 0.8))`; `WL_FEEL = (("base", 0.93), ("up", 0.4), ("base", 0.4), ("up", 0.27), ("base", 2.0))`; `BT_SWEEP = (("base", 0.53), ("up", 0.27), ("base", 0.2), ("dn", 0.27), ("base", 0.2), ("up", 0.27), ("base", 2.27))`; `LB_LIFT = (("base", 1.07), ("lift", 0.2), ("open", 0.27), ("lift", 0.2), ("base", 0.93), ("lift", 0.13), ("base", 1.2))`.
   - `creature_frame(cr, now, t0)`, `t = now - t0` (t0 a per-creature offset the renderer keeps), `leg = int(t / (CR_WALK[k] / 2)) % 2` (0 base, 1 walk):
     - springtail: `state == "rest"`: `crouch` when `timer <= SP_CROUCH_S` (0.4), else `SP_TWITCH` looped; `state == "hop"`: `base` (legs tucked in the air).
     - woodlouse and beetle (always walking): the antenna frame from `WL_FEEL` / `BT_SWEEP` looped; combined with the leg phase: `walk` on leg 1 when the antenna frame is `base`, `walk_up` / `walk_dn` on leg 1 for `up` / `dn`.
     - ladybird: `walk` (ground) and `climb`: leg phase (`base` / `walk`); `wait`: `open` when `timer <= LB_OPEN_S` (0.5), else `LB_LIFT` looped; `fly`: `open`.
   - `aphid_shift(state, clusters, now, rng, span)`: `state["aph"] = {cluster index: (aphid index, until, dx, dy)}`; drop ended entries and clusters out of `span` (frame px from the caller); every `POSE_CHECK_S` per cluster in span without an entry start one with chance `APHID_SHIFT_RATE * POSE_CHECK_S` (`APHID_SHIFT_RATE` 1/8 per s): a random aphid, `(dx, dy)` one of `(0, -1)`, `(0, 1)`, `(-1, 0)`, `(1, 0)`, for `rng.uniform(*APHID_SHIFT_S)`. The caller passes the cluster's frame px x for the span test (the renderer knows it); keep poses free of pygame.
   - `aphid_drop(cl, stem_i, workers)`: for a worker with `task == "milk"`, `perch == stem_i`, `climb > 0`, `climb_t <= C.MILK_S / 2`, the index of the aphid in `cl["aphids"]` whose `-dy` is nearest `a.climb` (path length is close enough to height on these stems); None otherwise.
   - Config group "phase 12 block 3, surface": `SP_CROUCH_S = 0.4`, `LB_OPEN_S = 0.5`, `APHID_SHIFT_MAX = 1`, `APHID_SHIFT_RATE = 1 / 8`, `APHID_SHIFT_S = (1.0, 2.0)`.
   - Tests (plain `Creature` objects from `creatures.py`, fake clock, `random.Random(1)`): a walking beetle alternates `base`/`walk` with period 0.27 and shows `walk_up` at some t; a resting springtail with `timer` 0.3 is `crouch`, with `timer` 2.0 walks through `SP_TWITCH`; a hopping one is `base`; a waiting ladybird with `timer` 0.4 is `open`, with `timer` 50 loops `LB_LIFT`; flying is `open`; `gone` is None. `aphid_shift` starts an entry on some cluster within 200 checks, never two per cluster, ends it after its time, drops clusters out of span. `aphid_drop` is None for a milker with `climb_t` 5.0 and the nearest aphid's index at `climb_t` 2.0.
3. **Renderer.** Files: `modules/antfarm/render.py`, `tests/test_surface_poses.py`.
   - `_paint_flora` (still layer and sway frames) no longer paints aphids; `self.aphid_spr` holds one cached aphid surface (3 x 3 px cross with the highlight, as painted today, `SRCALPHA` or colorkey) per light level, and a 2 x 2 honeydew drop (`WORLD["honeydew"]`, dimmed like `_tone`).
   - `_build_blits`: after flora-side items and before ants (aphids sit on the stem under climbers), for each shown cluster with its base in `food_span`: each aphid at `(fx + dx + sway, fy + dy)` exactly as `_paint_flora` placed it (top left `cx - 1, cy - 1`), plus the shift `(dx, dy)` of its `state["aph"]` entry; the sway offset `round(self._stem_x(st, dy))`. The drop: the `aphid_drop` index, 2 x 2 at `(cx - 1, cy + 2)`.
   - `_on_stems` also returns True when a shown cluster is within `food_span` (the aphid blits follow the sway frame).
   - Creatures: `_creature_blit` takes the frame from `poses.creature_frame(cr, now, t0)` with `t0 = self.cr_t0` set from `pose_rng.uniform(0, 4.0)` when `id(cr)` first shows (reset when the creature changes); pass it to `bank.creature(...)`. Placement stays bottom aligned on the ground row (and the up sprite's rule on the stem), so padded frames keep the feet where they are.
   - `_pose_update`: call `aphid_shift` with the span of the view plus `POSE_MARGIN_PX`; sig gains `(creature frame if the creature is in that span else None, tuple of aphid entries, tuple of drop indices for clusters in span)`.
   - Tests: a renderer on a small world with a cluster on a shown stem: the flora layer has no aphid-coloured pixels at the cluster; the blit list holds the aphid sprite at each painted spot; a forced `state["aph"]` entry moves one blit by its offset; a milker at `climb_t` 2.0 adds the drop blit; a creature (beetle) at two clock times one half period apart blits the `base` and `walk` surfaces; `draw` returns False on a second call with nothing changed and no creature.
4. **Perf, screenshots, docs.** Files: `docs/decisions.md`, `docs/status.md`, `docs/owner-review.md` (append only if the build makes a new choice), `docs/owner-todo.md`, `docs/roadmap.md` (mark block 3 built).
   - `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json .screenshots/phase-12-block-3/perf.json` once (the block's one headless run); compare with block 2 (tick 1.098, draw1 3.947, draw2 4.603, CPU 13.63, RSS 157.9) and the phase start (block 8 of phase 11: tick 1.102, draw1 3.974, draw2 4.199, CPU 12.99, RSS 156.9). Over 10 percent: record it and the likely cause; do not tune in a second run.
   - Screenshots: a scratch script in the scratchpad (not committed) that loads the save, places each creature kind in two frames (walk and idle; ladybird on a stem with `lift` and `open`), forces one aphid shift and a milker with a drop, and draws with the game's renderer at zoom 4 into `.screenshots/phase-12-block-3/surface.png` (one strip).
   - Decisions row: grids, sequences, rates, aphids out of the flora layer, perf numbers, build choices beyond the plan. Owner-todo: device check "surface at zoom 3 or 4: creature legs and idle moves, aphids shifting, a drop while an ant strokes them". If draw time is over the 10 percent rule against the phase start, name a phase check in status.md Next.

## Live-save check

None. Draw only: no sim, food, growth or lifecycle change.

## Time budget

About 30 minutes. One headless run on the Pi: the step 4 `tools/perf.py` (about 3 minutes). No new-world runs, no lifecycle run. Screenshots by the scratch script only.

## Data model

None saved. Runtime only: sprite bank pose cache keys with a frame; renderer `poses["aph"]`, `cr_t0` (and the id it belongs to), `aphid_spr`, the drop sprite.

## Effects on other areas

- Runner, other modules, autostart: none.
- Sim: none (no colony rng draws, creatures and aphids unchanged).
- Flora layer: aphids leave it, so `_paint_flora` does a little less; blits gain at most the aphids of 2 or 3 clusters in view (5 to 9 each).
- Performance: measured in step 4; blit rebuilds on sway steps while a cluster is in view in wind.
- `tools/sprite_preview.py` keeps working (default args, `frame=None`).

## Skills and rules the builder must load and keep

- CLAUDE.md (no em dashes, plain commits with no attribution, light checks only, push `dev` at the end, wait once for the CI push run).
- `.claude/skills/build/SKILL.md`.
- Pygame 2.1.2: no APIs newer than 2.1.2. No new dependencies.
- Never draw from the colony's `rng` or `creature_rng` for looks; the renderer's `pose_rng` only.
- A failing seeded test is fixed at its cause, never by pinning another seed.

## Out of scope

- New creature behaviour (crouch as a sim state, a ladybird that walks the stem), threats (phase 13).
- Ants' jaws while digging or sharing (left out in block 1).
- A phase check run beyond the one perf run.

## Left out on purpose

- Leg frames tied to distance travelled: the sheet's pace is per real second, and the woodlouse at 0.8 cells per sim s would barely move its legs; real-clock frames while walking match the approved look.
- The drop falling or the ant's own mouth drop changing: the milker already shows a drop at its mouth; the new one sits under the aphid only.
- Idle moves for a walking springtail or ladybird on the ground: the sheet shows them at rest only.

## Decisions

- Look: approved by the owner, 2026-12-23 (`docs/design/phase-12-block-3.gif`, still `phase-12-block-3-still.png`).
- Provisional (overnight): aphids drawn as blits instead of painted into the flora layer; leg frames on the real clock at the sheet's pace while walking; one shifted aphid per cluster at a time, about every 8 s, 1 to 2 s each; the drop under the nearest aphid in the second half of a stroke; springtail crouch in the last 0.4 s of rest, ladybird wing cases open in the last 0.5 s of its stay and in flight. See `docs/owner-review.md`.

## Next blocks

- Phase 12 is done after this block. If draw time ends over the 10 percent rule against the phase start (phase 11 block 8 numbers), a phase check block (perf on CI and caps) before the merge.

## Next steps

Review round 1: no blocking findings. Phase 12 is done; the merge waits for the owner (phases 10 to 12 on `dev`, device checks in `docs/owner-todo.md`). When the owner merges:

```
git checkout main && git merge --no-ff dev -m "Merge dev into main"
```
```
git checkout dev
```
