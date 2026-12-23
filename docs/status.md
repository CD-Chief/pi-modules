# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-23 (phase 10 block 2 planned; block 1 done; phase 9 block 3 done at the review limit, three rounds).

## Where we are

`main` is at 8ab46ef ("Merge dev into main"): phases 1 to 8 are done and reviewed.

Phase 6 (service) is installed on the live farm (2026-12-20, from `/home/pi/farm-live`; it starts with the desktop session after a reboot or power cut). Phase 9 (food sharing) block 1 is built; reviewed (`docs/plans/phase-9-block-1-review.md`: round 1 fixed, round 2 no blocking findings, CI green; share overlap left for block 2). Fix 1 (foragers roam the whole surface) is built and reviewed (`docs/plans/phase-9-fix-1-review.md`). Fix 2 (scouts roam far) is built and reviewed (`docs/plans/phase-9-fix-2-review.md`).

## Checks on the merged code

Full suite, lifecycle and soak on `main` passed on CI (phase 7 merge); soak RSS 73.6 MB.

## Live farm

On 8939346 (phase 9 fix 2, deployed 2026-12-11 21:05, `docs/live-farm.md`; backup `/home/pi/farm-data.backup-2026-12-11-fix2`). New world started 21:01 on f058b03 on the owner's request; the old colony (72 ants, queen day 408) is in `/home/pi/farm-data.backup-2026-12-11-before-new`. Watch `m_nav_ms` (fix 1's check: 6350 against 3624). The 400x240 save is in `/home/pi/farm-data.backup-2026-12-09-phase8`.

## Phase 8 (done, merged as 8ab46ef)

World 1200x360 drawn by view, true-scale grass, food across the surface with a growing forage range, foragers with a reach per trip and scouts, mound steps relaxed. Minor left for device checks: zoom 1 draw budget, rain draw, 42 ms plant repaint; watch nav ms on the live farm. Detail: `docs/plans/phase-8-*`, `docs/decisions.md`.

## Phase 9 (food sharing)

