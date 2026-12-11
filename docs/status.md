# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-11 (phase 9 fix 1 built).

## Where we are

`main` is at 8ab46ef ("Merge dev into main"): phases 1 to 8 are done and reviewed.

Phase 6 (service) is built, not installed. Phase 9 (food sharing) block 1 is built; reviewed (`docs/plans/phase-9-block-1-review.md`: round 1 fixed, round 2 no blocking findings, CI green; share overlap left for block 2). Fix 1 (foragers roam the whole surface) is built; review round 1 found blocking findings (`docs/plans/phase-9-fix-1-review.md`).

## Checks on the merged code

Full suite, lifecycle and soak on `main` passed on CI (phase 7 merge); soak RSS 73.6 MB.

## Live farm

On 21a343f (phase 8 fix 5, deployed 2026-12-10, `docs/live-farm.md`); resumed with 70 ants, backup `/home/pi/farm-data.backup-2026-12-10-fix5`. Watch `m_nav_ms` (tick 6.1 ms against fix 4's 3.6). The 400x240 save is in `/home/pi/farm-data.backup-2026-12-09-phase8`.

## Phase 8 (done, merged as 8ab46ef)

World 1200x360 drawn by view, true-scale grass, food across the surface with a growing forage range, foragers with a reach per trip and scouts, mound steps relaxed. Minor left for device checks: zoom 1 draw budget, rain draw, 42 ms plant repaint; watch nav ms on the live farm. Detail: `docs/plans/phase-8-*`, `docs/decisions.md`.

## Phase 9 (food sharing)

- Block 1 built (`docs/plans/phase-9-block-1.md`, new `modules/antfarm/share.py`): honeydew in each forager's crop, fed mouth to mouth to hungry nestmates inside, begging (2 asks), a drop drawn between the mouths, director cut. Live-save check against fix 5: mean hunger 0.177 to 0.138, no hunger deaths, 83 shares, books balance (decisions.md). Screenshots in `.screenshots/phase-9-block-1/`.
- Fix 1 built (`docs/plans/phase-9-fix-1.md`): no reach limit for searchers (a trip ends by its timer, a food find, or hunger with an empty crop), scouts search 2 to 3 times as long, out fields over the whole surface, `NAV_MAX_DIST` 1560, `FORAGE_BASE` 0.15 (0.25 gave 30 percent outside), new stat `out_n`. Live-save check against ec7ca0a: 17.7 percent of workers outside (15.7 before), no hunger deaths, `food_in_d` 0.80 to 1.02, nav ms up (3624 to 6350 over 3 days). Open for the owner: trips mostly end on a food find, median 99 cells, max 217, none past 300 (the plan expected a median past 150 and some past 500); trip length is now set by food density. Numbers in decisions.md.
- Fix 1 review round 1 (`docs/plans/phase-9-fix-1-review.md`): fix the findings. Blocking: hungry searchers go home even with the store empty, so foraging stops in a famine; CI run 48681157954 failed 4 tests (`test_follow_emits_trail`, `test_starve_without_food`, `test_hungry_ants_pick_forage`, `test_food_lands_in_founding_chamber`). Minor: trip lengths short of the plan, waits for the owner.
- Deploy: the live farm needs phase 9 block 1 and fix 1 after review (`docs/live-farm.md`, "Update it").
- Block 2 next: nurses feed larvae and the queen from their crops, prey to larvae, tuning; also brood piles by stage and the queen walking with tenders (owner 2026-12-11).

## Next

1. Fix phase 9 fix 1 round 1 findings, then review round 2. Then deploy block 1 and fix 1 to the live farm after review. Then plan phase 9 block 2 (nurses, larvae, the queen, brood piles, prey, tuning).
2. Then, in order (`docs/roadmap.md`): phase 10 nest digging (pantry chamber; bigger nest, quiet passages, brood moved with temperature, owner 2026-12-10 and 11), phase 11 trees, aphids with climbing, creatures, wind; phase 12 threats; zoom 0.5 last. Do not start phase 12 until the owner asks.
3. Owner: device checks in `docs/owner-todo.md` (phase 8 blocks 2 and 1, then the phase 6 service and touch), and `docs/owner-review.md`.

## Saved data

Save file format stays 1 and adds no keys in phase 8 block 1; a world saved by it is 1200x360, and a 400x240 save is migrated on load (an older build cannot read the new size). Every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`. Fix 4 adds `pose_flips` (colony) and `prev_n` (each ant); fix 5 adds `reach` and `side` (each ant; side filled on load) and `scouts`, `reach_now`, `reach_last`, `reach_t` (colony); all read with defaults; not on `main` yet. Phase 9 block 1 adds `crop`, `share_t`, `share_food`, `asks` (each ant) and `share_acc`, `shares`, `share_food`, `share_others`, `asks` (colony); a carrier of `"crop"` loaded with crop 0 gets `FOOD_LOAD`. Phase 9 fix 1 adds no keys; ant `reach` now means the trip's farthest point.

## Open owner decisions

All in `docs/owner-review.md`.
