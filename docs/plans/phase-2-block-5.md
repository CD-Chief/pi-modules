# Phase 2 block 5: fine ants, views by surface, walking on the back wall

## Goal

Ants are drawn at the real screen pixels (the world stays 400x240 drawn 2x), in side profile on floors, walls and ceilings and in top view on the back wall. Underground, ants can walk anywhere in dug space, as on the glass of a real ant farm.

## Done when

- Every dug (TUNNEL) cell is walkable; sky (AIR) cells still need ground below or a wall beside them.
- An ant's sprite follows what it touches: floor, left wall, right wall or ceiling gives the side profile with the legs on that surface; nothing next to it gives the top view in its walking direction.
- Ants, the queen (winged and not), the shed wings and carried pellets are drawn at screen resolution after the world is scaled; feet sit exactly on the surface they stand on.
- The founding still completes on every tested seed; saves made before this block resume.
- With `--test-workers 50`, headless draw time per frame is no more than 1.5 times this block's start (measured and written in status).

## Design reference

`tools/sprite_preview.py --views` (approved by the owner on the Pi screen, 2026-12-07) and the drafts in `modules/antfarm/sprites.py`: `WORKER_E_FINE_TEXT`, `WORKER_NE_FINE_TEXT` (top view), `WORKER_SIDE_FINE_TEXT` (side profile), `side_views()`. The placement rule is `place_fine()` in the preview: the ant's cell (x, y) covers screen pixels 2x..2x+1, 2y..2y+1; on a floor the sprite's bottom row is screen row 2y+1, against a right wall its right column is 2x+1, and so on; on the back wall the sprite is centred on (2x+1, 2y+1).

## Steps

