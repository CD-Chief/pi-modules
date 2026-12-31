# Status

Read first (500 words at most). Detail: decisions.md. Device checks: owner-todo.md.

Updated 2026-12-31 (phase 17 block 1 reviewed).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 are reviewed on `dev`, not merged.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 17 block 1 (ants drink at dew and puddles): done on `dev`, review round 1 has no blocking findings (two minor left, `docs/plans/phase-17-block-1-review.md`; for its device check add `--weather clear`). Next: plan block 2 (controlled flooding), the last of the phase.

Phase 15 is done on `dev`, reviews clean (lifecycle run 52937119981 passes both season checks). The merge waits for the owner (run a soak on `dev` first).

Phase 16 is done on `dev`, reviews clean. To judge (device check): big prey hunts, the faint caterpillar, the beetle's long packing, slow ticks and dark body.

Known CI fails, both owner decisions: lifecycle "levels off" (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210).

- Merge of phases 10, 11 and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9.

## Open owner decisions

All provisional, in `docs/owner-review.md`:

- Phase 17 block 1 plan (look A, ants wade, only passing foragers drink, dew by the real sun, puddles about 2 hours).
- Phase 15 block 4 plan (one laying pace shared by all queens, brood in each queen's room, any number of takeovers, so a colony may never end).
- Phase 15 block 3 build (no tenders for an extra queen below 12 workers) and plan (two queens back per flight, three at most, a room each, also after the founding queen's death, hungry on arrival; her life stays).
- Phase 15 block 2 build (a pile may lie under the food store to fit a queen's cocoon) and plan (brood look A, one winged ant per five workers from 50, no flight without them, leftovers fly later or die in autumn, extra eggs).
- Phase 15 block 1 build (a chosen male flies 1.5 times as fast) and plan (flight first, colony summer plus daylight, numbers, take-off height, pairing only with strangers).
- Phase 16 blocks 1 to 4: plan, build, review and fix choices.
- Phase 14 fix 2 and blocks 1 to 3.
- Phase 13 block 1, phase 12 blocks 1 to 3, phase 11 blocks 1 to 9, phase 10 block 7 fix 1.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; keys since phase 9 are not on `main` yet. Phase 15 block 1 adds `flight_year`, block 2 the brood key `caste` and `winged`, `winged_year`, `winged_set`, `winged_t`, `winged_out`, `winged_lost`, block 3 `extra_queens`, `queens_back`, `queens_lost`, the ant key `whom` and the item key `extra`, block 4 `laid_gone`, `heirs`. Phase 17 block 1 adds the ant keys `thirst` and `sip`. Phase 16 block 3 adds food kinds "caterpillar", "grub", "worm" with the key `dir`, and ant tasks `grip` and `report`, block 4 a burrow in `nest["spurs"]` (keys `beetle`, `fill`, `keep`, `t`), `deaths_beetle` and the ant task `rescue` (older code cannot load a big-prey body, gone after about 43 minutes).
