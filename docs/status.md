# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are done and merged into `main` (7fa788c, 2026-12-07, at the owner's request). The farm has the real sky and day cycle, a founding queen who lands, sheds her wings and digs a slanting shaft and chamber, fine ants (side profile on surfaces, top view on the back wall), back-wall walking underground, save and resume. Draw time with 50 test workers: 1.23 ms per frame headless.

Carried into phase 3 (in phase 3 block 1, step 5):
- The carried pellet is placed by `dir`, not by the drawn facing (phase 2 block 5 review, minor).
- Night look not checked on a world with a dug nest (phase 2 block 4 review, minor): take a night screenshot with tunnels.

## Next block

Phase 3 (brood and lifecycle), block 1: planned, `docs/plans/phase-3-block-1.md` (the sealed queen raises her first brood: eggs, larvae, cocoons, small pale nanitics; demo `docs/design/phase-3-block-1.html`, approved from screenshots). Next: `/build docs/plans/phase-3-block-1.md`. The two phase 2 carry-overs (pellet by drawn facing, night shot with tunnels) are in its step 5. Later blocks: 2 open the nest and roles, 3 death and midden, 4 new chambers, 5 stability run.

## Saved-data changes on dev, not on main

None (everything up to 7fa788c is on `main`). Save file format 1; later changes must be additive (`state.ANT_DEFAULTS`, `.get`) or raise `FORMAT`.

## Open owner decisions

- Phase 2 block 3, provisional (overnight): save every 5 sim minutes and on clean exit; new world only with `--new-world` (no touch gesture); headless and screenshot runs leave the save alone unless `--persist`, and a save wins over `--seed`. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).
- Phase 3 block 2: a food stopgap until foraging (phase 4).

## Not yet run (long checks, screens)

The phase 2 long checks were not run before the merge (owner's call): the full test suite and the 1,000,000 tick soak (test-runner, 15 to 25 minutes, when the owner names the time). Light runs of all touched tests passed. On device, not run: looking at the fine ants and the queen drafts (block 5), fullscreen CPU with `--test-workers 20` (target under 10 percent), looking at the ants at arm's length, plus the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
