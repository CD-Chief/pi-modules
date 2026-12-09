# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-09 (phase 7 block 5 planned).

## Where we are

Phases 1 and 2 are on `main` (7fa788c). On `dev`, pushed (356a216): phase 3 blocks 1 to 7, and phases 4 (action camera, smoother look), 5 (foraging, pheromones), 6 (appliance) and 7 (weather) from the overnight run 2026-12-08 to 09, every block reviewed with no blocking findings. The push run 48242329789 failed 3 of 731 tests (date-dependent weather, a hatchling in a digger test, logger state between tests); block 5 of phase 7 fixes them: `docs/plans/phase-7-block-5.md`. Then: a passing lifecycle run, the long checks, and merge into `main`.

## Lifecycle run

Run 48180694933 (block 7 code, 590ae4f): levels off (mean 57.6 workers, halves 4 percent apart), grows (peak 80), the queen dies of age at day 408, the colony ends, a new world starts; FAILED no hunger spiral (66 of 206 born starved, 20 in 10 days; 29 of 237 laid died as larvae) and the safety limit (121 of 120): it overshoots to 80 and starves back. Phase 5 replaced the stopgap food since, so run 48242319616 on 356a216 (in progress) judges the current balance.

## Next block

Phase 4 is built on `dev`, not pushed. Blocks 1 (touch, camera zoom, `--camera`, `cam_*` stats) and 2 (auto director, `cam_kind`, `cam_shots`, `cam_events`): review round 1 of each, no blocking findings. Block 3, rounded edges (`docs/plans/phase-4-block-3.md`), review round 1: no blocking findings: rounded edges, about 9 ms a frame per dug cell on the Pi; the device check decides. Phase 4 still to close (push `dev`, CI green, lifecycle run, merge). Phase 5 block 1 (`docs/plans/phase-5-block-1.md`), review round 1: no blocking findings (one minor: an item can fall into a tunnel dug below it and spoil there). Surface food found by touch; 88 percent of items spoil (block 2 trails). Block 2 (`docs/plans/phase-5-block-2.md`): trail grid (`trails.py`), foragers lay trail home, searchers choose to follow, trails fade, `--trails` overlay; review round 1: no blocking findings (two minor: trail band fixed at load can miss worn mound cells after a restore; a follower leaving range may re-follow at once). Tuning run: peak 6, deaths_hunger 0, spoiled share 0.89 (trails appear only near day 55). Block 3 (`docs/plans/phase-5-block-3.md`), review round 2: no blocking findings (store screenshot retaken in daylight, heap clear): the two block 2 minor fixes, store heap (option A), `food_in`/`food_used`/`food_over` counters, tap to drop food, director events "drop" and "trail"; tuning run peak 6, deaths_hunger 0, food 0 to 0.68. Last block of phase 5; phase 5 is done on `dev`; left: push `dev`, CI green, lifecycle run, merge (owner), then phase 6. Phase 6 block 1 (`docs/plans/phase-6-block-1.md`), review round 2: no blocking findings (round 1 fixes checked: logger cleared around every test in `tests/conftest.py`; pygame import and init inside the logged `try`): systemd user service started from the desktop autostart, restart always, `MemoryMax=400M`, rotating `farm.log`, `cpu_pct` in stats, install and uninstall scripts (the owner installs). Block 2 (`docs/plans/phase-6-block-2.md`), review round 2: no blocking findings (round 1 fix checked: offset `--since` now turned into naive local time): `swap_mb` in stats and `tools/health.py` (memory slope on RSS plus swap, peak, objects, CPU, fps, gaps from `stats.jsonl`; crashes and unclean starts from `farm.log`); last block of phase 6; phase 6 is done on `dev`; left: push `dev`, CI green, the owner's install, device checks and 3 day run, then merge (owner). Phase 7 block 1 (`docs/plans/phase-7-block-1.md`), review round 1: no blocking findings (one minor: the last drop can stay frozen for a few seconds after rain ends): simulated weather (clear, cloudy, rain, wind) in the sky, rain drops, wet soil, `--weather`, weather stats; Block 2 (`docs/plans/phase-7-block-2.md`), review round 2: no blocking findings (round 1 fixes checked, e901074: room digging pauses while plugged, the plug waits for spoil carriers; storm preempt tested in the director); built: ants shelter in rain (`shelter.py`), a storm plug at the entrance reopened 120 sim s after, director events rain, storm, wind, plug, unplug (storm cuts in); saves gain shelter and plug keys; stats `shelter`, `plugged`, `plugs`, `shelters`. Block 3 (`docs/plans/phase-7-block-3.md`), review round 2: no blocking findings (round 1 fixes checked: screenshots redone with the colony running through 3000 sim s of rain, mound clearly lower, not wider, 0 slid; flat-layer wash test always asserts); built: rain washes the spoil mound (grains slide off steep steps, then wash away), the phase 3 mound wear removed, stats `washed`, `slid` replace `worn`. Block 4 (`docs/plans/phase-7-block-4.md`), review round 1: no blocking findings (one minor: no log line when the first fetch at boot fails, as decided): live weather from Open-Meteo in a daemon thread (`runner/openmeteo.py`), mapped onto the four states, simulated when no good sample for 40 min; `--weather sim`, `weather.live` setting, stats `wx_ok`, `wx_fail`, `wx_age`; `farm` log line on a source change. Last block of phase 7; phase 7 is done on `dev`; left: push `dev`, CI green, the owner's device check with the cable pulled, merge (owner), then phase 8. Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Phase 7 block 4: settings gain `weather: {"live": bool}` (default true); stats records gain `wx_ok`, `wx_fail`, `wx_age`, `weather_src` may be `"live"`; no save change.

