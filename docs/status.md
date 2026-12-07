# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Repo and block workflow set up on `dev`. Roadmap revised with the owner's additions (founding queen, fresh terrain per world, real day cycle and weather, pheromone foraging, alarm and attackers, tuning data). Grid and look approved in `docs/design/phase-1-block-1.html`. Phase 1 block 1 built (runner, CLI, settings, palette, terrain, renderer, ant farm module, tuning data, README), not yet reviewed.

## Next block

Phase 1 block 1 review: `/review-block docs/plans/phase-1-block-1.md` (no review file yet). Then plan block 2: sky, day cycle, clouds, dimming.

## Saved-data changes on dev, not on main

None.

## Open owner decisions

- Ant sprite: size settled (slim, 6x2 cells, 4-cell tunnels; see decisions.md). The exact hand-drawn shape comes from the phase 2 sprite demo; an overnight run may pick it provisionally, logged in docs/owner-review.md.
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full test suite and on-device run of block 1 not yet run by the test-runner.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
