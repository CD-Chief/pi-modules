# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 2 block 4 built on `dev`: cloud style B (rounded puffs, shaded underside), ground 45 percent darker at full night (`NIGHT_GROUND_DIM = 0.45`; with 8 light levels full night lands on 0.5), slanting founding shaft (`SHAFT_SLANT = 2`, shape B), owner answers recorded, ceiling walking parked. Light checks pass (pyflakes clean; sky, render, nest, founding seeds 1 to 8, spoil, resume, nav tests pass). Night screenshot with 20 test workers: the dark ants still stand out against the sky; no tunnels in that fresh world to check against. Screenshots in `.screenshots/phase-2-block-4/`. Old straight-shaft saves still resume and finish (test).

Phase 2 block 3 (saves) built and reviewed (round 2, no blocking findings).

## Next block

Phase 2 block 4 review round 1: no blocking findings (one minor: the night shot had no tunnels to compare ants against; retake with a dug nest when convenient). Next: build phase 2 block 5, planned, not built: `docs/plans/phase-2-block-5.md` (ants at real screen pixels, views by surface, back-wall walking). Then merge `dev` into `main`, the 1,000,000 tick soak (test-runner) and the device checks.

## Saved-data changes on dev, not on main

Save file format 1 is new: `data/antfarm/save.json` (+ `save.prev.json`, `save.bad.json`). Later changes must be additive (`state.ANT_DEFAULTS`, `.get`) or raise `FORMAT`. New stats keys `objects`, `m_grains`, `m_nav_cache`, `m_saves`, `m_save_ms`, `m_save_kb`, and earlier `m_dug`, `m_spoil`, `m_nav_builds`, `m_nav_ms`.

No format change in block 4 (nest stored as cell lists; `SHAFT_SLANT` is a code constant).

Additive settings keys `backlight`, `test_workers`, `save_path`, `new_world` (run time, CLI only); CLI options `--at`, `--sky-speed`, `--test-workers`, `--new-world`, `--persist`; stats keys `flips`, `brightness`, `m_sun_elev`, `m_light`, `m_ants`, `m_walking`, `m_queen`, `m_items`.

## Open owner decisions

- Phase 2 block 3, provisional (overnight): save every 5 sim minutes and on clean exit; new world only with `--new-world` (no touch gesture); headless and screenshot runs leave the save alone unless `--persist`, and a save wins over `--seed`. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full test suite via the test-runner not run (the light run of all tests passed). On device, not run: fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