Phase 7 block 3: colony gains `washed`, `slid`, `wash_acc` (read with `.get`); `worn`, `wear_acc` no longer written, ignored on load; stats records lose `worn`, gain `washed`, `slid`.

Phase 7 block 2: colony gains `shelter`, `shelter_t`, `brave`, `rain_plug`, `plug_hold`, `plugs`, `shelters` (read with `.get`); ant `task` may be `"plug"` or `"unplug"`; stats records gain `shelter`, `plugged`, `plugs`, `shelters`.

Phase 7 block 1: stats records gain `weather`, `weather_src`, `rain`, `wind`, `cover`, `wet`; no save change. Phase 6 block 2: stats records gain `swap_mb`. Phase 6 block 1: stats records gain `cpu_pct`; new `<data_dir>/farm.log` (+ `.1`, `.2`) on persisting runs.

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`:
- colony: `brood` items `{stage, age, fed, pile, small, hunger, neglect}`, `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`.
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause`.
- colony (block 7): `worn`, `wear_acc` (dropped in phase 7 block 3, ignored on load).
- colony (phase 5 block 1): `foods` items `{kind, x, y, left, t}`, `food_next`, `food_spawned`, `food_expired`; `supply` no longer written, ignored on read. Ant `carrying` may be `"seed"`.
- colony (phase 5 block 2): `trail_follows`, `trail_ignores`. Ants: `liberty`, `trail_t`, `trail_wait`; `task` may be `"trail"`. Trail grid not saved.
- colony (phase 5 block 3): `food_in`, `food_used`, `food_over`, `food_dropped`; food items may carry `dropped: True`.
- nest: `opened`, `rooms`, `work`. Top level `end_left`, `summary`. `colonies.jsonl` beside the save (lines gain `brood_lost`).
Older saves load.

## Open owner decisions

- Phase 7 block 4 (provisional, overnight, `docs/owner-review.md`): live weather fetch 15 min, retry 5 min, stale 40 min; WMO mapping thresholds (wind 30 km/h or gusts 45, cloudy from 60 percent); coordinates to 1 decimal; live only on the real-clock live app.
- Phase 7 block 3 (provisional, overnight, `docs/owner-review.md`): wash look B, slide then wash (demo `docs/design/phase-7-block-3.html`); from rain 0.2, one grain per 15 sim s of full rain, slide on a 2 row step; stats `worn` removed.
- Phase 7 block 2 (provisional, overnight, `docs/owner-review.md`): shelter numbers (rain 0.2 on, 0.1 off, at most 5400 sim s, hunger ends it), storm plug (2 workers, one row, reopened 120 sim s after), director weights with storm cutting in.
- Phase 7 block 1 (provisional, overnight, `docs/owner-review.md`): rain drops A and wet soil A (demo `docs/design/phase-7-block-1.html`); simulated weather numbers, sky clock, not saved; phase 7 split in four blocks.
- Phase 6 block 2 (provisional, overnight, `docs/owner-review.md`): health limits (memory 4 MB a day, peak 300 MB, objects 1000 a day, CPU median 25 and p95 50, fps 13, gaps 10 min, no crash or unclean start); footprint `rss_mb + swap_mb`; new `tools/health.py`.
- Phase 6 block 1 (provisional, overnight, `docs/owner-review.md`): autostart as a systemd user service from an XDG autostart entry; restart always every 10 s, never give up; `MemoryMax=400M`; `farm.log` 1 MB x 3.
- Phase 5 block 3 (provisional, overnight, `docs/owner-review.md`): store look A (demo `docs/design/phase-5-block-3.html`); tap rules (kind by spawn weights, at most 4 dropped, 0.45 s wait, director cuts to a drop).
- Phase 5 block 2 (provisional, overnight, `docs/owner-review.md`): trail values (half-life 200 sim s, k 0.3, n 2, liberty 0 to 0.6, refusal hold 30 s); trail grid not saved.
- Phase 5 block 1 (provisional, overnight, `docs/owner-review.md`): food look B (demo `docs/design/phase-5-block-1.html`); food amounts kept at today's intake (seed 1, insect 6, honeydew 8 loads, one item per 200 sim s, at most 8).
- Phase 4 block 3 (provisional, overnight, `docs/owner-review.md`): edge look D (smoothed edge with the wall line); C is `EDGE_LINE = False`. Demo `docs/design/phase-4-block-3.html`. Device check in `docs/owner-todo.md`.
- Phase 4 block 2 (provisional, overnight, `docs/owner-review.md`): director pacing (close-ups 20 s, wide 30 s after every 3 close-ups, zoom 2 moving and 3 still, no caption).
- Phase 4 block 1 (provisional, overnight, `docs/owner-review.md`): gesture mode fallback by default until the touch probe runs; manual badge B. Settings gain `touch.gestures` (additive, not on main).
- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Phase 7 block 4: light checks passed (openmeteo, weather, sky, live weather, settings, modules, telemetry: 58 passed; pyflakes; py_compile). No test touches the network. No screenshots (no new look). Not run: full suite, soak, device check with the cable pulled (`docs/owner-todo.md`).

