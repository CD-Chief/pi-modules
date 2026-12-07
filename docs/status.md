# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 2 block 5 built on `dev`, reviewed round 1, no blocking findings (one minor: the carried pellet follows `dir`, not the drawn facing, can wait): every dug (TUNNEL) cell is walkable (back wall), ceiling normal `(0, 1)`, back wall `(0, 0)`, `SURFACE_PREF = 1.0` in config. Ants, queen (winged and not), shed wings and 3x3 pellets are drawn at screen pixels by `sprites.place_fine` from a fine `SpriteBank` (side profile on floors, walls, ceilings; top view on the back wall). The renderer scales the 400x240 scene into a cached screen-size surface only when the scene changes. New fine queen grids are drafts (the NE top view was made by turning the E grid 45 degrees). The preview's `--views` now uses the farm's own `sprite_for` and `place_fine` and shows the queen. Light checks pass (pyflakes clean; world, ants, nav, founding seeds 1 to 8, colony, sprites, preview, render, modules, state, resume, savefile tests). Screenshots in `.screenshots/phase-2-block-5/` (`ticks-2000.png`, `ticks-20000.png` with a zoom, `views.png`).

Draw time, headless, 800x480, `--test-workers 50`, 600 frames after 3000 updates, seed 42 (a small bench script, since `--ticks` runs do not draw): block start 1.07 ms per frame, now 1.23 ms (1.15 times, under the 1.5 limit).

Phase 2 block 4 reviewed (round 1, no blocking findings).

## Next block

Phase 2 has no open block. Left: the full test suite and the 1,000,000 tick soak (test-runner, when the owner names the time), then merge `dev` into `main`, then the device checks.

## Saved-data changes on dev, not on main

Save file format 1 is new: `data/antfarm/save.json` (+ `save.prev.json`, `save.bad.json`). Later changes must be additive (`state.ANT_DEFAULTS`, `.get`) or raise `FORMAT`. New stats keys `objects`, `m_grains`, `m_nav_cache`, `m_saves`, `m_save_ms`, `m_save_kb`, and earlier `m_dug`, `m_spoil`, `m_nav_builds`, `m_nav_ms`.

No format change in blocks 4 and 5 (`SHAFT_SLANT`, `SURFACE_PREF` are code constants; walkability, `normal`, `hface`, `vface` are derived, not saved).

Additive settings keys `backlight`, `test_workers`, `save_path`, `new_world` (run time, CLI only); CLI options `--at`, `--sky-speed`, `--test-workers`, `--new-world`, `--persist`; stats keys `flips`, `brightness`, `m_sun_elev`, `m_light`, `m_ants`, `m_walking`, `m_queen`, `m_items`.

## Open owner decisions

- Phase 2 block 3, provisional (overnight): save every 5 sim minutes and on clean exit; new world only with `--new-world` (no touch gesture); headless and screenshot runs leave the save alone unless `--persist`, and a save wins over `--seed`. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full test suite via the test-runner not run (the light run of all tests passed). On device, not run: looking at the fine ants and the queen drafts (block 5), fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
