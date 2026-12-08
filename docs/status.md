# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-08 (phase 4 block 2 planned).

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 7 are on `dev`, reviewed with no blocking findings (block 7 review: one minor, a test that a save with brood over the old cap loads whole, can wait). Left for phase 3: push `dev`, a passing lifecycle run, then merge into `main`.

## Lifecycle run

Not yet run for block 7. After the push: `git push origin dev`, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` (about 3 hours).

## Next block

Phase 4 block 1 (`docs/plans/phase-4-block-1.md`) is built on `dev`, not pushed; review round 1 (`docs/plans/phase-4-block-1-review.md`): no blocking findings. It adds the touch probe, runner gestures (taps reach modules on release), `touch.gestures` (fallback by default), a camera zooming 1x to 4x, manual badge B, back to auto after 30 s, `--camera Z,X,Y`, `cam_*` stats. Block 2, the auto director (`docs/plans/phase-4-block-2.md`), is planned, not built: simulation events with a place, weight and decay, a director holding shots 20 s with wide shots now and then, stats `cam_kind`, `cam_shots`, `cam_events`. Then block 3 (smoother look). Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`:
- colony: `brood` items `{stage, age, fed, pile, small, hunger, neglect}`, `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`.
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause`.
- colony (block 7): `worn`, `wear_acc`.
- nest: `opened`, `rooms`, `work`. Top level `end_left`, `summary`. `colonies.jsonl` beside the save (lines gain `brood_lost`).
Phase 2 and phase 3 block 1 to 6 saves load; a save with brood over the old cap loads whole.

## Open owner decisions

- Phase 4 block 2 (provisional, overnight, `docs/owner-review.md`): director pacing (close-ups 20 s, wide 30 s after every 3 close-ups, zoom 2 moving and 3 still, no caption).
- Phase 4 block 1 (provisional, overnight, `docs/owner-review.md`): gesture mode fallback by default until the touch probe runs; manual badge B. Settings gain `touch.gestures` (additive, not on main).
- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full suite and soak not run on the Pi (CI runs them on push). Light checks of each step passed. Screenshots of 1x, 2x and 4x in `.screenshots/phase-4-block-1/` match the demo (crisp pixels, badge B top right); the chosen point 440,260 is underground with no ants in view, so ant placement under zoom is covered by the pixel tests only. Device checks in docs/owner-todo.md (probe, gestures, CPU at 4x) not run.
