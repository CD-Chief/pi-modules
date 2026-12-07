# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 3 are on `dev`, reviewed with no blocking findings. Phase 3 block 4 (new chambers, brood sorted by stage, workers spread out) is built on `dev` (`docs/plans/phase-3-block-4.md`); review round 1 (`docs/plans/phase-3-block-4-review.md`) fixed: loaded foragers now deliver at the founding chamber before going to their room, the room hatch test no longer depends on the brood timer, a reachability test covers `ROOM_MAX` rooms; pile packing moved to block 5. Round 2: no blocking findings; the block is done, pending the long checks.

- `modules/antfarm/rooms.py`: room need (20 + 6 per born worker + 2 per brood item), random valid sites (`chain`, `branch`, `beside`), work list. `Colony.room_check` every 30 s plans one chamber at a time once the nest is open and need passes 0.8 of the room; at most 8.
- `dig` stimulus: plug share while it stands, 0.6 while a planned chamber has cells left, else 0. Diggers dig one of the first 3 open faces, carry each pellet to the mound. `_start_dig` no longer sets a role.
- Brood piles per chamber; nurses carry the oldest pupa of pile 0 to the nearest finished room with fewer than 12; a dead carrier's pupa goes back; workers come out at their pile. A carried pupa draws as a cocoon ahead of the head.
- Going home (rest, eat) picks a finished chamber at random; a forager with food goes to the founding chamber first.
- Stats: `rooms`, `room_cells`, `room_need`, `room_work`, `room_fails`, `pupae_moved`.

Screenshots: `.screenshots/phase-3-block-4/build-{rooms,dig,carry,pupae,night}.png` plus `-zoom` crops, from a scratch script (not committed) on seed 42 at `--brood-speed 50` with `STARVE_D` 200, `ROOM_ANT` 14 and `WORKER_LIFE_D` 2000 to 3000 patched (otherwise the colony starves or dies of age before a chamber finishes). Two chambers by 10,260 sim s. Differences from `demo-mixed.png`: a `beside` chamber reads as a longer founding chamber; with 30 brood the founding pile stacks above the chamber ceiling (block 1 packing).

Draw time per frame (tick plus forced rebuild and draw, `--test-workers 50`, headless, seed 42, `--brood-speed 50`, quartiles, ms, two runs each) at 3,800 / 4,000 / 6,000 s: start (b8cf761) up to 4.61 / 4.75 / 4.65; now up to 4.46 / 4.70 / 4.94. At most 1.16 times. `nav_ms` per 60 s interval while digging (patched run): median 96 ms, max 1,322 ms.

## Next block

Phase 3 block 4 is reviewed (round 2: no blocking findings). Phase 3 block 5 (queen death, colony end with a stats card, a new world, the history file, founding pile packing) is planned: `docs/plans/phase-3-block-5.md`, design `docs/design/phase-3-block-5.html` (owner chose layout A). Build it next. Then block 6 (levelling off without hard caps, lifecycle check, phase 3 done).

A real-pace headless run during planning (seed 42, 150 colony days, 346 s wall) stayed healthy: 39 workers, two chambers, food at its cap, no hunger deaths, RSS flat at 109 MB.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive:
- colony: `brood` (list of `{stage, age, fed, pile, small}`; `small` read with `.get`, True), `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc` (read with `.get`).
- items: refuse `{kind: body|case|husk, x, y, t, dumped}`, bodies also `dir`, `small` (read with `.get`).
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`; queen: `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t` (all in `state.ANT_DEFAULTS`). A loaded worker with no role gets `idle` if small, else `test`; with no `life_d`, the middle of `WORKER_LIFE_D` (half if small), 0 for test workers.
- nest: `opened`, `rooms` (list of sites, cell pairs as lists, plus `tunnel`), `work` (missing nest fields keep their defaults).
- ants: `held` (a carried pupa or None), `room` (0); colony: `room_fails`, `pupae_moved`, `room_acc` (read with `.get`). Brood `pile` now 0 or a room index.
Phase 2 and phase 3 block 1 to 3 saves load.

## Open owner decisions

- `FEED_COST_D = 0.005` instead of the planned 0.02 (provisional, see decisions.md).
- Phase 2 block 3 save rules, provisional (`docs/owner-review.md`).
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Not run: the full test suite and the 1,000,000 tick soak (test-runner, 15 to 25 minutes, when the owner names the time). The soak should note deaths, the midden count and the room keys. Light runs of `tests/test_rooms.py` and `tests/test_brood_rooms.py` passed after the round 1 fixes. Device checks in docs/owner-todo.md not run.

The owner's `settings.local.json` (location) is on the Pi, git-ignored.
