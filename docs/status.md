# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 2 block 3 built on `dev`: world and colony state to JSON (`modules/antfarm/state.py`, `World.to_state`), atomic save file (`runner/savefile.py`), the farm saves every 5 sim minutes and on clean exit and resumes on start, `--new-world`, `--persist`, SIGTERM saves, `objects` in stats, `tools/soak.py`. Light checks pass (pyflakes clean; tests for the touched files pass). Not run: the full suite and the 1,000,000 tick soak (test-runner).

Restart check (seed 42, 20000 ticks, then `--ticks 0`): ground rows y >= 144 identical, resumed at sim time 2000 s, save 27 KB, 32 ms. Short soak (48000 ticks, 50 workers): PASS, tick_ms_avg 0.57, rss 104.7 MB, objects 39295 (flat), m_save_ms 33.7, m_save_kb 37.3.

## Next block

Phase 2 block 3 review round 1 (2026-12-07): fix the findings (1 blocking: the Sky is built from the settings seed, not the saved world's seed, on resume; 1 minor: `tools/soak.py` divides by zero when old records lack `objects`). Next: `/fix docs/plans/phase-2-block-3-review.md`. Then phase 2 is merged into `main` and phase 3 is planned.

## Saved-data changes on dev, not on main

Save file format 1 is new: `data/antfarm/save.json` (+ `save.prev.json`, `save.bad.json`). Later changes must be additive (`state.ANT_DEFAULTS`, `.get`) or raise `FORMAT`. New stats keys `objects`, `m_grains`, `m_nav_cache`, `m_saves`, `m_save_ms`, `m_save_kb`, and earlier `m_dug`, `m_spoil`, `m_nav_builds`, `m_nav_ms`.

Additive settings keys `backlight`, `test_workers`, `save_path`, `new_world` (run time, CLI only); CLI options `--at`, `--sky-speed`, `--test-workers`, `--new-world`, `--persist`; stats keys `flips`, `brightness`, `m_sun_elev`, `m_light`, `m_ants`, `m_walking`, `m_queen`, `m_items`.

## Open owner decisions

- Phase 2 block 3, provisional (overnight): save every 5 sim minutes and on clean exit; new world only with `--new-world` (no touch gesture); headless and screenshot runs leave the save alone unless `--persist`, and a save wins over `--seed`. See `docs/owner-review.md`.
- Phase 2 block 2, provisional (overnight): nest shape A over B and C, spoil coloured by layer, mound on the back side only (forced by floor-and-wall walking), founding about 50 minutes, seal at the top of the shaft (`docs/design/phase-2-block-2.html`). See `docs/owner-review.md`.

- Phase 2 block 1, provisional (overnight): shape A over B and C (`docs/design/phase-2-block-1.html`); walking pace and the queen's landing scene. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).
- Phase 1 block 2, provisional (overnight): cloud style A, night backlight 40 of 255 with 60 s tap wake, ground 20 percent darker at night, slow cloud drift with 40 percent cover.

## Not yet run (long checks, screens)

Full test suite via the test-runner not run (the light run of all tests passed). On device, not run: fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
