# Owner review

## Plan phase 1 block 2, docs/plans/phase-1-block-2.md, 2026-12-07

Demo for all four: `docs/design/phase-1-block-2.html` (open it in a browser; the live panel at the bottom has a sun slider).

1. **Cloud style.** Options: A, flat stacked blocks as in the approved block 1 demo; B, rounder puffs with a shaded underside. Chose A: it matches the look already approved and is the simplest sprite. Depends: `modules/antfarm/sky.py` (cloud sprite function). Change later: small, one function.
2. **Night backlight.** Options: dim to a low level, turn fully off, leave on. Chose dim to 40 of 255, full from sun +3 degrees, night level from -6, a tap wakes it for 60 s. Keeps the farm visible at night without lighting the room. Depends: `runner/settings.py` defaults, `runner/backlight.py`. Change later: none in code; set `"backlight": {"night": N, "wake_seconds": S}` (or `"enabled": false`) in `settings.local.json`.
3. **Ground at night.** Options: none, slight (20 percent darker), strong (45 percent). Chose slight: the sky carries the night, the soil stays readable for watching ants under a dimmed backlight. Depends: `NIGHT_GROUND_DIM` in `modules/antfarm/config.py`. Change later: one constant.
4. **Cloud drift and cover.** Options: the demo's fast drift (a cloud crosses in 1 to 2 minutes) or a slow drift. Chose slow, 0.2 to 0.6 cells per real second (11 to 33 minutes to cross), 40 percent cover by default. Calmer to watch and fewer screen redraws, which saves CPU. Depends: `CLOUD_SPEED`, `DEFAULT_CLOUD_COVER` in `modules/antfarm/config.py`. Change later: constants.
