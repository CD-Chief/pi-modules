# Phase 11 block 8: brood look (low heaps, varied cocoons, a little life)

## Why

- Goal: the owner finds the packed brood rows and the pupa pyramid too orderly, and the cocoon reads as a brick (owner, 2026-12-23, roadmap phase 11 "Brood look (block 8)"). Look approved: `docs/design/brood-look.png`, option D and "Pupa room, low heap", drawn by `docs/design/brood-look-sheet.py`.
- Evidence: `brood._fit` packs rows from the far wall and `brood._heap` stacks pupae 5, 4, 3 (phase 9 block 3); every cocoon is the one `COCOON_FINE_TEXT` sprite with the dark tip at the same end; nothing in the pile moves.
- How: each brood item gets look keys once (shape, side, shade, spot, drop order) from a look rng that is not the colony's rng, so the sim does not change. The layout drops items in their drop order onto the floor with the sheet's drop and roll rule, so the same items always give the same picture and an item only moves when it is moved, changes stage, or something under it goes. The renderer swaps a few items to a second frame now and then (wriggle, twitch).
- Alternative: keep the packing and only vary the sprites (sheet panel "C with varied cocoons"). Rejected by the owner (D chosen).
- Risk: (1) the heap must stay where the nurses stand, or feeding looks wrong; the heap is centred near the stand cells (`PILE_STAND`), and the pile anchor and nav fields do not change, so walks and balance do not change. (2) Drawing cost: the layout runs only when `brood_rev` changes, as today; animation touches at most `BROOD_ANIM_MAX` items. `tools/perf.py` measures it.
- How we will know: the new test file passes (deterministic layout, reach, no floating, no overlap with the store, mirrors, look keys kept by a carried cocoon); perf within farm noise of the block 7 numbers; a screenshot of a chamber with the game's own code.

Not a light plan: 5 steps, additive save keys in brood items, drawing.

## Goal

Brood lies in low loose heaps like the food heap: one heap on the flattest floor near where nurses stand, pupae in the middle, larvae beside, eggs in a small clump at one end, about 1 in 7 larvae on its own. Pupa rooms hold one low loose heap. Cocoons come in six shapes, either way round, three silk shades; larvae face either way. Larvae lift their heads and wriggle now and then, cocoons twitch when a nurse passes or a neighbour is picked up.

## Done when

- `SpriteBank.brood_sprite(item)` gives one of 6 cocoon shapes x 2 sides x 3 tones for a pupa, a larva flipped when `flip`, and the wriggle frame on request; an item without look keys gives today's sprite (tests that build bare dicts keep working). A carried cocoon (`carrying` "pupa" or "brood") is drawn with the held item's look.
- Every brood item has `shape`, `flip`, `tone`, `spot`, `order`, `stray` after `B.dress(brood, rng)`; dressing twice changes nothing; existing keys win. A stage change (egg to larva, larva to pupa) and a nurse setting an item down clear `spot`, `order` and `stray` (re-dressed), and keep `shape`, `flip`, `tone`. The colony rng's state is the same with and without dressing (test).
- `B.pile_layout(brood, nest)` (same signature, same `[(item, left, top)]` result): deterministic; each item's middle half rests on the floor or on brood drawn before it (nothing floats); every top is at most `BROOD_REACH` (7) px above the floor under it while the heap fits the floor, and never above the chamber top; pupae centred on the longest flat run within `HEAP_NEAR` cells of the anchor; in the founding chamber without a finished pantry no item overlaps the store heap's span; mirrored chambers give mirrored layouts; removing the last-dropped item moves nothing else.
- Old layout tests that pinned the rows are replaced (list in step 3); `test_brood_rooms.py` tests (two piles do not overlap, room pile stays inside) pass unchanged.
- The renderer swaps at most `BROOD_ANIM_MAX` items at a time to their second frame, only in piles in view; with no ants and no hungry larvae the twitch rate is the rare spontaneous one (test with a fake clock).
- pyflakes clean; step test files pass; CI push run green; `tools/perf.py` draw1 and draw2 medians within 10 percent of the block 7 run on the same machine (or the rise recorded); screenshot in `.screenshots/phase-11-block-8/`.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. The new test file is `tests/test_brood_look.py`; step 3 also changes `tests/test_brood.py`.

