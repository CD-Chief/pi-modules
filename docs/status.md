# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 8 fix 2 built).

## Where we are

`main` is at ac0e178 ("Merge dev into main"): phases 1 to 7 are done and reviewed.

- Phase 3: colony life (brood, opening, foraging out, midden, rooms, the end card, wellbeing, levelling off near 60 workers, limit 120, mound wear).
- Phase 4: action camera (auto director, swipe, pinch, double tap, back to auto after 30 s idle), rounded edges, blended terrain look B.
- Phase 5: foraging, trails, food store, the food gate and brood cap that stop boom and bust, food in the crop delivered before a role change.
- Phase 6: appliance (systemd user service, farm.log, `tools/health.py`). Built, not installed on the Pi.
- Phase 7: weather (rain, storm plug, wash, live Open-Meteo), weather drives the camera.

Detail: `docs/decisions.md`, review files in `docs/plans/`. `dev` is ahead of `main`, not pushed.

## Checks on the merged code

Full suite, lifecycle and soak on `main` passed on CI (phase 7 merge); soak RSS 73.6 MB.

## Live farm

Updated 2026-12-09 to 3ed613c on `dev` (phase 8 fix 2, reviewed) (`docs/live-farm.md`): phase 8 blocks 1 and 2, fixes 1 and 2, `ROOM_ANT` 10, and the evening backlight (160 after sunset, down to 40 by 22:00). The save is now 1200x360; the 400x240 save is in `/home/pi/farm-data.backup-2026-12-09-phase8`. Resumed with 69 ants. Still started by hand (no service yet), so a reboot stops it.

## Phase 8 fix 1 (done: review round 1, no blocking findings)

The action camera never cut to a close-up on the resumed live colony (event clock `start_t + t` far behind `sim_time`). `AntFarm._realign_clock` realigns `start_t` on resume (no end card). Plan: `docs/plans/phase-8-fix-1.md`. On a copy of the live save, 1200 sim s gave 32 shots with close-up kinds. Save format unchanged. The live farm needs this deployed (or its save's `start_t` set to `sim_time - t`) before it shows close-ups. Light checks pass. Review: `docs/plans/phase-8-fix-1-review.md`, round 1, no blocking findings; one minor waits (the test stamps the event clock by hand instead of through `Colony.update`).

## Phase 8 block 1 (done: review round 1, no blocking findings)

World 1200x360 cells (`GRID_W`, `GRID_H`, `SKY_TOP` 120), drawn by view, wide shot on the nest entrance, trail work in a box, old 400x240 saves carried into the middle (offset 400, 120). Plan: `docs/plans/phase-8-block-1.md`. Steps 1 to 7 committed on `dev`, not pushed. Review: `docs/plans/phase-8-block-1-review.md`, round 1, no blocking findings; two minor ones wait (zoom 1 draw a little over its budget while CPU fell, accepted pending the device check; a sharp ridge at the migration seam).

- Light checks pass: pyflakes, py_compile, the named tests of each step. Not run: full suite, soak, lifecycle (CI), the device check (`docs/owner-todo.md`).
- Numbers (`tools/perf.py`, old colony migrated, farm running on the same Pi; decisions row "Phase 8 block 1 against the baseline"): tick time, CPU, steady RSS (+30 MB) and peak (+16 MB) within budget; zoom 2 draws faster; the zoom 1 draw is over the 10 percent budget (+34 percent median in rain, +12 clear; a quieter A/B gave +10 to +19). Left for the review.
- Old save fixture `tests/data/save-400x240.json.gz` (38 workers, 2 rooms): made at normal brood speed, because `--brood-speed 200` kills the colony before it has workers.
- Screenshots: `.screenshots/phase-8-block-1/`. A small ridge shows at the seam where new land meets the old surface (steps of 1).
- Tests of `test_render.py` run at the legacy 400x240 size (fixture); the view tests are in `test_render_view.py`.

## Phase 8 block 2 (done: review round 2, no blocking findings)

True-scale grass on a back layer: `modules/antfarm/plants.py` (seeded clumps, tufts, clover, rosettes; `blade_outline`; `shown`), `Renderer._paint_flora` (layer between sky and ground, colourkeyed, painted only near the view), stats `plants`, `flora_ms`, `flora_builds`. Nothing saved. Plan: `docs/plans/phase-8-block-2.md`. Steps committed on `dev`, not pushed.

- Light checks pass: pyflakes, `test_plants`, `test_render`, `test_render_view`, `test_modules`. Not run: full suite, soak (CI on push).
- Numbers (decisions rows "Phase 8 block 2 against the baseline"): the farm on the same Pi makes them noisy; rain draw1 reads +16 to +38 percent and CPU up to +1.6 points against baselines that differ by 25 percent among themselves. A plant repaint is about 42 ms (once per light or wet step). For the review.
- Screenshots: `.screenshots/phase-8-block-2/` (noon with nest, mound, night, rain, zoom3 with ants at the blade bases), all read.
- Review: `docs/plans/phase-8-block-2-review.md`, round 2, no blocking findings; one minor waits (rain draw1 and the 42 ms repaint, for the device check).

## Phase 8 fix 2 (done)

Ants rested on the first floor cell of their room, at the doorway. Now they settle on the least crowded of 6 sampled floor cells first (task `settle`, `Ant.walk_to`, `workers.rest_spot`; config `SETTLE_*`; stat `rest_stack`). Plan: `docs/plans/phase-8-fix-2.md`. On a copy of the live save, 1200 sim s: peak stack 5 to 1, room 6 rested on 3 of 28 floor cells before, 27 after. Save format unchanged (`settle` joins `state.CELL_TASKS`). Light checks pass. Review: `docs/plans/phase-8-fix-2-review.md`, round 1, no blocking findings (one minor: the half-floor check is read over the run). The live farm needs this deployed (`docs/live-farm.md`, "Update it").

## Next

1. Deploy phase 8 fix 2 to the live farm. Owner order (2026-12-09, not yet in the roadmap): phase 8 fix 3 (food over the whole surface, forage range grows with the colony), then nest digging (research done: `docs/research-digging.md`); climbing joins aphids (block 5). Record that in `docs/roadmap.md` and `docs/decisions.md`, then plan fix 3 (`/plan-next`). Then phase 9, zoom 0.5 last.
2. Owner device checks in `docs/owner-todo.md`: phase 8 block 2 (grass at arm's length, night, rain, CPU), then phase 8 block 1, then install the phase 6 service and the touch checks.
3. Read `docs/owner-review.md`: choices the overnight run made for the owner.
4. Phase 9 (threats) follows phase 8; do not start it until the owner asks.

## Saved data

Save file format stays 1 and adds no keys in phase 8 block 1; a world saved by it is 1200x360, and a 400x240 save is migrated on load (an older build cannot read the new size). Every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`.

## Open owner decisions

All in `docs/owner-review.md`.
