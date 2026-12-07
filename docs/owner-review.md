# Owner review

## Plan phase 1 block 2, docs/plans/phase-1-block-2.md, 2026-12-07

Demo for all four: `docs/design/phase-1-block-2.html` (open it in a browser; the live panel at the bottom has a sun slider).

1. **Cloud style.** Options: A, flat stacked blocks as in the approved block 1 demo; B, rounder puffs with a shaded underside. Chose A: it matches the look already approved and is the simplest sprite. Depends: `modules/antfarm/sky.py` (cloud sprite function). Change later: small, one function.
2. **Night backlight.** Options: dim to a low level, turn fully off, leave on. Chose dim to 40 of 255, full from sun +3 degrees, night level from -6, a tap wakes it for 60 s. Keeps the farm visible at night without lighting the room. Depends: `runner/settings.py` defaults, `runner/backlight.py`. Change later: none in code; set `"backlight": {"night": N, "wake_seconds": S}` (or `"enabled": false`) in `settings.local.json`.
3. **Ground at night.** Options: none, slight (20 percent darker), strong (45 percent). Chose slight: the sky carries the night, the soil stays readable for watching ants under a dimmed backlight. Depends: `NIGHT_GROUND_DIM` in `modules/antfarm/config.py`. Change later: one constant.
4. **Cloud drift and cover.** Options: the demo's fast drift (a cloud crosses in 1 to 2 minutes) or a slow drift. Chose slow, 0.2 to 0.6 cells per real second (11 to 33 minutes to cross), 40 percent cover by default. Calmer to watch and fewer screen redraws, which saves CPU. Depends: `CLOUD_SPEED`, `DEFAULT_CLOUD_COVER` in `modules/antfarm/config.py`. Change later: constants.

## Plan phase 2 block 1, docs/plans/phase-2-block-1.md, 2026-12-07

Demo for all three: `docs/design/phase-2-block-1.html` (open it in a browser; three panels side by side, each with walking workers and a queen landing; tap a panel for full width; sprite sheets at 8x zoom below).

1. **Ant sprite shape.** Options: A, the slim shape from the size demo (legs on both sides, like a view from above, 7 cells with the head tip); B, a true side profile with legs below only; C, A with two antenna pixels (8 cells). Chose A: it is the shape you already saw and liked at this size, and because it is symmetric it reads the same on floors, walls and slopes without extra sprites. Depends: `modules/antfarm/sprites.py` (the grids). Change later: C is a grid swap (small); B is a grid swap plus a sprite variant per wall side (about half a build step).
2. **Walking pace and rhythm.** Options: the size demo's pace (5 to 8 cells a second, short pauses) or slower. Chose workers at 6 cells a second (plus or minus 20 percent per ant), the queen at 3, walking bouts of about 4 s with pauses of 0.3 to 2 s, and small turns. Close to the demo you saw, calm enough to follow by eye. Depends: `WORKER_SPEED`, `QUEEN_SPEED`, `WALK_BOUT_S`, `PAUSE_S`, `TURN_WEIGHTS` in `modules/antfarm/config.py`. Change later: constants only.
3. **The queen's landing.** Options: land straight away and dig, or a short visible founding scene. Chose the scene: she flies in from one side 1 to 4 s after start, lands, grooms and sheds her wings over 6 to 10 s (the wings stay on the ground as a pale mark), then walks 30 to 90 s looking for a flat topsoil spot (up to 60 s more) and waits there for the digging in block 2. Depends: `QUEEN_*` constants in `config.py`, `modules/antfarm/colony.py`. Change later: constants; removing the wings mark is one line.
