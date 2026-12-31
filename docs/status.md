# Status

Read first (500 words at most). Detail: decisions.md.

Updated 2026-12-31 (phase 15 block 1 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 are reviewed on `dev`, not merged.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 15 block 1 (the flight day) is built on `dev`: review `docs/plans/phase-15-block-1.md`. For the review: the perf run with `--flight` (clear) shows tick p95 47 ms and nav_ms 15.7 s against 3.7 ms and 0.4 s in the rain baseline, draw not dearer (`docs/decisions.md`). Then winged brood (2), queens coming back (3), several laying queens (4).

Phase 16 block 3 (big prey) is done on `dev`, review round 2 clean. 3 of 6 first hunts missed the 80 percent loads rule (`BIG_BITE` stays 0.006); the green caterpillar is faint against plants (device check).

Phase 16 block 4 (a ground beetle digs in) is done on `dev`, review round 1 clean (2 minors), so phase 16 is done. To judge: no brood was eaten, the ants do not finish packing within the hour, ticks of 16 to 58 ms while it digs, the dark beetle is hidden behind the ants. Lifecycle run 52909128062 failed only "levels off" (32.1).

Known CI fails, both owner decisions: lifecycle "levels off" (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210).

- Merge of phases 10, 11 and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9.
- Open minors: see the review files.

## Open owner decisions

All provisional, in `docs/owner-review.md`:

- Phase 15 block 1 build (a chosen male flies 1.5 times as fast) and plan (flight first, colony summer plus daylight, numbers, take-off height, pairing only with strangers).
- Phase 16 block 4 build (ants within 2 columns bite) and plan (look A, its own burrow into the first room, every 12 to 24 hours, at most 1 ant and 3 brood, it escapes, the burrow is packed).
- Phase 16 block 3 plan (three animals, taking apart A, every 1.5 to 3 hours, no ants killed, the spider still escapes) and build (`BIG_NEAR` a minimum; the loads rule fails in 3 of 6 hunts), and fix 1 (closer than `BIG_NEAR` between close mouths).
- Phase 16 blocks 1 and 2: plan, build and review choices.
- Phase 14 fix 2 and blocks 1 to 3 (mouth look, seasons, snow and leaves; "levels off" fails with seasons).
- Phase 13 block 1, phase 12 blocks 1 to 3, phase 11 blocks 1 to 9, phase 10 block 7 fix 1.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; keys since phase 9 are not on `main` yet. Phase 15 block 1 adds `flight_year`. Phase 16 block 3 adds food kinds "caterpillar", "grub", "worm" with the key `dir`, and ant tasks `grip` and `report`, block 4 a burrow in `nest["spurs"]` (keys `beetle`, `fill`, `keep`, `t`), `deaths_beetle` and the ant task `rescue` (older code cannot load a big-prey body, gone after about 43 minutes).
