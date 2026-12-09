# Review: phase 5 block 3

## Round 1, 2026-12-09, against main...HEAD (71c126b)
1. [blocking] .screenshots/phase-5-block-3/store.png, the plan's screenshot line asks for the founding chamber zoomed "with a heap visible"; the shot is at night (sim 47000 s), food about 0.3 (4 pellets) and ants rest on the floor over it, so no pellet can be told apart from the brood and ants and the heap cannot be compared with option A of `docs/design/phase-5-block-3.html` (the build notes say so). Fix expected: retake it in daylight with a heap of several pellets clear of ants, for example a `--ticks` value from the tuning run's `stats.jsonl` where it is day and food is near its high (0.5 to 0.68), same `--camera 4,PX,PY` on the floor cells; look at it and note in the build notes that the heap sits at the near end of the floor with the brood at the far end. If no seeded moment shows it clear of ants, say so and add a second shot of the heap from a fixture (food set to `FOOD_MAX`) through the real renderer.

Checked with no finding: trail band and mask rebuild on `surface_rev` (both writers bump it; uncovered cells decay; test), range turn-back sets `trail_wait` (test), `store_count` and `store_layout` (both sides, inside the chamber, fixed pattern; tests), heap cached on `(count, light)` and redrawn on a count change (render test), counters on every take and add of `colony.food` (only `workers.eat`, `brood.feed_open`, `brood._eat_starved` and the load drop write it), proportion and balance tests, saved with `.get`, tap mapping at zoom 1 and zoom 3 panned, the dispatch order (tap then double tap on the second press) clears the pending drop, every drop rule tested, spawn cap counts spawned items only, "drop" and "trail" events and their tests, tuning run in bounds (peak 6, deaths_hunger 0).

Verdict: fix the findings above

### Fixes
1. Fixed: store screenshot retaken in daylight (`--at` noon, sim 49440 s, food about 0.65), heap clear of ants at the tunnel end of the floor; build notes updated.

## Round 2, 2026-12-09, against main...HEAD (6cbfc0d)
Round 1 finding 1 checked: fixed. `.screenshots/phase-5-block-3/store.png` is in daylight at camera 4 on the founding chamber; a heap of several seed and honeydew pellets sits on the floor at the tunnel (near) end, mostly clear of the ants, with the queen and brood at the far end, as option A of `docs/design/phase-5-block-3.html`. The fix changed docs only (no code), so the round 1 code checks stand.

Verdict: No blocking findings
