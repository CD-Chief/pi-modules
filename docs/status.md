# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Repo and block workflow set up on `dev`. Roadmap revised with the owner's additions (founding queen, fresh terrain per world, real day cycle and weather, pheromone foraging, alarm and attackers, tuning data). Grid and look approved in `docs/design/phase-1-block-1.html`. Phase 1 block 1 built (runner, CLI, settings, palette, terrain, renderer, ant farm module, tuning data, README) and reviewed: round 1, no blocking findings, four minor notes in `docs/plans/phase-1-block-1-review.md`. Phase 1 block 2 planned overnight: `docs/plans/phase-1-block-2.md` (sun position, sky clock, backlight, frame skipping, sky colours, stars, clouds, weather hook), demo `docs/design/phase-1-block-2.html`.

## Next block

Build phase 1 block 2: `/build docs/plans/phase-1-block-2.md`.

## Saved-data changes on dev, not on main

None.

## Open owner decisions

- Ant sprite: size settled (slim, 6x2 cells, 4-cell tunnels; see decisions.md). The exact hand-drawn shape comes from the phase 2 sprite demo; an overnight run may pick it provisionally, logged in docs/owner-review.md.
- Majors: species switch or larger worker class (phase 7).
- Phase 1 block 2, provisional (overnight): cloud style A, night backlight 40 of 255 with 60 s tap wake, ground 20 percent darker at night, slow cloud drift with 40 percent cover. See `docs/owner-review.md` and `docs/design/phase-1-block-2.html`.

## Not yet run (long checks, screens)

Full test suite not yet run by the test-runner. Block 1 on device: fullscreen CPU measured 9.4 to 10.6 % with the owner's browser still open (recheck with `top` with it closed); tap and Escape on the touchscreen not checked by hand.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
