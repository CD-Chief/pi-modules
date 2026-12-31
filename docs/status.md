# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-31 (phase 16 block 4 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 are reviewed on `dev`; their merge waits for the owner.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 16 block 3 (big prey: caterpillar, grub, worm; swarmed and carried home) is built on `dev` and done. Review round 2: no blocking findings (round 1 fixed: biters keep their places; no prey behind an open mouth). From the build: `tools/hunts.py` on the live-save copy killed 6 of 6, but the first hunt of each kind had only 3 to 4 loads taken in 900 s (rule: 80 percent; `BIG_BITE` 0.0045 was worse, 0.006 stays). The full test suite runs on CI only; lifecycle run 52901097419 fails only "levels off", as allowed; push runs 52900393760 and 52901139520 passed. Screenshots in `.screenshots/phase-16-block-3/` (green caterpillar is faint against green plants: device check). Block 2 is reviewed, one minor fixed in this block (`--spider` demo).

Phase 16 block 4 (a ground beetle digs in, brood carried deeper) is built on `dev`; next: `/review-block`, then winged ants (15). `tools/digins.py` on the live-save copy: 4 of 4 reached a room, 7 or 8 biters, at most 1 ant lost, queen unharmed, all closed within 3633 s. For the review: no brood was eaten (carried out first, or none there); the last burrow cells closed by the deadline, not by ants; mean tick while digging 16 to 58 ms (6 to 7 otherwise); in the fight the dark beetle is mostly hidden behind the ants. Screenshots in `.screenshots/phase-16-block-4/`. Push run 52908416646 passed; lifecycle run  started, not waited for (only "levels off" may fail).

Known CI fails, both owner decisions: lifecycle "levels off" (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210).

- Merge of phases 10, 11 and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9.
- Open minors: see the review files.

## Open owner decisions

All provisional (overnight or owner away), each in `docs/owner-review.md`:

- Phase 16 block 4 build (ants within 2 columns bite) and plan (look A, its own burrow into the first room, every 12 to 24 hours, at most 1 ant and 3 brood, it escapes, the burrow is packed).
- Phase 16 block 3 plan (three animals, taking apart A, every 1.5 to 3 hours, no ants killed, the spider still escapes) and build (`BIG_NEAR` a minimum; the loads rule fails in 3 of 6 hunts), and fix 1 (closer than `BIG_NEAR` between close mouths).
- Phase 16 blocks 1 and 2: plan, build and review choices.
- Phase 14 fix 2 and blocks 1 to 3 (mouth look, seasons, snow and leaves; "levels off" fails with seasons).
- Phase 13 block 1, phase 12 blocks 1 to 3, phase 11 blocks 1 to 9, phase 10 block 7 fix 1.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; keys since phase 9 are not on `main` yet. Phase 16 block 3 adds food kinds "caterpillar", "grub", "worm" with the key `dir`, and ant tasks `grip` and `report`, block 4 adds a burrow in `nest["spurs"]` (keys `beetle`, `fill`, `keep`, `t`), `deaths_beetle` and the ant task `rescue` (older code cannot load a save with such a body; it is gone after about 43 minutes).
