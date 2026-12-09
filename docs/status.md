# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 8 block 1 planned).

## Where we are

`main` is at ac0e178 ("Merge dev into main"): phases 1 to 7 are done and reviewed.

- Phase 3: colony life (brood, opening, foraging out, midden, rooms, the end card, wellbeing, levelling off near 60 workers, limit 120, mound wear).
- Phase 4: action camera (auto director, swipe, pinch, double tap, back to auto after 30 s idle), rounded edges, blended terrain look B.
- Phase 5: foraging, trails, food store, the food gate and brood cap that stop boom and bust, food in the crop delivered before a role change.
- Phase 6: appliance (systemd user service, farm.log, `tools/health.py`). Built, not installed on the Pi.
- Phase 7: weather (rain, storm plug, wash, live Open-Meteo), weather drives the camera.

Per-block detail is in `docs/decisions.md` and the review files in `docs/plans/`. `dev` is one commit ahead of `main` (19bd34b, the live-farm table row), not pushed.

## Checks on the merged code

- Full suite on CI: run 48294034099, pass.
- Lifecycle (whole life of seed 42, 6,000,000 ticks): run 48297444915, pass. Hunger deaths 0 of 140 born, peak 65 workers, mean 50.8, limit never reached.
- Soak on `main`: run 48299894763, pass. RSS 73.61 to 73.87 MB, objects 41510 to 41502.

## Live farm

Updated 2026-12-09 to ac0e178 (`docs/live-farm.md`). Backup of the data before the update: `/home/pi/farm-data.backup-2026-12-09`. It resumed the colony: 58 workers, 31 brood, queen day 172, live weather, camera on auto, 15 fps, RSS about 145 MB. Still started by hand (no service yet), so a reboot stops it.

## Next

1. Owner device checks in `docs/owner-todo.md`, most useful first:
   - install the phase 6 service (start on boot, restart after a crash), then the 3 day run judged by `tools/health.py`;
   - touch on the real screen: run the touch probe, then swipe, pinch, double tap and the 30 s return (first real use of touch);
   - terrain look B, weather and camera pace at arm's length.
2. Read `docs/owner-review.md`: choices the overnight run made for the owner.
3. Phase 8 (living surface), block 1 planned: `docs/plans/phase-8-block-1.md` (world 1200x360, drawn by view, wide shot on the nest, live colony carried in; demo `docs/design/phase-8-block-1.html`). Next: build it. The farm already runs 16 to 18 percent CPU in rain against a 10 percent target, so every block holds the load (budget in the plan). Phase 9 (threats) follows; do not start it until the owner asks.

## Saved data

Save file format stays 1; every field added in phases 3 to 7 is additive and read with a default, so older saves load (the live farm resumed this way). Fields by block are in `docs/decisions.md`.

## Open owner decisions

All in `docs/owner-review.md`.
