# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 1 is complete on `dev` (reviewed). Phase 2 block 1 built on `dev`: sprites (`sprites.py`), walking ants (`ants.py`), colony and the queen's landing (`colony.py`), ant layer over a cached scene in `render.py`, `--test-workers N`, stats keys `m_ants`, `m_walking`, `m_queen`, `m_items`. Light checks pass (92 tests, pyflakes clean). Screenshots in `.screenshots/phase-2-block-1/` (flying, shedding, searching, workers, night); seed 42 at tps 10: flying about tick 130, landed 236, shedding 259, searching 357, chosen 1226 (screenshots at 130, 300, 600). Sprites match shape A at the screen size.

Headless `--ticks 36000 --speed 1000 --test-workers 50`: tick_ms_avg 0.68 to 0.80, rss_mb flat at 102.9 (60 records).

## Next block

Phase 2 block 1 reviewed, round 1: no blocking findings (one minor test tightening, `docs/plans/phase-2-block-1-review.md`). Phase 2 block 2 planned: `docs/plans/phase-2-block-2.md` (BFS fields, digging, spoil mound, the queen's shaft and chamber, sealing), demo `docs/design/phase-2-block-2.html`. Next: build it, then block 3 (save and resume, soak).

## Saved-data changes on dev, not on main

Additive settings key `backlight` and `test_workers` (run time, CLI only); CLI options `--at`, `--sky-speed`, `--test-workers`; stats records gain `flips`, `brightness`, `m_sun_elev`, `m_light`, `m_ants`, `m_walking`, `m_queen`, `m_items`. No save files.

## Open owner decisions

- Phase 2 block 2, provisional (overnight): nest shape A over B and C, spoil coloured by layer, mound on the back side only (forced by floor-and-wall walking), founding about 50 minutes, seal at the top of the shaft (`docs/design/phase-2-block-2.html`). See `docs/owner-review.md`.

- Phase 2 block 1, provisional (overnight): shape A over B and C (`docs/design/phase-2-block-1.html`); walking pace and the queen's landing scene. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).
- Phase 1 block 2, provisional (overnight): cloud style A, night backlight 40 of 255 with 60 s tap wake, ground 20 percent darker at night, slow cloud drift with 40 percent cover.

## Not yet run (long checks, screens)

Full test suite via the test-runner not run (the light run of all tests passed). On device, not run: fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
