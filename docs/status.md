# Status

Read first (500 words at most). Detail: decisions.md.

Updated 2026-12-31 (phase 15 block 2 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 are reviewed on `dev`, not merged.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 15 block 2 (winged brood) is built on `dev`, to review: `docs/plans/phase-15-block-2.md`. Then queens coming back (3), several laying queens (4). For the review: the live-save run missed "store never under 0.5" (0.0 for about 3.6 colony days, likely rain shelter, see decisions); it was cut at 16.6 of 17 days; the screenshot (`.screenshots/phase-15-block-2/room.png`) shows waiting ants but no winged brood (one queen cocoon left by then), and the top-view wings read as bright discs (block 1 sprites). Device check: `--winged` on a copy. CI push run 52919696528 green; lifecycle run 52920335183 started, the review judges it against 52909128062.

Phase 15 block 1 (the flight day) is done on `dev`, review clean (1 minor). Device check: `--flight`, also for stutter.

Phase 16 block 3 (big prey) is done on `dev`, review round 2 clean. 3 of 6 hunts missed the 80 percent loads rule; the green caterpillar is faint against plants (device check).

Phase 16 block 4 (ground beetle) is done on `dev`, review round 1 clean, so phase 16 is done. To judge: packing takes over an hour, ticks of 16 to 58 ms while it digs, dark beetle hidden behind the ants. Lifecycle run 52909128062 failed only "levels off" (32.1).

Known CI fails, both owner decisions: lifecycle "levels off" (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210).

- Merge of phases 10, 11 and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9.
- Open minors: see the review files.

## Open owner decisions

All provisional, in `docs/owner-review.md`:

- Phase 15 block 2 build (a pile may lie under the food store to fit a queen's cocoon) and plan (brood look A, one winged ant per five workers from 50, no flight without them, leftovers fly later or die in autumn, extra eggs).
- Phase 15 block 1 build (a chosen male flies 1.5 times as fast) and plan (flight first, colony summer plus daylight, numbers, take-off height, pairing only with strangers).
- Phase 16 block 4 build (ants within 2 columns bite) and plan (look A, its own burrow into the first room, every 12 to 24 hours, at most 1 ant and 3 brood, it escapes, the burrow is packed).
- Phase 16 block 3 plan (three animals, taking apart A, every 1.5 to 3 hours, no ants killed, the spider still escapes) and build and fix 1.
- Phase 16 blocks 1 and 2: plan, build and review choices.
- Phase 14 fix 2 and blocks 1 to 3.
- Phase 13 block 1, phase 12 blocks 1 to 3, phase 11 blocks 1 to 9, phase 10 block 7 fix 1.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; keys since phase 9 are not on `main` yet. Phase 15 block 1 adds `flight_year`, block 2 the brood key `caste` and `winged`, `winged_year`, `winged_set`, `winged_t`, `winged_out`, `winged_lost`. Phase 16 block 3 adds food kinds "caterpillar", "grub", "worm" with the key `dir`, and ant tasks `grip` and `report`, block 4 a burrow in `nest["spurs"]` (keys `beetle`, `fill`, `keep`, `t`), `deaths_beetle` and the ant task `rescue` (older code cannot load a big-prey body, gone after about 43 minutes).
