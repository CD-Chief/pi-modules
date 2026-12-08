# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-08 (phase 4 block 3 planned).

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 7 are on `dev`, reviewed with no blocking findings. Left for phase 3: push `dev`, a passing lifecycle run, then merge into `main`.

## Lifecycle run

Not yet run for block 7. After the push: `git push origin dev`, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` (about 3 hours).

## Next block

Phase 4 block 1 (`docs/plans/phase-4-block-1.md`) is built on `dev`, not pushed; review round 1: no blocking findings (touch probe, gestures, camera zoom 1x to 4x, manual badge, back to auto after 30 s, `--camera`, `cam_*` stats). Block 2, the auto director (`docs/plans/phase-4-block-2.md`), is built on `dev`, not pushed; review round 1: no blocking findings (one minor: `test_rooms.py::test_no_face_rests_keeps_role` fails, from before this block, to fix before the phase merge): `events.py` (events with place, weight, decay, optional ant; in memory only), hooks for arrive, lay, hatch, prey, dig, refuse and end, `director.py` (close-ups held 20 s, wide 30 s after every 3 or when nothing scores, cut-in for end and arrive, follow box), camera eases to the director's target in auto, stats `cam_kind`, `cam_shots`, `cam_events`. Block 3, rounded edges (`docs/plans/phase-4-block-3.md`), is planned, not built: step 1 fixes the failing rooms test, then an edge layer at 2 px per cell (smoothed quarters, wall line on the tunnel side, option D of `docs/design/phase-4-block-3.html`), cached in 16-cell tiles, stats `edge_ms`, `edge_tiles`. It is the last block of phase 4. Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`:
- colony: `brood` items `{stage, age, fed, pile, small, hunger, neglect}`, `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`.
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause`.
- colony (block 7): `worn`, `wear_acc`.
- nest: `opened`, `rooms`, `work`. Top level `end_left`, `summary`. `colonies.jsonl` beside the save (lines gain `brood_lost`).
Older saves load.

## Open owner decisions

- Phase 4 block 3 (provisional, overnight, `docs/owner-review.md`): edge look D (smoothed edge with the wall line); C is `EDGE_LINE = False`. Demo `docs/design/phase-4-block-3.html`.
- Phase 4 block 2 (provisional, overnight, `docs/owner-review.md`): director pacing (close-ups 20 s, wide 30 s after every 3 close-ups, zoom 2 moving and 3 still, no caption).
- Phase 4 block 1 (provisional, overnight, `docs/owner-review.md`): gesture mode fallback by default until the touch probe runs; manual badge B. Settings gain `touch.gestures` (additive, not on main).
- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full suite and soak not run on the Pi (CI runs them on push). Block 1 and block 2 light checks passed (block 2 screenshot `.screenshots/phase-4-block-2/auto.png` shows the whole farm, as planned). `tests/test_rooms.py::test_no_face_rests_keeps_role` fails on `dev` before and after block 2 (seen in the block 2 build; not looked into). Device checks in docs/owner-todo.md (block 1: probe, gestures, CPU at 4x; block 2: an hour of shots) not run.