1. **Cocoon and larva sprites.** Files: `modules/antfarm/sprites.py`, `modules/antfarm/palette.py` (only if a light silk colour is needed), `tests/test_brood_look.py`.
   - `COCOON_FINE_TEXT` becomes a tuple of the six grids from `docs/design/brood-look-sheet.py` `COCOONS` (index 0 today's; 1 plump, 2 long, 3 young without the dark tip, 4 tilted up, 5 tilted down), with the `h` light silk key. Keep a name `COCOON_FINE_TEXT0` or index 0 for code and tests that read today's size (`test_brood.py::test_sizes` reads `COCOON_FINE_TEXT`; update it to `[0]`).
   - Tones `COCOON_TONES = (0.0, 0.4, 0.8)` with the sheet's colour rule (`C` mix of cocoon and cocoon shade by tone, `c` shade towards (120, 95, 65) by tone x 0.5, `h` cocoon mixed 0.35 towards (255, 250, 235), `M` meconium). Build per light level, as today's brood: keys `("pupa", shape, flip, tone_i)`, `("larva", size, flip)`, `("larva_up", size, flip)`. 6 x 2 x 3 + 3 x 2 x 2 + 1 = 49 small surfaces per level, 9 levels: under 500 surfaces of at most 10x5 px.
   - Wriggle frame `LARVA_UP_FINE_TEXT` (3 grids, the builder draws them): the same larva with its head end (the end away from the gut's tail, the `G` end on the left in today's grids) one pixel higher, same width and bottom row; height may grow by one row (then the layout uses the taller size only for drawing, the sprite is placed with its bottom row on the same pixel). Show them in `tools/sprite_preview.py` if it lists brood (check), and in the step 5 screenshot.
   - `brood_sprite(item, light, up=False)`: reads `shape` (default 0), `flip` (default False), `tone` (index, default 0); `up` picks the wriggle frame for larvae and is ignored otherwise (a cocoon twitch is a 1 px offset, step 4). `brood_key` follows. `B.SIZES` gets the sizes per shape: add `B.sprite_size(item)` that returns (w, h) for the item's shape (shapes are 8 to 10 px wide, 4 to 5 high); `size_key` stays for code that wants the stage.
   - `carried_pupa`: `carrying == "pupa"` uses `ant.held` when set (today it draws a bare pupa).
   - Tests: every shape parses, widths 8 to 10 and heights 4 to 5, a flipped sprite is the mirror, three tones differ, a bare item gives today's cocoon at (9, 4), the held item's look is drawn for a carried cocoon, the larva up frame has the same bottom row width.
2. **Look keys.** Files: `modules/antfarm/brood.py`, `modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/state.py`, `modules/antfarm/config.py`, `tests/test_brood_look.py`.
   - `B.dress(brood, rng)`: for each item, missing keys get `shape` from `rng.choice(COCOON_SHAPE_PICK)` (`(0, 0, 1, 2, 3, 4, 5)`, the sheet's weights), `flip` `rng.random() < 0.5`, `tone` `rng.choice((0, 0, 1, 2))` (index into `COCOON_TONES`, the sheet's mostly plain pick), `spot` `rng.gauss(0.0, 1.0)` clamped to -2.5 to 2.5, `stray` (larvae only) `rng.random() < C.BROOD_STRAY_P` with `stray_at` `rng.random()` (a place along the floor, 0 to 1), `order` one more than the largest `order` in the brood list (0 when none). Called by the renderer before `pile_layout` when `brood_rev` changed (render.py `_build_blits`), and by `colony_from_dict` after load is not needed (keys are saved; missing ones are dressed at the next draw).
   - Look rng: `Colony.look_rng = random.Random(world seed * 7919 + 17)`; not saved; after load seeded the same way plus `q.laid` so a restart does not repeat the same looks. It is never the colony's `rng`.
   - Re-dress points (pop `spot`, `order`, `stray`, `stray_at`; keep `shape`, `flip`, `tone`): `brood._sub` where an egg becomes a larva and a larva becomes a pupa; `workers.py` where a nurse puts a held item down (the `move` task, line ~679, and any other place that appends `a.held` back, including `colony.py` line ~682 when a carrier dies).
   - Config, a "phase 11 block 8, brood look" group: `BROOD_REACH = 7` (px, a worker's height), `HEAP_NEAR = 14` (cells in from the anchor that the pupa centre may use), `BROOD_STRAY_P = 1 / 7`, `HEAP_SPREAD = {"pupa": 6, "larva": 10, "egg": 3}` (px, gauss spread times `spot`), `LARVA_OFF = 20` (px from the pupa centre towards the entry), `EGG_OFF = 8` (px beyond the pupa heap's wall-side edge, clamped inside the floor), `COCOON_SHAPE_PICK`, `COCOON_TONES` (or keep the tones in sprites.py; one place only).
   - Saved data: the keys live in the brood dicts, which `state.colony_to_dict` already copies. Add the six keys to the `brood` row of the migration key table in `state.py` (line ~379), as not coordinates (`spot` and `stray_at` are relative). Round-trip test: a dressed brood list survives save and load equal.
   - Tests: dressing is idempotent; saved keys win; a stage change clears the place keys and keeps the look; a nurse drop clears them; `col.rng.getstate()` equal before and after `dress`; `order` grows.
3. **Low heap layout.** Files: `modules/antfarm/brood.py`, `tests/test_brood.py`, `tests/test_brood_look.py`.
   - Replace `_fit`, `_pack`, `_heap`, `_top_at` and their constants (`STEP`, `EGG_W`, `EGG_IN`, `ROW_SHIFT`, `WIDEN`, `PUPA_STEP`, `HEAP_ROW`, `HEAP_ROWS`; grep tests and tools for readers first) with a settle layout ported from the sheet's `settle`, `mid_rest` and `flat_centre`, made deterministic:
     - Work in a canonical frame: pixel distance in from the anchor wall (side > 0: `2 * ax + 1 - x`), mirror on output as `_layout_one` does today.
     - Surface: per pixel column of the pile's floor, `2 * max floor y + 2`. Columns: the pile's floor cells; in pile 0 with no finished pantry room in `nest.rooms`, leave out the near-end span the store heap uses (`C.STORE_IN + C.STORE_ROWS[0] * C.STORE_STEP + 2` px from the near end).
     - Centre: the middle of the longest run of one floor row among columns 1 to `HEAP_NEAR` cells in from the anchor (ties: nearest `sum(PILE_STAND) / 2` cells in). Pupae at the centre, larvae (non-stray) at centre + `LARVA_OFF` towards the entry, eggs at the wall side of the pupa heap's span minus `EGG_OFF`, clamped inside; a stray larva at `stray_at` along the whole floor. A pupa-only pile (pupa rooms) is one heap at the centre with `HEAP_SPREAD["pupa"] * 1.5`.
     - Drop order: items sorted by (`order`, then list index); items without `order` (bare test dicts) use their list index. x = group centre + `spot` x spread (bare dicts: `spot` 0, so the candidate walk below spreads them). Roll off a high spot to the lower side as in the sheet (16 steps at most; on a tie roll towards the entry, no rng). If the resting top is above `floor - BROOD_REACH`, try candidates at x + k x (width) for k = 1, -1, 2, -2, ... across the allowed columns and take the first within reach, else the lowest found; never above the chamber top (`chamber_top`). Soft top: the sheet's 1 px sink only where the item rests on brood (not by chance). Update the surface after each item as the sheet does.
     - Drawing order: the drop order (later items on top).
   - Replace in `tests/test_brood.py`: `test_pile_layout` (keep the box, count, determinism checks; drop the far-edge first pupa and stage order asserts), `test_pile_layout_mirrors` (keep, mirrored lefts and equal tops), `_old_layout` and `test_small_piles_keep_layout` (remove), `test_big_pile_stays_below_chamber_top` (keep), `test_pupa_heap_rows`, `test_two_pupae_one_row`, `test_mixed_pile_keeps_the_old_layout` (remove; new heap tests in `test_brood_look.py`), `test_heap_mirrors` (keep the mirror check on the new heap).
   - New tests in `test_brood_look.py`: no item floats (the middle half of each item's bottom row touches the floor or an earlier item's pixels); reach 7 px with 12 items on an 18-cell flat room; 30 items on a short floor stay inside the chamber; no overlap with `store_layout(nest, n)` boxes in pile 0; removing the highest-`order` item leaves every other position equal; eggs lie on the wall side of the pupae, larvae on the entry side (strays aside); the pupa centre is within `HEAP_NEAR` cells of the anchor.
4. **A little life.** Files: `modules/antfarm/render.py`, `modules/antfarm/config.py`, `tests/test_brood_look.py`.
   - A small pure helper (in `brood.py`, no pygame), `anim_pick(state, items, near, now, rng)`: keeps `{id(item): (until, kind)}` for at most `BROOD_ANIM_MAX` (3) items. Each `BROOD_ANIM_CHECK_S` (0.5 s) of the renderer's clock: a larva starts a wriggle with chance `WRIGGLE_RATE * check` (1 / 40 per s), times `WRIGGLE_HUNGRY` (3) when `hunger >= C.LARVA_DANGER / 2`; a pupa starts a twitch with chance `TWITCH_RATE * check` (1 / 900 per s) on its own, or `TWITCH_NEAR_P` (0.25) once when a worker's cell is within `TWITCH_NEAR` (3) cells of it (`near` given by the renderer from the ants already in the blit loop), or always when an item within 10 px of it left the pile (the renderer compares the previous layout's items with the new one on a rebuild). Wriggle lasts `WRIGGLE_S` 1.2 s and swaps frames every `ANIM_SWAP_S` 0.3 s; a twitch lasts `TWITCH_S` 0.6 s (1 px up on odd swaps). Expired entries drop; a removed item drops.
   - Renderer: its own `random.Random(world seed + 31)` for this (not the colony's); only piles whose chamber box meets the view are checked; the blits of animated items are swapped in place in a copy of `pile_blits` (the cached list is not rebuilt); an active animation marks the frame changed only on a swap, so a still pile adds no redraws.
   - Tests (fake clock, fake rng): never more than 3 animated; a twitch starts when a worker is near and not when none is; hungry larvae wriggle more over 1000 checks than fed ones; a frame swap happens every 0.3 s while active and the item returns to frame 0 after; the renderer with a colony in view and a fake clock gives a changed draw at a swap and none after the animation ends (in `tests/test_render.py` only if a test there already builds a colony with brood; else a direct helper test).
5. **Perf, screenshot, docs.** Files: `docs/decisions.md`, `docs/status.md`, `docs/owner-review.md`, `docs/owner-todo.md`.
   - `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json .screenshots/phase-11-block-8/perf.json` once (the block's one headless run); compare with block 7's numbers in decisions (or the phase 11 block 4 row).
   - Screenshot: a scratch script in the scratchpad (not committed) that builds the founding chamber and a pupa room from `tests/data/save-400x240.json.gz` (or the fixture colony the brood tests use), dresses the brood, draws with the game's renderer at zoom 4 into `.screenshots/phase-11-block-8/heap.png` and `pupa-room.png`, plus a 3-frame strip of a wriggle and a twitch `anim.png`.
   - Decisions rows: the layout rule, look keys and look rng, anim rates, perf numbers, build choices beyond the plan. Owner-todo: device check "brood heap and wriggle on the farm at zoom 3 or 4".

## Live-save check

None: the block draws differently but changes no balance (no colony rng draw, the pile anchor, stand cells and nav fields stay).

## Time budget

About 30 minutes. One headless run on the Pi: the step 5 `tools/perf.py` (about 3 minutes). No new-world runs, no lifecycle run (no balance change). Screenshots by the scratch script only.

## Data model

Brood item dict, additive keys (read with defaults; a missing key is dressed at the next draw):
- `shape` int 0 to 5 (cocoon grid; kept from egg through pupa so a pupa keeps the look it was dressed with)
- `flip` bool (mirror)
- `tone` int 0 to 2 (index into `COCOON_TONES`)
- `spot` float -2.5 to 2.5 (gauss offset in spreads from the group centre)
- `order` int (drop order; larger is dropped later and drawn on top)
- `stray` bool (larvae; lies on its own), `stray_at` float 0 to 1 (where along the floor)

Not saved: `Colony.look_rng`, the renderer's animation state and rng.

## Effects on other areas

- Runner, other modules, autostart: none.
- Performance: layout only on `brood_rev` changes (as today); a few blit swaps; perf measured in step 5.
- Nurses, feeding, nav: none (anchor and stand cells unchanged).
- Phase 12 block 2 (callow coming out of a cocoon) will draw from the pupa's `shape`, `flip`, `tone`.

## Skills and rules the builder must load and keep

- CLAUDE.md (no em dashes, plain commits with no attribution, light checks only, push `dev` at the end, wait once for the CI push run).
- `.claude/skills/build/SKILL.md`.
- Pygame 2.1.2: no APIs newer than 2.1.2. No new dependencies.
- The colony's `rng` must not be drawn for looks (tests pinned to seeds would move); use the look rng and the renderer's own rng.

## Out of scope

- The callow coming out, the queen laying anim (phase 12 block 2).
- Nurse moves within a pile to tidy the heap; brood sorted by size beyond the three groups.
- Changing the pile anchor, `PILE_STAND`, `PILE_CAP` or where nurses stand.

## Left out on purpose

- Heap in the middle of the whole chamber's flattest floor, as drawn in the sheet: nurses stand 3 to 6 cells from the anchor; moving them would change walks (balance) and need a live-save check.
- Random eggs side per pile (the sheet picks a side by chance): fixed wall side keeps the layout free of rng and the eggs out of the walking path.
- A twitch sprite: a 1 px offset reads as a twitch at zoom 3 and adds no surfaces.

## Decisions

- Look: approved by the owner, 2026-12-23 (`docs/design/brood-look.png`, D and pupa room low heap).
- Provisional (overnight): heap centred within `HEAP_NEAR` 14 cells of the pile anchor (near the nurses' stand cells), not on the chamber's flattest floor anywhere; eggs on the wall side, larvae on the entry side. See `docs/owner-review.md`.
- Provisional (overnight): wriggle frames (head end 1 px up) drawn by the builder, not in the approved sheet; rates `WRIGGLE_RATE` 1 / 40 per s (x3 hungry), `TWITCH_RATE` 1 / 900 per s, `TWITCH_NEAR_P` 0.25, at most 3 at a time. See `docs/owner-review.md`.

## Next blocks

None: block 8 is the last block of phase 11. After its review, phase 11 is done; the merges of phases 10 and 11 wait for the owner. Phase 12 (small animations) only when the owner asks.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-11-block-8.md
```
Unattended, in the terminal:
```
pwsh scripts/run-block.ps1 docs/plans/phase-11-block-8.md -OpusEffort medium
```
Unattended, detached:
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-11-block-8.md -OpusEffort medium > .run-block/block.log 2>&1 &
```
