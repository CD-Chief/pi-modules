# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 and 2 are on `dev`, reviewed with no blocking findings. Phase 3 block 3 (hunger, death, bodies and the midden) is built on `dev` (`docs/plans/phase-3-block-3.md`); review round 1 (`docs/plans/phase-3-block-3-review.md`) found 1 blocking finding, fixed in 253d9b0 (a cleaner in `fetch` now ends the task once no refuse is left inside); review round 2: no blocking findings, nothing left in this block:

- Born workers have `hunger` and `life_d`; they eat in the chamber at 0.3 (food once open, the queen's reserve while sealed), die of age or hunger and leave a body that falls to the floor.
- Cocoon cases at each hatch, a husk per prey delivered. New role `clean` (preferred second by middle-aged ants): fetch refuse inside, carry it out, drop it outside the keep, more readily near dropped refuse; while sealed, at the chamber floor's shaft end. Refuse on the midden decays (30 / 10 days), at most 60.
- Bodies draw as A (fresh, ant colours) then dried C after 3 days; cases and husks dim with the light; a carried body is held ahead of the head.
- Stats: `deaths_age`, `deaths_hunger`, `cleaners`, `refuse_in`, `midden`, `hunger`.

Seed 42 at `--brood-speed 50`: the nest opens near 3,700 sim s, then all 8 workers starve by 4,080 s (8 days of hunger is 138 sim s at that pace, shorter than a search trip) and the queen does not lay again in the run to 12,000 s. Block 5 tunes; at the real pace hunger is 6,912 sim s.

Draw time per frame (one tick plus a forced sprite rebuild, `--test-workers 50`, headless, seed 42, `--brood-speed 50`), ms: at the block start (b588c8c) 2.33 to 2.55 at 3,800 s, 2.39 to 2.52 at 4,000 s, 2.57 to 2.60 at 6,000 s; now 2.45 to 2.86, 2.41 to 2.50, 2.33 to 2.36. At most 1.13 times (the colony now has fewer born workers after 4,000 s).

Screenshots: `.screenshots/phase-3-block-3/build-{body,carry,midden-day,midden-night}.png` plus `-zoom` crops. Differences from the demo: the midden is only 2 items (the colony starves at this pace); the carried body in `build-carry` is on the shaft wall, held above the head (the demo shows only the floor case).

## Next block

Phase 3 block 4 (new chambers, brood sorted by stage, workers spread over chambers) is planned: `docs/plans/phase-3-block-4.md`, design `docs/design/phase-3-block-4.html` and the prototype `docs/design/phase-3-block-4-sites.py` (owner chose mixed sites). Build it next. Then block 5 (stability, tuning, queen death).

## Saved-data changes on dev, not on main

Save file format stays 1; all additive:
- colony: `brood` (list of `{stage, age, fed, pile, small}`; `small` read with `.get`, True), `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc` (read with `.get`).
- items: refuse `{kind: body|case|husk, x, y, t, dumped}`, bodies also `dir`, `small` (read with `.get`).
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`; queen: `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t` (all in `state.ANT_DEFAULTS`). A loaded worker with no role gets `idle` if small, else `test`; with no `life_d`, the middle of `WORKER_LIFE_D` (half if small), 0 for test workers.
- nest: `opened` (missing nest fields keep their defaults).
Phase 2 and phase 3 block 1 and 2 saves load.

## Open owner decisions

- `FEED_COST_D = 0.005` instead of the planned 0.02 (provisional, see decisions.md).
- Phase 2 block 3 save rules, provisional (`docs/owner-review.md`).
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Not run: the full test suite and the 1,000,000 tick soak (test-runner, 15 to 25 minutes, when the owner names the time). The soak should note deaths and the midden count. Light runs of touched tests passed. Device checks in docs/owner-todo.md not run.

The owner's `settings.local.json` (location) is on the Pi, git-ignored.
