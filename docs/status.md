# Status

Current state. Read at the start of every step, rewritten at the end of every build or fix (500 words at most). Older detail is in decisions.md. Review state: the review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 block 1 is built on `dev` (`docs/plans/phase-3-block-1.md`), review round 1 done with no blocking findings (two minor, in `docs/plans/phase-3-block-1-review.md`): the sealed queen lays 8 eggs, eats 2, feeds the larvae from her reserve; cocoons; 6 small pale nanitics come out about 42,300 sim s after sealing and darken over 3 colony days; then a second batch of 4 eggs (from colony day 34). Brood is drawn as one pile at the far end of the chamber (new `modules/antfarm/brood.py`). `--brood-speed F` speeds the brood for checks. The carried pellet sits at the drawn head; the night look with a dug nest and brood is in `.screenshots/phase-3-block-1/build-night.png`.

Draw time with `--test-workers 50`, headless, seed 42, after 4,000 sim s at `--brood-speed 50` (4 pupae, 7 nanitics): 1.30 to 1.39 ms per frame, against 1.29 to 1.30 ms at the block start (6116ba1), at most 1.07 times.

## Next block

Phase 3 block 2 (the nest opens, workers take roles) is planned: `docs/plans/phase-3-block-2.md`, build next. Nanitics open the plug; roles through `decide()` (nurse, dig, forage, idle); nurses feed from colony food; foragers find food by chance on the surface (stopgap until phase 4), 1 in 4 with a rust prey bit (owner, from `.screenshots/phase-3-block-2/prey-bit.png`). Later blocks: 3 death and midden, 4 new chambers, 5 stability run. Surface ideas the owner wants later (aphids, small creatures, moving plants) are parked on the roadmap.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive:
- colony: `brood` (list of `{stage, age, fed, pile}`), `born`, `brood_acc` (read with `.get`).
- ants: `age`, `small`; queen: `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t` (all in `state.ANT_DEFAULTS`).
A phase 2 save loads and the queen starts her routine from colony day 0.

## Open owner decisions

- `FEED_COST_D = 0.005` instead of the planned 0.02 (0.02 starved the first brood). Provisional, see decisions.md.
- Phase 2 block 3, provisional (overnight): save every 5 sim minutes and on clean exit; new world only with `--new-world`; headless and screenshot runs leave the save alone unless `--persist`, and a save wins over `--seed`. See `docs/owner-review.md`.
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Not run: the full test suite and the 1,000,000 tick soak (test-runner, 15 to 25 minutes, when the owner names the time); the soak now covers the whole first brood at the real pace. Light runs of all touched tests passed. On device, not run: watching a brood at `--brood-speed 20`, the night look on the Pi, the phase 2 block 5 checks (fine ants at arm's length, CPU with `--test-workers 20`), and the phase 1 block 2 checks in docs/owner-todo.md.

The owner's local `settings.local.json` (location) exists on the Pi and is git-ignored.
