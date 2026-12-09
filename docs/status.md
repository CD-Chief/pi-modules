# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 8 fix 4 built).

## Where we are

`main` is at ac0e178 ("Merge dev into main"): phases 1 to 7 are done and reviewed.

Phase 6 (appliance service) is built but not installed on the Pi. `dev` is ahead of `main`, not pushed.

## Checks on the merged code

Full suite, lifecycle and soak on `main` passed on CI (phase 7 merge); soak RSS 73.6 MB.

## Live farm

Updated 2026-12-09 to 3ed613c on `dev` (phase 8 fix 2, reviewed) (`docs/live-farm.md`): phase 8 blocks 1 and 2, fixes 1 and 2, `ROOM_ANT` 10, and the evening backlight. The 400x240 save is in `/home/pi/farm-data.backup-2026-12-09-phase8`. Resumed with 69 ants. Started by hand.

## Phase 8 (done so far: blocks 1 and 2, fixes 1 to 3, all reviewed with no blocking findings)

- Block 1: world 1200x360, drawn by view. Minor left: zoom 1 draw budget (device check), a seam ridge.
- Block 2: true-scale grass (`plants.py`). Minor left: rain draw1, 42 ms plant repaint (device check).
- Fix 1: the camera clock realigned on resume, so close-ups show again.
- Fix 2: ants settle on a quiet floor cell instead of the doorway. Stat `rest_stack`.
- Fix 3 (reviewed, round 1, no blocking findings): food over the whole surface at the old density, forage range 90 growing 2 cells per worker to 200, a column index for the touch check, food blits culled to the view. Live-save copy, 3 days: intake 0.507 a day against need 0.477, 46 items left (before: 0.273 against 0.343, none). 150 workers: tick +10 percent. Stat `forage_range`. Needs deploying to the live farm after review (`docs/live-farm.md`, "Update it").
- Fix 4 (built, not reviewed): ants keep the floor pose beside steps of up to `STEP_MAX` 2 rows; the mound's loose top relaxes (`Colony.relax`, `RELAX_MAX` 8 grains per sim s). Live-save copy, 1200 sim s: pose flips 9262 to 6504; the save's mound already had steps of 1, so nothing relaxed. Stats `pose_flips`, `relaxed`. Needs deploying to the live farm after review, with fix 3.
- Not run: full suite, soak (CI on push). Plans, reviews and numbers: `docs/plans/phase-8-*`, `docs/decisions.md`.

## Next

1. Review phase 8 fix 4 (`docs/plans/phase-8-fix-4.md`). Then deploy fixes 3 and 4 to the live farm (`docs/live-farm.md`, "Update it") and merge phase 8 into `main` (CI first).
2. Then, in order (`docs/roadmap.md`): phase 9 food sharing, phase 10 nest digging (research done: `docs/research-digging.md`), phase 11 trees, aphids with climbing, creatures, wind; phase 12 threats; zoom 0.5 last. Do not start phase 12 until the owner asks.
3. Owner: device checks in `docs/owner-todo.md` (phase 8 blocks 2 and 1, then the phase 6 service and touch), and `docs/owner-review.md`.

## Saved data

Save file format stays 1 and adds no keys in phase 8 block 1; a world saved by it is 1200x360, and a 400x240 save is migrated on load (an older build cannot read the new size). Every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`. Fix 4 adds `pose_flips` (colony) and `prev_n` (each ant), read with defaults; not on `main` yet.

## Open owner decisions

All in `docs/owner-review.md`.
