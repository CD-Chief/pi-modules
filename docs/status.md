# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phase 1 block 1 built and reviewed (round 1, no blocking findings). Phase 1 block 2 built on `dev` (sun and sky clock, backlight, frame skipping, sky colours and stars, clouds and weather hook, renderer wiring, README). Light checks pass (58 tests, pyflakes clean). Screenshots in `.screenshots/phase-1-block-2/` (noon, dawn, dusk, night) match the demo look. Ground at night is 0.75 (1/8 rounding), not 0.8.

## Next block

Phase 1 block 2 reviewed, round 1: no blocking findings (3 minor: weather hook redraw signal for phase 6, night ground 0.75 matches the demo, device checks still by hand). Phase 1 is complete on `dev`; the owner still does the block 2 device checks in docs/owner-todo.md and merges `dev` into `main`.

Phase 2 block 1 planned: `docs/plans/phase-2-block-1.md` (ant sprites, stop-start walking, the queen's landing, `--test-workers`), demo `docs/design/phase-2-block-1.html`. Next: build it. Then block 2 (BFS, digging, the queen's chamber) and block 3 (save and resume, soak).

## Saved-data changes on dev, not on main

Additive settings key `backlight` (defaults built in) and new CLI options `--at`, `--sky-speed`; stats records gain `flips`, `brightness`, `m_sun_elev`, `m_light`. No save files.

## Open owner decisions

- Ant sprite: size settled (slim, 6x2 cells, 4-cell tunnels; see decisions.md). Phase 2 block 1, provisional (overnight): shape A (the size demo's shape) over B (side profile) and C (antennae); see `docs/design/phase-2-block-1.html`.
- Phase 2 block 1, provisional (overnight): walking pace (workers 6 cells/s, queen 3, pauses 0.3 to 2 s) and the queen's landing scene (fly in, shed wings left on the ground, search 30 to 90 s). See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).
- Phase 1 block 2, provisional (overnight): cloud style A, night backlight 40 of 255 with 60 s tap wake, ground 20 percent darker at night, slow cloud drift with 40 percent cover. See `docs/owner-review.md` and `docs/design/phase-1-block-2.html`.

## Not yet run (long checks, screens)

Full test suite not run by the test-runner. Block 2 on device, not run overnight: fullscreen CPU with sky and clouds (target under 10 percent, browser closed), backlight falling to 40 and restoring on Escape, `--sky-speed 720` day watch, tap-to-wake by hand. Headless `--ticks 100000` run done: exact 60 s steps, rss flat at about 103 MB.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
