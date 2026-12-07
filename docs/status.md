# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 4 are on `dev`, reviewed with no blocking findings. Phase 3 block 5 (queen death, colony end card, a new world, the history file, founding pile packing) is built on `dev` (`docs/plans/phase-3-block-5.md`); review round 1 fixed (1a1776f: the alone rule counts any days alone; `ended()` ignores eggs and larvae nobody can raise; the minor card wording skipped); round 2: no blocking findings (one minor: README and the `QUEEN_ALONE_D` comment still say "with an empty reserve", reword in block 6), `docs/plans/phase-3-block-5-review.md`. Next: plan block 6.

- Queen: `life_d` from `QUEEN_LIFE_D` (365 to 730 days) at landing, `age` counted after the flight, `alone_t`, `cause`. `Colony.queen_check` kills her at her life or after `QUEEN_ALONE_D` (30) days with no born worker left; `kill_queen` sets phase `dead` and leaves a body item with `queen: True` that `refuse_inside` skips. No laying after; nurses still feed; workers live out their lives.
- `Colony.ended()` (eggs and larvae ignored, pupae waited for), `summary()`; counters `number`, `peak`, `start_t`, `t`.
- Module: once ended, the summary goes to `colonies.jsonl` beside the save (last `HISTORY_MAX` 100), the simulation stops, the card (layout A, `render.build_card`) shows for `END_S` (3,600 sim s), then `new_world(seed from colony rng, number + 1)` and an immediate save. Card text rebuilt only when the minutes shown change.
- `brood._fit`: a pile and its egg clump widen in 4 px steps until below the chamber's top row plus 1, at most the floor's width.
- Queen body sprite `QUEEN_BODY_FINE_TEXT`, fresh then dried.
- Stats: `colony_n`, `queen_age_d`, `queen_life_d`, `peak`, `ended`, `end_left`.

Screenshots: `.screenshots/phase-3-block-5/build-queen-body.png` (+ `-zoom`), `build-end-day.png`, `build-end-night.png`, `build-new-world.png`, from a scratch script (not committed): seed 42, `--brood-speed 43.2` (20 s days) with the test fast-pace patches, the queen's `life_d` set to her age once the nest was open, the workers killed and the brood cleared to end the colony, `END_S` 60. The card matches `demo-a.png` apart from the numbers. The queen's body is small at 1x and sits beside the brood pile; check it on the Pi.

Draw time per frame (tick plus forced rebuild and draw, `--test-workers 50`, headless, seed 42, `--brood-speed 50`, quartiles, ms, two runs each) at 3,800 / 4,000 / 6,000 s: start (821bb0e) up to 4.79 / 4.78 / 4.76; now up to 4.60 / 4.38 / 4.57. Within 1.2 times.

`tests/test_colony.py::test_stats` had failed since block 4 (room keys missing from the test); fixed here.

## Next block

Phase 3 block 5 is reviewed (round 2: no blocking findings). After the run the end card was changed to the owner's layout B, a top banner. Phase 3 block 6 (deaths from each individual's state, with chances: larval hunger, egg and pupa care, the queen's reserve cost; the alone rule goes) is planned: `docs/plans/phase-3-block-6.md`. Build it next. Then block 7 (levelling off without hard caps, lifecycle check on CI, phase 3 done). Later, parked by the owner: faster tests (cache the opened colony per seed, `--durations` on CI, a `slow` mark).

## Saved-data changes on dev, not on main

Save file format stays 1; all additive:
- colony: `brood` (list of `{stage, age, fed, pile, small}`; `small` read with `.get`, True), `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc` (read with `.get`).
- items: refuse `{kind: body|case|husk, x, y, t, dumped}`, bodies also `dir`, `small` (read with `.get`).
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`; queen: `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t` (all in `state.ANT_DEFAULTS`). A loaded worker with no role gets `idle` if small, else `test`; with no `life_d`, the middle of `WORKER_LIFE_D` (half if small), 0 for test workers.
- nest: `opened`, `rooms` (list of sites, cell pairs as lists, plus `tunnel`), `work` (missing nest fields keep their defaults).
- ants: `held` (a carried pupa or None), `room` (0); colony: `room_fails`, `pupae_moved`, `room_acc` (read with `.get`). Brood `pile` now 0 or a room index.
- Block 5: queen `alone_t`, `cause` (in `ANT_DEFAULTS`); a queen with no or 0 `life_d` gets the middle of `QUEEN_LIFE_D`, `age` from `sealed_t`. Colony `number`, `peak`, `start_t`, `t` (`.get`). Save top level `end_left`, `summary` (missing: 0.0, None). Refuse body items may carry `queen: True`. New file `colonies.jsonl` beside the save.
Phase 2 and phase 3 block 1 to 4 saves load.

## Open owner decisions

- `FEED_COST_D = 0.005` instead of the planned 0.02 (provisional, see decisions.md).
- Phase 2 block 3 save rules, provisional (`docs/owner-review.md`).
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Not run: the full test suite and the 1,000,000 tick soak (test-runner, 15 to 25 minutes, when the owner names the time). The soak should note deaths, the midden count and the room keys. The soak should also note `colony_n` and `ended`. Light checks of each block 5 step passed. Device checks in docs/owner-todo.md not run.

The owner's `settings.local.json` (location) is on the Pi, git-ignored.
