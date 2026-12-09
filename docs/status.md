# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 8 fix 5 built).

## Where we are

`main` is at ac0e178 ("Merge dev into main"): phases 1 to 7 are done and reviewed.

Phase 6 (service) is built, not installed. `dev` is ahead of `main` and pushed (CI runs the full suite).

## Checks on the merged code

Full suite, lifecycle and soak on `main` passed on CI (phase 7 merge); soak RSS 73.6 MB.

## Live farm

On 0c0c357 (phase 8 fix 3, deployed 2026-12-09 22:23, `docs/live-farm.md`); resumed with 74 ants, backup `/home/pi/farm-data.backup-2026-12-09-fix3`. The 400x240 save is in `/home/pi/farm-data.backup-2026-12-09-phase8`.

## Phase 8 (blocks 1 and 2, fixes 1 to 4 reviewed with no blocking findings; fix 5 built)

- Block 1: world 1200x360, drawn by view. Minor left: zoom 1 draw budget (device check), a seam ridge.
- Block 2: true-scale grass (`plants.py`). Minor left: rain draw1, 42 ms plant repaint (device check).
- Fix 1: the camera clock realigned on resume, so close-ups show again.
- Fix 2: ants settle on a quiet floor cell instead of the doorway. Stat `rest_stack`.
- Fix 3: food over the whole surface at the old density, forage range 90 growing to 200 with the workers. Live-save copy: intake 0.507 a day against need 0.477. Stat `forage_range`. On the live farm.
- Fix 4 (reviewed, round 1: no blocking findings; 2 minor left: relax rechecks busy columns every tick, about 0.2 ms; the first pass after a load takes 222 ms in one tick): ants keep the floor pose beside steps of up to `STEP_MAX` 2 rows; the mound's loose top relaxes (`Colony.relax`, `RELAX_MAX` 8 grains per sim s). Live-save copy, 1200 sim s: pose flips 9262 to 6504; the save's mound already had steps of 1, so nothing relaxed. Stats `pose_flips`, `relaxed`. Needs deploying to the live farm.
- Fix 5 (review round 1: fix the findings; 3 blocking, all CI failures: `scouts` and the reach minute not saved, so 3 round-trip tests fail; `test_stats` misses the new keys; `prev_n` from fix 4 not in `NOT_COORD`. 1 minor: nav ms 625 to 4006 from per-side out fields and `NAV_MAX_DIST` 720): reach drawn per trip (0.5 to 1.2 times the range, 1 in 20 a scout at 2 to 3), soft turn-back, a side per forager with its own out field, searchers in the shaft walk out, trails followed past the range, rain washes trails, `NAV_MAX_DIST` 720 so scouts find home. Fix 4 minors fixed (busy relax columns rechecked once a sim s; `relax_all` marks mound columns only). Live-save copy, 2592 sim s, fix 4 / fix 5: intake 0.536 / 0.774 a day, need 0.502 / 0.507, taken past range 11 / 77, searchers underground 16 / 0, right share 78 / 59 percent, nav ms 625 / 4006 (perf ticks unchanged). Stats `scouts`, `reach_max`, `forage_far`. Needs fix round 1 and review round 2, then deploying (`docs/live-farm.md`, "Update it").
- Not run: full suite, soak (CI on push). Plans, reviews and numbers: `docs/plans/phase-8-*`, `docs/decisions.md`.

## Next

1. Fix phase 8 fix 5 review round 1 (`docs/plans/phase-8-fix-5-review.md`), review round 2, then deploy fixes 4 and 5 (`docs/live-farm.md`, "Update it"). Then merge phase 8 into `main` (CI first).
2. Then, in order (`docs/roadmap.md`): phase 9 food sharing, phase 10 nest digging, phase 11 trees, aphids with climbing, creatures, wind; phase 12 threats; zoom 0.5 last. Do not start phase 12 until the owner asks.
3. Owner: device checks in `docs/owner-todo.md` (phase 8 blocks 2 and 1, then the phase 6 service and touch), and `docs/owner-review.md`.

## Saved data

Save file format stays 1 and adds no keys in phase 8 block 1; a world saved by it is 1200x360, and a 400x240 save is migrated on load (an older build cannot read the new size). Every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`. Fix 4 adds `pose_flips` (colony) and `prev_n` (each ant); fix 5 adds `reach` and `side` (each ant; side filled on load); all read with defaults; not on `main` yet.

## Open owner decisions

All in `docs/owner-review.md`.