1. **Back-wall walking.** `modules/antfarm/world.py`: the walk rule becomes `open & (below | left | right | above) | tunnel`, where `tunnel` is a cell of material TUNNEL, in both `_build_walk` (numpy) and `set_cell` (per cell). `modules/antfarm/ants.py`: `surface_normal` also returns `(0, 1)` for a ceiling (solid above only), checked after floor and walls, and `(0, 0)` on the back wall. Add `SURFACE_PREF = 1.0` to `config.py` (weight multiplier for moves onto cells that touch solid; 1.0 means no preference, the owner's choice; a number above 1 makes ants hug surfaces) and apply it in `_step` and `seek`. Tests: `tests/test_world.py` (a TUNNEL cell with no solid neighbour is walkable, an AIR cell is not), `tests/test_ants.py` (ceiling normal; an ant crosses an open dug room), `tests/test_founding.py` and `tests/test_nav.py` still pass (founding completes for seeds 1 to 8). Check: pyflakes on the files, `python3 -m pytest -q tests/test_world.py tests/test_ants.py tests/test_nav.py tests/test_founding.py tests/test_colony.py`.
2. **Fine sprite bank.** `modules/antfarm/sprites.py`: `SpriteBank` builds, per leg frame, `worker_top` (8 directions, from the fine top grids), `worker_side` (from `side_views`), and the same for the queen from new fine queen grids: `QUEEN_E_FINE_TEXT`, `QUEEN_NE_FINE_TEXT`, `QUEEN_SIDE_FINE_TEXT`, drafted on the worker's body plan at about 1.6 times the length with a much larger gaster, plus a fine winged queen in side profile (wings folded back over the gaster, two frames for the shedding) and a fine wings item. Carried pellets become 3x3 screen pixels. `sprite_for(ant)` picks by normal: floor `(0, -1)` and ceiling `(0, 1)` use E or W by the horizontal part of `ant.dir` (keep the last one when the ant moves straight up or down); walls use N or S by the vertical part; `(0, 0)` uses the top view in `ant.dir`. Keep the old 2x grids (the preview's `--compare` uses them) but nothing in the farm draws them. Tests in `tests/test_sprites.py`: all keys built for both frames and both kinds; a wall sprite is taller than wide with its leg pixels on the wall side; `sprite_for` for each normal; unknown letters raise. Check: `python3 -m pytest -q tests/test_sprites.py tests/test_sprite_preview.py`; the owner can look at the queen with step 4's preview.
3. **Renderer at screen resolution.** `modules/antfarm/render.py`: keep the scene at 400x240, but scale it to a cached screen-size surface only when the scene changes; each frame blits that, then the fine sprites at screen positions from a new `place_fine(w, h, x, y, normal)` in `sprites.py` (rule above), the wings item and pellets (`pellet_pos` in screen pixels, just past the head). `_build_blits` works in screen pixels. Remove the per-frame `pygame.transform.scale` of the full frame. Tests in `tests/test_render.py`: a worker on a floor has its lowest drawn pixel on screen row 2y+1; a climbing worker's leg pixels touch the wall column; a top-view worker is centred; nothing is drawn when nothing changed (as now). Check: `python3 -m pytest -q tests/test_render.py tests/test_modules.py`, screenshots (`main.py --screenshot`, seed 42, at about 2000 and 20000 ticks, `--test-workers 20`) into `.screenshots/phase-2-block-5/`, compared with the preview; draw time before and after with `--test-workers 50` from the stats (`draw_ms`), written in status.
4. **Preview uses the farm's choice.** `tools/sprite_preview.py`: `--views` calls `sprites.place_fine` and `SpriteBank.sprite_for` (through small stand-in ant objects) instead of its own copies, and adds the queen walking the chamber; the zoom rows show the queen's side and top views. Tests in `tests/test_sprite_preview.py` updated. Check: `python3 -m pytest -q tests/test_sprite_preview.py`; a `--views --png` picture into `.screenshots/phase-2-block-5/`.
5. **Docs.** `docs/decisions.md` rows (below), `docs/status.md`, README "Drawing the ant sprites" (which grids the farm uses now, how views are chosen), `docs/owner-todo.md` (look at the farm on the Pi screen at arm's length; refine the grids with the preview; CPU with `--test-workers 20` full screen). Commit.

## Data model

None in the save file: `normal` is derived, ants and world are stored as before (format 1). New constant `SURFACE_PREF` in `config.py`. Walkability is derived, so old saves get the new rule on load.

## Effects on other areas

- Navigation: more cells are walkable underground, so distance fields cover more cells (rebuild time can rise a little; it stays recorded in `m_nav_ms`).
- Founding: the queen may cross her chamber over the back wall instead of along its walls; her task logic is unchanged.
- Mound and plug: the one-sided mound and the plug at the top of the shaft were forced by "no ceiling walking". That limit is gone after this block; changing them is a later decision, not this block.
- Drawing: one cached scaled scene plus small blits replace the per-frame full scale; CPU should fall or stay level.
- Sky, clouds, backlight: unchanged.

## Skills and rules for the builder

- CLAUDE.md rules: `dev` only, one commit per step, plain messages with no attribution, no em dashes, light checks only.
- Before screenshots or anything graphical, check `free -m`; do not open Chromium. Use `main.py --screenshot` and the preview's `--png`.
- No new dependencies. numpy for whole-grid work, plain lists for per-cell loops (decisions.md).

## Out of scope

- Smooth movement between cells (ants still step one cell, 2 screen pixels, at a time).
- A two-sided mound or a plug above the chamber (now possible, later decision).
- Ants carrying brood, food or alarm behaviour (phase 3 and later).
- Changing how often ants prefer surfaces beyond the `SURFACE_PREF` constant.

## Left out on purpose

- A diagonal side profile for slopes: on a staircase the floor profile reads fine and saves a set of sprites.
- Mixing 2x and fine ants: one style everywhere is simpler and matches the owner's choice.

## Decisions

Owner, 2026-12-07, after the `--compare` and `--views` previews on the Pi screen:

- Ants drawn at the real screen pixels ("fine looks great"); the world stays 400x240 at 2x.
- Side profile on floors and walls (and ceilings), top view on the back wall, like Terraria's wall spiders.
- Underground, ants walk anywhere in dug space (the back wall); above ground they still need ground or a wall. No built-in preference for surfaces (`SURFACE_PREF = 1.0`).
- The sprite drafts (top and side) are approved as a start; the owner may refine the grids with the preview.

## Next steps

Round 1: no blocking findings. Phase 2 has no open block. Run the long checks through the test-runner when you name the time, then merge:

```
/clear
```
```
Use the test-runner agent to run the long checks from CLAUDE.md (full suite and the headless soak)
```
```
git checkout main
```
```
git merge --no-ff dev -m "Merge dev into main"
```
```
git checkout dev
```
