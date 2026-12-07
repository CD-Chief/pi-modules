# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 2 block 2 built on `dev`: SPOIL material, `world.walk` cache and `world.version` (world.py), BFS fields and `Nav` cache (`nav.py`), `Ant.seek`, the nest plan (`nest.py`), spoil grains, mound and `lift` in `colony.py`, the queen's digging, carrying and sealing (phases `digging`, `sealing`, `sealed`), the pellet sprite. Light checks pass (138 tests, pyflakes clean). Not run: the full suite via the test-runner.

Founding, seed 42: sealed in about 2800 sim seconds; 209 cells dug, 197 pellets settled; seeds 1 to 20 at dt 0.1 sealed in 2605 to 3652 s (about 43 to 61 min). Headless `--ticks 48000 --speed 1000 --test-workers 50`: tick_ms_avg 0.61, rss_mb 103 to 104, m_nav_builds 481, m_nav_ms 611, last m_queen `sealed`.

Screenshots in `.screenshots/phase-2-block-2/` (`digging` tick 3902, `chamber` 18461, `sealed` 27960, seed 42, `--at 2026-12-07T12:00`). Difference from the demo: the mound is lower than the 6-row cap (about 4 rows); she rests on the chamber floor at the back wall. Shape A and the spoil colours match.

## Next block

Phase 2 block 2 review round 1 (2026-12-07): no blocking findings; two minor test notes in `docs/plans/phase-2-block-2-review.md` can wait. Next: plan phase 2 block 3 (save and resume, soak).

## Saved-data changes on dev, not on main

New stats keys `m_dug`, `m_spoil`, `m_nav_builds`, `m_nav_ms`. No save files yet; the world now has material 7 (SPOIL), and `surface` rises with the mound (block 3 must save both).

Additive settings key `backlight` and `test_workers` (run time, CLI only); CLI options `--at`, `--sky-speed`, `--test-workers`; stats records gain `flips`, `brightness`, `m_sun_elev`, `m_light`, `m_ants`, `m_walking`, `m_queen`, `m_items`. No save files.

## Open owner decisions

- Phase 2 block 2, provisional (overnight): nest shape A over B and C, spoil coloured by layer, mound on the back side only (forced by floor-and-wall walking), founding about 50 minutes, seal at the top of the shaft (`docs/design/phase-2-block-2.html`). See `docs/owner-review.md`.

- Phase 2 block 1, provisional (overnight): shape A over B and C (`docs/design/phase-2-block-1.html`); walking pace and the queen's landing scene. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).
- Phase 1 block 2, provisional (overnight): cloud style A, night backlight 40 of 255 with 60 s tap wake, ground 20 percent darker at night, slow cloud drift with 40 percent cover.

## Not yet run (long checks, screens)

Full test suite via the test-runner not run (the light run of all tests passed). On device, not run: fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