Phase 7 block 3: light checks passed (wash, spoil, colony, state, resume, trails: 80 passed; modules, telemetry, recorder: 23 passed; pyflakes). Two save round-trip tests failed once the wear stopped moving the mound (the unsaved trail grid steered followers apart); the tests now empty the trail grid first. Screenshots `.screenshots/phase-7-block-3/before.png` (seed 42, `--brood-speed 200`, 16000 ticks clear, spoil 141) and `after.png` (then normal ageing and rain 0.8 for 30000 ticks, scratch script): 160 grains washed, 0 slid, spoil 141 to 31; the mound is clearly lower, not wider (no 2 row step on this mound; the slide is unit tested). The sky stays clear in the shots since only the colony was fed rain. Not run: full suite, soak, device check.

Phase 7 block 2 review round 2: shelter, roles, director tests (41 passed), pyflakes. Fix: shelter, roles, opening, nest, director, forage, refuse tests (97 passed), pyflakes. Full suite and soak not run.

Phase 7 block 2: build light checks passed (shelter 15, forage, refuse, roles, opening, nest, events, director, resume, state: 111 passed; modules weather tests; pyflakes). Screenshots `.screenshots/phase-7-block-2/plugged.png` and `wide.png` (seed 42, `--brood-speed 200`, 73500 ticks: the nest opened through one column, so one soil cell closes it; no ant above ground). The nest sits at the left edge, so the close-up is not centred on the entrance. With `--brood-speed 200` the colony dies of age soon after, unrelated to the shelter. Not run: full suite, soak (the CI soak uses real-clock weather; a shower keeps ants in for up to 5400 sim s), device check.

Phase 7 block 1: review round 1 reran weather, sky, render, modules tests (67 passed), pyflakes. Build: light checks passed (weather, sky, render, edges, modules, telemetry, recorder tests; pyflakes). Screenshots `.screenshots/phase-7-block-1/` clear, cloudy, rain, wind: rain shows drops, greyer sky and topsoil 30 percent darker; the 12 rain clouds overlap, so the cover reads patchy rather than full. Full suite, soak and the device check (CPU in rain) not run.

Phase 6 block 2: review round 2 reran health and telemetry tests (25 passed), pyflakes. Fix checked with health tests (18 passed), pyflakes. Build: light checks passed (telemetry, recorder, soak, health tests; pyflakes; py_compile). Judge run once on the old live data: no traceback, exit 2 (1.28 days, no cpu_pct, no farm.log), as expected. No screens changed. Full suite, soak and the 3 day run not run.

Phase 6 block 1: review round 2 reran recorder then applog tests (14 passed) and with appliance tests (32 passed), pyflakes. Fixes checked with recorder then applog tests (14 passed), pyflakes. Build: light checks passed (applog, recorder, telemetry, soak, appliance tests; pyflakes; `bash -n`). No screens changed. Install scripts not run against the real HOME; full suite, soak and device checks not run.

Phase 5 block 3: light checks passed (trails, wear, forage, food, render, sprites, store, hunger, nursing, state, resume, telemetry, touch wiring, gestures, camera, modules, director, event hooks, events; pyflakes); tuning run done (decisions); screenshot `.screenshots/phase-5-block-3/store.png`. Full suite and soak not run (CI).

Phase 5 block 2: light checks passed (trails, forage, hunger, food, event hooks, state, resume, colony, render, modules, telemetry tests; pyflakes); 60 day tuning run done (decisions); screenshot `.screenshots/phase-5-block-2/trails.png` (trail faint at night). Full suite and soak not run on the Pi (CI runs them on push). Phase 5 block 1 and phase 4 block 3 light checks passed earlier. Device checks in docs/owner-todo.md (phase 4 blocks 1, 2, 3) not run.
