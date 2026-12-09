# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 5 block 5 built).

## Where we are

Phases 1 and 2 are on `main` (7fa788c). On `dev`: phase 3 blocks 1 to 7, phases 4 (action camera, rounded edges), 5 (foraging, trails, food store), 6 (appliance: systemd service, farm.log, health tool) and 7 (weather, shelter, wash, live Open-Meteo) from the overnight run 2026-12-08 to 09; every block reviewed with no blocking findings. Per-block detail is in `docs/decisions.md` and the review files in `docs/plans/`.

Phase 7 block 5 is built and reviewed (CI test fixes). Next: push `dev`, CI green, a passing lifecycle run, the long checks, merge into `main` (owner).

## Phase 5 block 5 (laying within what the colony can feed)

Built on `dev` (`docs/plans/phase-5-block-5.md`), after lifecycle run 48255191991 (83 of 224 workers starved, peak 121 against the limit 120). The full-store bypass in `food_ok` is gone: a store at 90% of `FOOD_MAX` counts intake as `food_in_d` times `FULL_HEADROOM` 1.15, and the gate stays `intake >= need`. `brood_ok` adds a cap of `0.4 * workers + 8` brood. `test_refusal_waits` was a test fault (stale `trail_wait` from setup), fixed in the test. Light checks pass (trails, level, brood, food trend, opening, nursing, forage). Numbers are planner values for the lifecycle run to judge: hunger deaths at most 10% of born, limit never reached, halves within 15%.

Waiting for the owner: `git push origin dev`, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`. Left over from block 4: the store screenshot with food in it, when that run is read. Saved data: no change (block 4 added colony `food_in_d`, `food_use_d`, stats `food_in_d`, `food_use_d`, `food_need_d`).

## Lifecycle run

Run 48255191991 (dev 3264650) failed as above. Run 48180694933 (block 7 code): levels off, grows, queen dies of age, a new world starts; failed no hunger spiral (66 of 206 born starved) and the safety limit (121 of 120). Phase 5 replaced the stopgap food since. Run 48242319616 on 356a216 judges the current balance (result not yet read).

## Saved-data changes on dev, not on main

Phase 7 block 4: settings gain `weather: {"live": bool}` (default true); stats records gain `wx_ok`, `wx_fail`, `wx_age`, `weather_src` may be `"live"`; no save change.

Earlier blocks (phase 7 blocks 1 to 3, phase 6 blocks 1 and 2): fields are listed in `docs/decisions.md`.

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`. Fields by block are listed in `docs/decisions.md`. Older saves load.

## Open owner decisions

Provisional, from the overnight run, all in `docs/owner-review.md`: phase 7 (live weather fetch 15 min, retry 5 min, stale 40 min; wash look B; shelter and storm plug numbers; rain drops A), phase 6 (systemd service, `MemoryMax=400M`, health limits), phase 5 (food look B, store look A, trail values), phase 4 (edge look D, director pacing, gesture fallback), `FEED_COST_D = 0.005`, phase 2 block 3 save rules. Majors: species switch or larger worker class. Parked: faster tests.

## Not yet run

Full suite, soak, the lifecycle result, the device check with the cable pulled and the 3 day run (`docs/owner-todo.md`). Block 5 light checks passed: director, modules, rooms, applog, live weather, appliance, health (136 tests).