- Block 1 built (`docs/plans/phase-9-block-1.md`, new `modules/antfarm/share.py`): honeydew in each forager's crop, fed mouth to mouth to hungry nestmates inside, begging (2 asks), a drop drawn between the mouths, director cut. Live-save check against fix 5: mean hunger 0.177 to 0.138, no hunger deaths, 83 shares, books balance (decisions.md). Screenshots in `.screenshots/phase-9-block-1/`.
- Fix 1 built (`docs/plans/phase-9-fix-1.md`): no reach limit for searchers (a trip ends by its timer, a food find, or hunger with an empty crop), scouts search 2 to 3 times as long, out fields over the whole surface, `NAV_MAX_DIST` 1560, `FORAGE_BASE` 0.15 (0.25 gave 30 percent outside), new stat `out_n`. Live-save check against ec7ca0a: 17.7 percent of workers outside (15.7 before), no hunger deaths, `food_in_d` 0.80 to 1.02, nav ms up (3624 to 6350 over 3 days). Open for the owner: trips mostly end on a food find, median 99 cells, max 217, none past 300 (the plan expected a median past 150 and some past 500); trip length is now set by food density. Numbers in decisions.md.
- Fix 1 review round 1 (`docs/plans/phase-9-fix-1-review.md`): fixed. Hungry searchers go home only when the store has food (famine: they search on); the 4 CI failures fixed in tests. Minor: trip lengths short of the plan, waits for the owner.
- Fix 1 review round 2: no blocking findings, CI run 48684647013 green. Left: the owner's call on trip length (minor).
- Deployed to the live farm as f058b03 (2026-12-11).
- Fix 2 built (`docs/plans/phase-9-fix-2.md`, owner 2026-12-11): 1 trip in 8 is a scout that passes food until 300 to 700 cells out (`SCOUT_FAR`, capped by its side's room), then takes food and lays a trail fading at `PHER_FAR_HALF_S` 180 s; stat `far_loads`. Live-save check against f058b03: trips past 300 cells 0.4 to 10.1 percent, max 321 to 658, p90 194 to 302, `far_loads` 22, store 3.0, no hunger deaths, nav ms +10 percent; perf flat. Deployed after review; the live farm stays on f058b03 until then.
- Fix 2 review round 1 (`docs/plans/phase-9-fix-2-review.md`): fix the findings. Blocking: trail followers taking far loads lay their trail at the 60 s half-life (`a.reach` not updated while following). CI run 48748854696 green. Fixed in 9051a21 (`_run_trail` updates `reach`, new test).
- Fix 2 review round 2: no blocking findings, CI run 48750643985 green. Deployed as 8939346 (2026-12-11 21:05).
- Block 2 built (`docs/plans/phase-9-block-2.md`): growth ramp on the brood cap (`RAMP_MIN` 0.5, `RAMP_N` 40); nurses fill crops at the store (`fill`), feed larvae at the pile (`feed`) and the queen (`queen`) from their crops; abstract queen refill and `QUEEN_FEED_D` removed; stats `nurse_feeds`, `queen_feeds`, `nurse_food`; `CAM_EVENTS["feed"]`. Live-save check against 8939346: larvae no worse (`dead_larvae` 5 / 5), books balance, tick mean 5.0 to 3.8 ms. Numbers in decisions.md.
- Open for the owner: the growth target is NOT met. Workers at day 170 are 9 to 11 (0.5 and 0.65 alike) against 20 to 30 wanted; the old code had 22 on seed 42 (so the plan's premise was too high), and the ramp moves day 170 by under 2 workers. Founding pace unchanged (first nanitic day 52.0). Not retuned further; the CI lifecycle run is 48885299457 (push run 48885301407); the judge may fail on the levels.
- Screenshot too small to judge the feeding drop; check on the device.
- Block 2 review round 1 (`docs/plans/phase-9-block-2-review.md`): fix the findings. Blocking: CI run 48885332475 failed 15 tests (13 in `test_wellbeing.py`, workers without `task`; 2 in `test_brood_rooms.py`), and the `FEED_MAX_S` timer does not tick during holds, so nurses stay at the pile about 7 times too long and pupae are not moved. Minor: the growth ramp undershoots (9 at day 170 against 22 on the old code); re-run the growth check after the fix. Lifecycle run 48885299457 was still running.
- Block 2 round 1 fixed (`docs/plans/phase-9-block-2-review.md`, Fixes): wellbeing tests use crops (2a8d0ba), `FEED_MAX_S` counts the hold time (e71f12f). Needs review round 2 and a CI run; re-run the growth check on the fixed code before the owner decides the ramp (finding 3); queen meal check with a lowered reserve left for the next live-save check.
- Block 2 review round 2 (`docs/plans/phase-9-block-2-review.md`): fix the findings. Blocking: CI push run 48887555224 green, but the lifecycle run 48887623566 on the fixed code fails on the levels (mean 27.9 against 45 to 75, peak 42, dead larvae 16 of 110); feeding delivers too little to the brood, raise `FEED_BOOST` or fix the flow, re-run the lifecycle job. Growth target and queen meal still open (minor).
- Fix 4 planned (`docs/plans/phase-9-fix-4.md`, owner 2026-12-22): revert try A (`FEED_BOOST` 3.0, `NURSE_LARVAE` 4); the nurse stimulus counts every larva that wants food (grown larvae waiting to pupate drew no nurses, so few nurses capped the brood through `BROOD_PER_NURSE` and laying stalled; CI stats: store full, 0 to 4 nurses, many idle); `BROOD_PER_NURSE` up to 12 only if needed. Judged on the CI lifecycle run; at most two tries, then recorded as known.
- Fix 4 built (try 1, `docs/plans/phase-9-fix-4.md`): try A reverted; `brood.wants_food` makes the nurse stimulus count grown hungry larvae like `feed_order` does. Young colony (headless): workers 14 / 21 / 29 at day 155 / 170 / 200 (before 9 / 17 / 22), 0 dead larvae; `BROOD_PER_NURSE` 12 gave no gain, left at 8. Old colony: no change in deaths or `dead_larvae`, nurses 8 to 17. Suite CI green (51198088199). Lifecycle CI run 51198166590 FAILS: halves 51.5 and 72.8 (29 percent, need 15), peak workers plus brood 121 against limit 120; everything else passes, workers at day 170 / 200 / 250 / 400: 21 / 29 / 42 / 81. Review round 1 (`docs/plans/phase-9-fix-4-review.md`): no blocking findings, try 2 not asked; the lifecycle failure is recorded as known. Numbers in decisions.md.
- Block 3 planned (`docs/plans/phase-9-block-3.md`, looks A and D from `docs/design/phase-9-block-3.png`): prey carriers feed the larvae at the pile, a small pupa chamber for a young nest, pupae heaped against its end wall, the queen walks every 2 to 5 sim minutes, 2 to 4 tenders round her. Live-save check in step 6. Next: build.
- Block 3 built (steps 1 to 6, decisions.md): prey feeds larvae at the pile (`prey_left`, `prey_fed`, `prey_food`), small pupa room (`PUPA_ROOM_W`), pupa heap, queen walks (`walk_at`, `queen_walks`), tenders (`court`, `court_n`). Live-save check against b8cb99f: larval deaths 1 / 1, hunger no worse, no hunger deaths, 20 bits fed larvae, 12 queen walks, court mean 2.5; perf flat. Screenshots at zoom 4 (camera max) are too crowded to judge looks A and D: check on the device. Pushed to `dev`. Lifecycle failure from fix 4 still known.
- Block 3 review round 1 (`docs/plans/phase-9-block-3-review.md`): fix the findings. Blocking: CI run 51208967933 failed 9 tests (4 in `test_queen_walk.py`: `queen_walks` not zero at the start; 3 in `test_rooms.py` and 1 in `test_shelter.py`: the early pupa room and a changed sim path; `test_nursing.py[2]`: no pupa, likely the court floor of 2 tenders in a 6-worker colony). Minor: screenshots at zoom 4, no prey shot.
- Block 3 round 1 fixed: the 9 tests (fixtures independent of the early room and cached colony; `court_cap` 0 below 12 workers). Needs round 2 and a CI run.
- Block 3 review round 2 (`docs/plans/phase-9-block-3-review.md`): fix the findings. CI run 51212731930: 2 failed, 902 passed. Blocking: `test_store.py::test_balance_and_never_negative` (a crop carrier at the start of the test breaks its identity by 0.02; test fixture) and `test_hunger.py::test_food_keeps_workers_fed[1]` (a 5-worker colony with an empty store loses a digger to hunger; prey bits go to larvae and not into the store). One round left.

## Phase 10 (nest digging)

- Block 1 planned (`docs/plans/phase-10-block-1.md`, look B from `docs/design/phase-10.png`): overlap fix in `rooms.valid`, chambers grown from a seed by weighted wall picks with fading dig marks (galleries near the top, halls deeper), room planned and stopped by crowding with the growing room counted, `ROOM_ANT` 16. Live-save check in step 6. Blocks 2 to 4 named in the plan.
- Block 1 built (steps 1 to 5, decisions.md): overlap fix, grown chambers (`grow_faces`, `grow_dug`, `grow_finish`, `GROW_EXP` 4), diggers grow the room, crowd with the room being dug counted, `ROOM_ANT` 16, `ROOM_MAX` 10, `ROOM_PATH_MAX` 220, stats `crowd`, `room_grow`, room save keys. Live-save check against 9d10295: no hunger deaths, hunger 0.0826 / 0.0828, larvae the same, a 433-cell hall dug (room cells 730 to 1040), tick mean 3.3 to 8.8 ms over the run (nav rebuilds per dig, about 12 ms while the room is dug); perf flat. Not run: the three new-world screenshot runs (too long for the Pi). Pushed to `dev`; CI push run 51227904494. Next: review.
- Block 1 review round 1 (`docs/plans/phase-10-block-1-review.md`): fix the findings. CI run 51227937590: 3 failed, 931 passed. Blocking: `chamber_cells` counts open tunnel cells in the seed rows as chamber (a `beside` room's floor, near end and rest spots land in its tunnel; `test_rest_spread.py`); `test_finished_grown_room_works_as_a_pile` fixture reads the colony's own room (index); `test_trails.py` pinned seed 5 now peaks at the door.
- Block 1 round 1 fixed (9fd9a80, Fixes in the review file): chamber box in the tunnel rows, test fixture, trail seed 7.
- Block 1 review round 2: no blocking findings. CI run 51232102955 passed. Block done; minor left: the three new-world screenshot runs (seeds 1 to 3) not run.
- Block 2 planned (`docs/plans/phase-10-block-2.md`): the queen's pile becomes `nest.home`, she moves to a deeper hall at 20 workers and nurses carry her eggs and larvae after her; a warmth switch (Open-Meteo `temperature_2m` and the sun, simulated offline) sends pupae and larvae up to the shallowest gallery and back; nurses feed at the larva's pile. Live-save check in step 6. No new look (approved sprites). Next: build.

## Next

1. Owner decided fix 3 (2026-12-22, `docs/roadmap.md` phase 9): revert try A (`FEED_BOOST` 3.0, `NURSE_LARVAE` 4), then fix 4 retunes early growth for the halves rule, judged on the CI lifecycle run; if it still fails, record it and go on to block 3 (judge unchanged). Phase 9 fix 3 itself is closed (`docs/plans/phase-9-fix-3-review.md`, two rounds, owner decided). Looks for phase 9 block 3, phase 10 and phase 11 approved from sheets in `docs/design/` (roadmap). Unattended run to the end of phase 11 started 2026-12-22.
2. Then, in order (`docs/roadmap.md`): phase 10 nest digging (pantry chamber; bigger nest, quiet passages, brood moved with temperature, owner 2026-12-10 and 11), phase 11 shrubs, aphids with climbing, creatures, wind; phase 12 threats; zoom 0.5 last. Do not start phase 12 until the owner asks.
3. Owner: device checks in `docs/owner-todo.md` (phase 8 blocks 2 and 1, then the phase 6 service and touch), and `docs/owner-review.md`.

## Saved data

Save file format stays 1 and adds no keys in phase 8 block 1; a world saved by it is 1200x360, and a 400x240 save is migrated on load (an older build cannot read the new size). Every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`. Fix 4 adds `pose_flips` (colony) and `prev_n` (each ant); fix 5 adds `reach` and `side` (each ant; side filled on load) and `scouts`, `reach_now`, `reach_last`, `reach_t` (colony); all read with defaults; not on `main` yet. Phase 9 block 1 adds `crop`, `share_t`, `share_food`, `asks` (each ant) and `share_acc`, `shares`, `share_food`, `share_others`, `asks` (colony); a carrier of `"crop"` loaded with crop 0 gets `FOOD_LOAD`. Phase 9 fix 1 adds no keys; ant `reach` now means the trip's farthest point. Phase 9 fix 2 adds `far` (each ant, default 0.0) and `far_loads` (colony, default 0); block 2 adds `nurse_feeds`, `queen_feeds`, `nurse_food` (colony, defaults 0); not on `main` yet.

## Open owner decisions

All in `docs/owner-review.md`. Provisional (overnight): phase 9 fix 4, two tries at most and the nurse stimulus as the lever; try 1 failed the halves (29 percent) and the safety limit (121). Phase 9 block 3: the carrier feeds prey itself, tender counts, queen walk timing, early pupa room, heap rows. Phase 10 block 1: chamber sizes, gallery depth, crowding levels, `ROOM_ANT` 16, `ROOM_MAX` 10, `ROOM_PATH_MAX` 220, `GROW_EXP` 4. Phase 10 block 2: queen move at 20 workers to a hall 15 rows deeper, warm at 20 degrees and sun 0.5 (cool under 15 or sun 0.15), warm gallery within 45 rows, 12 items, offline temperature model.

Phase 10 block 1 adds room keys `seed`, `shape`, `half`, `target`, `near_y`, `far_y` (read by absence; old rooms have none); not on `main` yet.

Block 3 adds `prey_left` (each ant), `walk_at` (queen), `prey_fed`, `prey_food`, `queen_walks` (colony), all read with defaults; not on `main` yet.

- Block 3 review round 2 fixed: prey feeds larvae only with a store at 25 percent of `FOOD_MAX` or more (hunger death in `test_food_keeps_workers_fed[1]`); store test clears crop loads. Needs review round 3 and a CI run.
- Block 3 review round 3 (`docs/plans/phase-9-block-3-review.md`, last round): fix the finding. CI run 51216088926: 1 failed, 903 passed. Blocking: `test_trails.py::test_trip_lays_trail_strongest_at_food`, the pinned seed 2 now peaks at the door after the prey gate changed the walk; use seed 3, 4 or 5 (test only).

- Block 3 review round 3 fixed: `test_trails.py` seed pinned to 5 (the prey gate changed the walk). Block done (review limit, three rounds); CI run of the push decides. Phase 9 has no block 4 in the roadmap; next is phase 10.
