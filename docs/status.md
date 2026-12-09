# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 8 fix 3 built).

## Where we are

`main` is at ac0e178 ("Merge dev into main"): phases 1 to 7 are done and reviewed.

Phase 6 (appliance service) is built but not installed on the Pi. `dev` is ahead of `main`, not pushed.

## Checks on the merged code

Full suite, lifecycle and soak on `main` passed on CI (phase 7 merge); soak RSS 73.6 MB.

## Live farm

Updated 2026-12-09 to 3ed613c on `dev` (phase 8 fix 2, reviewed) (`docs/live-farm.md`): phase 8 blocks 1 and 2, fixes 1 and 2, `ROOM_ANT` 10, and the evening backlight. The 400x240 save is in `/home/pi/farm-data.backup-2026-12-09-phase8`. Resumed with 69 ants. Started by hand, so a reboot stops it.

## Phase 8 (done so far: blocks 1 and 2, fixes 1 and 2, all reviewed with no blocking findings)

- Block 1: world 1200x360, drawn by view, old 400x240 saves carried into the middle. Minor left: zoom 1 draw over budget (device check), a ridge at the migration seam.
- Block 2: true-scale grass on a back layer (`plants.py`), nothing saved. Minor left: rain draw1 and the 42 ms plant repaint (device check).
- Fix 1: the camera clock realigned on resume, so close-ups show again.
- Fix 2: ants settle on a quiet floor cell instead of the doorway (live-save copy: peak stack 5 to 1). Stat `rest_stack` reaches stats.jsonl from aa9bcee (not yet on the live farm).
- Fix 3 (built, not reviewed): food over the whole surface at the old density, forage range 90 growing 2 cells per worker to 200, a column index for the touch check, food blits culled to the view. Live-save copy, 3 days: intake 0.507 a day against need 0.477, 46 items left (before: 0.273 against 0.343, none). 150 workers: tick +10 percent. Stat `forage_range`. Needs deploying to the live farm after review (`docs/live-farm.md`, "Update it").
- Not run: full suite, soak (CI on push). Plans, reviews and numbers: `docs/plans/phase-8-*`, `docs/decisions.md`.

## Next

1. Review phase 8 fix 3 (`docs/plans/phase-8-fix-3.md`). Then build phase 8 fix 4 (`docs/plans/phase-8-fix-4.md`): ants keep the floor pose over 2-row steps, and the mound's loose top relaxes to steps of 1 (owner saw 90 degree flips on the live mound). Then merge phase 8 into `main` (CI first).
2. Then, in order (owner, 2026-12-09, `docs/roadmap.md`): phase 9 food sharing, phase 10 nest digging (research done: `docs/research-digging.md`), phase 11 trees, aphids with climbing, creatures, wind; phase 12 threats; zoom 0.5 last. Do not start phase 12 until the owner asks.
3. Owner: device checks in `docs/owner-todo.md` (phase 8 blocks 2 and 1, then the phase 6 service and touch), and `docs/owner-review.md`.

## Saved data

Save file format stays 1 and adds no keys in phase 8 block 1; a world saved by it is 1200x360, and a 400x240 save is migrated on load (an older build cannot read the new size). Every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`.

## Open owner decisions

All in `docs/owner-review.md`.
