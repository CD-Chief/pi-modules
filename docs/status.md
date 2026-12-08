# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-08 (phase 5 block 1 built).

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 7 are on `dev`, reviewed with no blocking findings. Left for phase 3: push `dev`, a passing lifecycle run, then merge into `main`.

## Lifecycle run

Not yet run for block 7. After the push: `git push origin dev`, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` (about 3 hours).

## Next block

Phase 4 is built on `dev`, not pushed. Blocks 1 (touch, camera zoom, `--camera`, `cam_*` stats) and 2 (auto director, `cam_kind`, `cam_shots`, `cam_events`): review round 1 of each, no blocking findings. Block 3, rounded edges (`docs/plans/phase-4-block-3.md`), review round 1: no blocking findings: the rooms test fixed, `modules/antfarm/edges.py` (2 px per cell, smoothed quarters, wall line on the tunnel side, 16-cell tiles), the renderer draws the ground from it, stats `edge_ms`, `edge_tiles`. A dug cell costs about 9 ms a frame on the Pi against 2 ms before; the device check decides. Phase 4 still to close (push `dev`, CI green, lifecycle run, merge). Phase 5 block 1 built, not yet reviewed: `docs/plans/phase-5-block-1.md`. `modules/antfarm/food.py`: seeds, insects, honeydew on the surface (one per 200 sim s, at most 8, spoil after 3 days), foragers find them only by touch; `FIND_P`, `FINDS_PER_DAY`, `PREY_P`, `supply` gone; `FORAGE_RANGE` 90, `SEARCH_S` (120, 300), `NAV_MAX_DIST` 240. Tuning run: peak 6 as the baseline, no hunger deaths; 88 percent of items spoil (block 2 trails). Blocks 2 (pheromones) and 3 (food store, tap to drop food) follow. Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`:
- colony: `brood` items `{stage, age, fed, pile, small, hunger, neglect}`, `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`.
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause`.
- colony (block 7): `worn`, `wear_acc`.
- colony (phase 5 block 1): `foods` items `{kind, x, y, left, t}`, `food_next`, `food_spawned`, `food_expired`; `supply` no longer written, ignored on read. Ant `carrying` may be `"seed"`.
- nest: `opened`, `rooms`, `work`. Top level `end_left`, `summary`. `colonies.jsonl` beside the save (lines gain `brood_lost`).
Older saves load.

## Open owner decisions

- Phase 5 block 1 (provisional, overnight, `docs/owner-review.md`): food look B (demo `docs/design/phase-5-block-1.html`); food amounts kept at today's intake (seed 1, insect 6, honeydew 8 loads, one item per 200 sim s, at most 8).
- Phase 4 block 3 (provisional, overnight, `docs/owner-review.md`): edge look D (smoothed edge with the wall line); C is `EDGE_LINE = False`. Demo `docs/design/phase-4-block-3.html`. Device check in `docs/owner-todo.md`.
- Phase 4 block 2 (provisional, overnight, `docs/owner-review.md`): director pacing (close-ups 20 s, wide 30 s after every 3 close-ups, zoom 2 moving and 3 still, no caption).
- Phase 4 block 1 (provisional, overnight, `docs/owner-review.md`): gesture mode fallback by default until the touch probe runs; manual badge B. Settings gain `touch.gestures` (additive, not on main).
- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Phase 5 block 1: light checks passed (food, forage, hunger, midden, event hooks, render, sprites, state, colony, resume, refuse tests; pyflakes); screenshots `.screenshots/phase-5-block-1/1x.png`, `4x.png` show the items on the surface. Full suite and soak not run on the Pi (CI runs them on push). Phase 4 block 3 light checks passed (edges, render, camera, modules, rooms tests; pyflakes). Screenshots `.screenshots/phase-4-block-3/1x.png` and `4x.png` show the rounded tunnel, chamber end and mound; the wall line is faint at 1x. Device checks in docs/owner-todo.md (blocks 1, 2, 3) not run.
