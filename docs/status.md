# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 2 block 2 built on `dev`: SPOIL, `world.walk` and `world.version`, BFS fields and `Nav` (`nav.py`), `Ant.seek`, the nest plan (`nest.py`), spoil grains and mound, the queen digs, carries and seals, the pellet sprite. Light checks pass (138 tests, pyflakes clean). Not run: the full suite via the test-runner.

Founding: seeds 1 to 20 at dt 0.1 sealed in 2605 to 3652 s (43 to 61 min). Headless `--ticks 48000 --speed 1000 --test-workers 50`: tick_ms_avg 0.61, rss_mb 103 to 104, m_nav_builds 481, m_nav_ms 611, last m_queen `sealed`.

Screenshots in `.screenshots/phase-2-block-2/` (seed 42); the mound is lower than the 6-row cap (about 4 rows), shape A and the spoil colours match the demo.

## Next block

Phase 2 block 2 review round 1: no blocking findings (two minor test notes can wait).

Phase 2 block 3 planned (2026-12-07): `docs/plans/phase-2-block-3.md`, save and resume (`data/antfarm/save.json` every 5 sim minutes and on clean exit, `--new-world`, `--persist`), object counts in stats, `tools/soak.py`; the 1,000,000 tick soak is for the test-runner. Next: build it. Last block of phase 2.

## Saved-data changes on dev, not on main

New stats keys `m_dug`, `m_spoil`, `m_nav_builds`, `m_nav_ms`. No save files yet; the world now has material 7 (SPOIL), and `surface` rises with the mound (block 3 must save both).

Additive settings key `backlight` and `test_workers` (run time, CLI only); CLI options `--at`, `--sky-speed`, `--test-workers`; stats keys `flips`, `brightness`, `m_sun_elev`, `m_light`, `m_ants`, `m_walking`, `m_queen`, `m_items`.

## Open owner decisions

- Phase 2 block 3, provisional (overnight): save every 5 sim minutes and on clean exit; new world only with `--new-world` (no touch gesture); headless and screenshot runs leave the save alone unless `--persist`, and a save wins over `--seed`. See `docs/owner-review.md`.
- Phase 2 block 2, provisional (overnight): nest shape A over B and C, spoil coloured by layer, mound on the back side only (forced by floor-and-wall walking), founding about 50 minutes, seal at the top of the shaft (`docs/design/phase-2-block-2.html`). See `docs/owner-review.md`.

- Phase 2 block 1, provisional (overnight): shape A over B and C (`docs/design/phase-2-block-1.html`); walking pace and the queen's landing scene. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).
- Phase 1 block 2, provisional (overnight): cloud style A, night backlight 40 of 255 with 60 s tap wake, ground 20 percent darker at night, slow cloud drift with 40 percent cover.

## Not yet run (long checks, screens)

Full test suite via the test-runner not run (the light run of all tests passed). On device, not run: fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
