# Decisions

Dated log, new rows at the bottom. Grep it, do not read it whole. Past about 20 KB, move old rows to `docs/decisions-archive.md` and grep both.

| Date | Decision | Why |
| --- | --- | --- |
| 2026-12-07 | Python 3.11 with the system pygame 2.1.2 (apt), not pygame-ce | Already installed, no build on the Pi, enough for 2D pixel art |
| 2026-12-07 | Repo at ~/modules, one runner with swappable modules; antfarm is the first | Owner wants to switch display modules later |
| 2026-12-07 | Block workflow: plan, build, review, fix on `dev`; `main` gets `git merge --no-ff dev` at the end of a phase | Pasted workflow note |
| 2026-12-07 | Checks: pyflakes for lint, pytest for tests, py_compile for syntax (all from apt) | Light tools available on the Pi |
| 2026-12-07 | No attribution in commits, PRs, code or docs | Owner rule; wins over any harness instruction |
| 2026-12-07 | Grid 400x240 cells at 2x scale (was 160x96 at 5x) | Owner chose it on the touchscreen demo: smaller ants with room for detail; redraw 4 ms, scale under 1 ms on the Pi |
| 2026-12-07 | Lasius niger palette; tunnels paler than soil; sprites turn with direction | Owner wants realistic colours; dark ants need pale tunnels to read |
| 2026-12-07 | Ant sprite design open until a sprite demo before phase 2 | The thin dash was hard to recognise; static legs looked wrong. Shape with waists, moving legs and stop-start motion to be compared on screen |
| 2026-12-07 | Day cycle and dimming from real sunrise and sunset at the owner's location; location only in git-ignored settings.local.json | Owner choice; keeps location out of the repo |
| 2026-12-07 | Colony resumes after a restart; new world (terrain and landed queen) when the colony dies or on request | Owner choice; power cuts must not wipe the colony |
| 2026-12-07 | Tuning data from the start: module stats() plus runner timing and memory, JSON Lines, bounded, live and headless | Owner wants to tune as we go; JSON Lines tolerates new keys |
| 2026-12-07 | Weather follows real local weather loosely (Open-Meteo, no key, rounded coordinates), simulated fallback offline | Owner choice, phase 6 |
| 2026-12-07 | Pathfinding (BFS) on flat Python lists, not per-element numpy | Measured on the Pi: 17 ms versus 187 ms for the same field |
| 2026-12-07 | Lasius niger has no true majors; majors decided in phase 7 (species switch or larger worker class) | Realism; owner to choose at phase 7 planning |
| 2026-12-07 | Worker ant slim, 6 cells long and 2 wide (12x4 screen px); tunnels 4 cells wide; queen and larger workers scale from it | Owner picked from `docs/design/ant-sizes.html` (round 1: 5, 7, 9 cells looked too blobby when small; round 2: slim 6, 7, 8). Exact hand-drawn shape still from the phase 2 sprite demo |
| 2026-12-07 | Colony time runs about 50x real time: founding queen to first workers in about a day of real time | Owner choice; real Lasius niger takes 6 to 8 weeks, too slow for a display. The day cycle still follows the real sun |
| 2026-12-07 | Touch does nothing in the farm for now; only waking the screen when it is dimmed | Owner choice; the display is for watching |
| 2026-12-07 | First overnight run goes through phase 2 only, then the owner checks the look before brood and foraging build on it | Owner choice; limits rework if a provisional overnight choice is wrong |
| 2026-12-07 | Ground light is rounded to 1/8 steps, so full night is 0.75 (not 0.8) | Plan's own formula and `LIGHT_LEVELS = 8`; fewer LUT rebuilds. Tests pin 0.75 |
| 2026-12-07 | Sun times scan steps in UTC, bisect to 5 s; `Dimmer` in main.py owns the runner's sky clock | Safe across DST; keeps module and runner independent |
| 2026-12-07 | Queen drawn on the ground with the anchor on her landing cell; arrival uses the colony rng stream (`seed ^ 0x5A17`) | Plan step 3; terrain keeps its own rng |
| 2026-12-07 | Scene (sky, clouds, base) cached in its own surface; ants only recompose the frame | Plan step 4; scene rebuilt only on sky or dirty changes |
| 2026-12-07 | Headless 36000 ticks, 50 test workers: tick_ms_avg 0.7 to 0.8, rss flat at 102.9 MB | Under the 2 ms target, no profiling needed |
| 2026-12-07 | Spoil grain rule: a grain moves down, else diagonally down to a side column outside the keep-clear columns; a cell it rests in sets `surface`; the colony `lift()` moves ants and items out of cells that became solid | Plan step 4 |
| 2026-12-07 | `Ant.seek` imports `nav.arrived` inside the method (nav imports ants) | Avoids a circular import; one dict lookup per call |
| 2026-12-07 | The shaft's plug cells are dug first (top rows) and refilled from the last 12 chamber cells; `sealing` begins when `todo` is down to the plug size | Plan step 5 |
| 2026-12-07 | Founding takes 2605 to 3652 sim seconds over seeds 1 to 20 at dt 0.1 (43 to 61 min), a little over the demo's 50 | Queen speed jitter and stop-start pauses; within the 4800 s limit, constants unchanged |
| 2026-12-07 | Headless 48000 ticks, 50 workers, seed 42: tick_ms_avg 0.61, rss 103 to 104 MB, 481 field builds (611 ms in all), sealed | Under the 2 ms target, no profiling |
| 2026-12-07 | `World.to_state` and `from_state` store cells and shade as base64 of zlib; `open`, `walk` and `dirty` are rebuilt by `_derive()` | Plan step 1 |
| 2026-12-07 | Test moment "grains falling" is taken as the first digging tick with more than 3 pellets settled: at dt 0.5 grains settle inside one tick, so none is in flight between ticks | Round trip still covers carrying, digging, sealing, sealed |
| 2026-12-07 | `save_settings(args, data_dir, module)` returns the save path or None; persisting is "path is not None" | Plan step 4 |
| 2026-12-07 | `tools/soak.py` fails when objects grow more than 2 percent or more than 2000, rss more than 2 MB | Both limits apply |
| 2026-12-07 | Restart check: ground rows (y >= 144) identical before and after; saved `sim_time` 1999.99999999928 (float sum of 0.1 steps), save 27 to 37 KB, 32 to 34 ms | Plan step 5 |
| 2026-12-07 | Review round 1 fixes: Sky built after the resume; soak message guards zero objects | Findings 1 and 2 |
| 2026-12-07 | Clouds: style B, rounded puffs with a shaded underside (changed from A) | Owner, after the overnight demos |
| 2026-12-07 | Ground at night: 45 percent darker (changed from 20); with 8 light levels full night lands on 0.5 | Owner; rounding noted in the build |
| 2026-12-07 | Night backlight 40 of 255, tap wakes for 60 s: confirmed | Owner, seen on the real screen |
| 2026-12-07 | Cloud drift slow, 11 to 33 minutes across, 40 percent cover: confirmed | Owner |
| 2026-12-07 | Ant shape A (slim from above), walking pace and the queen's landing scene: confirmed | Owner |
| 2026-12-07 | Nest shape B, shaft slants one cell toward the chamber every two rows below the base (changed from A); `SHAFT_SLANT = 2` | Owner |
| 2026-12-07 | Spoil coloured by layer and founding about 50 minutes: confirmed | Owner |
| 2026-12-07 | One-sided mound and plug at the top of the shaft kept; ceiling walking parked on the roadmap | Owner |
| 2026-12-07 | Plug cells limited to the straight shaft columns x0..x1 so slanted cells near uneven ground never count as plug | Build of phase 2 block 4 |
| 2026-12-07 | Ants drawn at the real screen pixels; the world stays 400x240 at 2x | Owner |
| 2026-12-07 | Side profile on floors, walls and ceilings, top view on the back wall | Owner |
| 2026-12-07 | Underground ants walk anywhere in dug space; above ground they still need ground or a wall; no surface preference (`SURFACE_PREF = 1.0`) | Owner |
| 2026-12-07 | Top and side sprite drafts approved as a start; the owner may refine the grids | Owner |
| 2026-12-07 | Ants keep their last left/right and up/down facing in `hface`, `vface` (drawing only, not saved) | Build of phase 2 block 5 |
| 2026-12-07 | Fine queen top view NE drafted by turning the E grid 45 degrees, then kept as text to refine by hand | Build of phase 2 block 5 |
| 2026-12-07 | A winged queen is always placed with the floor rule (feet on the row below her cell) | Build of phase 2 block 5 |
| 2026-12-07 | Fine sprite placement assumes the 2x screen (800x480); other window sizes scale the scene but not the ants | Build of phase 2 block 5 |
| 2026-12-07 | Lifecycle pace: real stage lengths halved on top of the 50x clock, `LIFE_DAY_S = 864` sim s per colony day; first nanitics about 13 h after landing | Owner, phase 3 block 1 planning; replaces "first workers in about a day" |
| 2026-12-07 | Founding brood in one pile at the far end of the chamber; nanitics get their own smaller sprite, pale at first | Owner, from `docs/design/phase-3-block-1.html` screenshots |
| 2026-12-07 | First clutch 8 eggs, 2 eaten, 6 nanitics; second batch of 4 eggs from colony day 34 | Planner, phase 3 block 1 (research item 8) |
| 2026-12-07 | Pupae in cocoons with a dark meconium end; callows darken over 3 colony days in 4 colour steps | Planner, phase 3 block 1 |
| 2026-12-07 | Brood colours dim with the ground light; ants do not | Planner, phase 3 block 1 |
| 2026-12-07 | `FEED_COST_D = 0.005`, not the planned 0.02: at 0.02 the 6 larvae need 1.44 of reserve and the colony starves before any nanitic; 0.005 leaves about 0.5 after the first brood and lets the second batch be laid. Provisional, owner to confirm | Build of phase 3 block 1 |
| 2026-12-07 | Nanitics stay below the plug of their own column, not below `nest.plug_below` (the plug follows the ground, so shaft cells under a shallow plug column are above it) | Build of phase 3 block 1 |
| 2026-12-07 | The claustral test shrinks her rests and visits with the 20 s colony day; at `--brood-speed 50` she cannot keep up (eats 1 egg, raises more nanitics), which is fine for screenshots only | Build of phase 3 block 1 |
| 2026-12-07 | Brood positions mirror for a nest built to the left, the sprites do not (the cocoon's dark end then faces the shaft) | Build of phase 3 block 1 |
| 2026-12-07 | The renderer caches the pile layout on `colony.brood_rev` (not saved) and rebuilds the blits when the light level changes | Build of phase 3 block 1 |
| 2026-12-07 | Test workers keep `age = 0`; only nanitics age | Build of phase 3 block 1 |
| 2026-12-07 | Food stopgap until phase 4: foragers wander the surface near the entrance and find food by chance (capped daily supply), then carry it home to a colony food number | Owner, phase 3 block 2 planning |
| 2026-12-07 | Most foragers come home with a full crop (nothing drawn); about 1 in 4 carries a 3x3 prey bit in rust `#8a3b22`, placed like the spoil pellet | Owner, from `.screenshots/phase-3-block-2/prey-bit.png` |
| 2026-12-07 | Nanitics start opening the plug when the first one is 1 colony day old; the soil is pushed out beside the entrance | Owner, phase 3 block 2 planning |
| 2026-12-07 | Busier surface ideas parked on the roadmap: aphids and honeydew, other small creatures, moving plants and debris | Owner, phase 3 block 2 planning |
| 2026-12-07 | Roles by the response-threshold rule (research item 1) with age bands; `decide()` returns the colony's stimuli; test workers keep their phase 2 walk | Planner, phase 3 block 2 |
| 2026-12-07 | Brood laid while the nest is sealed becomes nanitics; brood laid after opening becomes full-size workers | Planner, phase 3 block 2 |
| 2026-12-07 | Diggers stand on cells below the plug cell under a nav key of their own (`plug_face`), so a field the queen built for the same cell is never reused | Build of phase 3 block 2 |
| 2026-12-07 | The `dig` stimulus is the plug's solid share while the queen is `sealed` or `colony` and an old enough worker exists, so diggers finish the plug after opening; it is 0 once the plug is open | Build of phase 3 block 2 |
| 2026-12-07 | A digger that finds no plug cell re-picks at once; if the draw is `dig` again it idles, so one tick never loops | Build of phase 3 block 2 |
| 2026-12-07 | Nurse feeding is counted in `brood.step` for every worker in the `nurse` role (walking to or standing at the pile), not only while standing there | Build of phase 3 block 2 |
| 2026-12-07 | A forager past `FORAGE_RANGE` flips its heading and walks the `out` field back inside the range (the random walk alone overshot by up to 7 cells) | Build of phase 3 block 2 |
| 2026-12-07 | Foragers start searching once above ground and outside `nest.keep`; the find chance per tick is `FIND_P * dt` | Build of phase 3 block 2 |
| 2026-12-07 | All born workers age (bands need it); only nanitics change colour | Build of phase 3 block 2 |
| 2026-12-07 | Food runs short at `--brood-speed 50` (seed 42: food 0.00 with 26 larvae at 6,000 sim s); left for block 5 tuning | Build of phase 3 block 2 |
| 2026-12-07 | Dead workers drawn on the back with legs up in the ant colours (A), drying to a dusty grey (C) after a few colony days | Owner, from `.screenshots/phase-3-block-3/demo.png` |
| 2026-12-07 | Midden: no fixed site; carriers drop refuse outside where they choose, more readily near refuse already there; while sealed, at the shaft end of the chamber floor | Owner ("the ants can decide"), phase 3 block 3 planning |
| 2026-12-07 | Worker lifespan 90 to 150 colony days (about 22 to 36 real hours), nanitics half | Owner, phase 3 block 3 planning |
| 2026-12-07 | Refuse: bodies, empty cocoon cases, prey husks | Owner, phase 3 block 3 planning |
| 2026-12-07 | Hunger per worker (8 days to starve, eats in the chamber at 0.3); hungry ants lean to forage; `clean` role preferred second by middle-aged ants; dropped refuse decays and is capped at 60 | Planner, phase 3 block 3 |
| 2026-12-07 | `fall()` lives in `nest.py` and `refuse_inside`/`on_midden` in `roles.py` (no import cycle with `workers.py`); only refuse above ground decays or counts to the cap, so refuse waiting at the sealed chamber's corner keeps | Build, phase 3 block 3 |
| 2026-12-07 | Test helper `fast()` (20 s days) sets `STARVE_D` to 350 so hunger keeps its real-pace ratio to task times; hunger tests set 8 and, for the fed-colony check, 200 s days. Long forager, husk and midden tests make workers live forever | Build, phase 3 block 3 |
| 2026-12-07 | `refuse_acc` (the decay step timer) is saved, read with `.get`, so a restored colony decays on the same ticks | Build, phase 3 block 3 |
| 2026-12-07 | A carried case or husk draws at `pellet_pos`; a carried body via `carry_pos` (E, W as the demo; N, S above or below the head on walls) | Build, phase 3 block 3 |
| 2026-12-07 | A worker carrying spoil that dies inside loses the grain when no air cell is beside it (`spawn_grain` needs air) | Build, phase 3 block 3 |
| 2026-12-07 | New chamber sites mixed: each time the colony needs room it picks a valid site at random from chain, branch and beside candidates, random size 18 to 28 by 4 to 6 and slant; 3 solid cells between chambers | Owner ("Can they choose? I don't want things to always look the same"), phase 3 block 4 planning, from `.screenshots/phase-3-block-4/demo-mixed.png` |
| 2026-12-07 | Brood sorted by stage: pupae carried to the nearest finished new chamber with room (12 per pile), eggs and larvae stay with the queen | Owner, phase 3 block 4 planning |
| 2026-12-07 | Resting and eating workers spread over all finished chambers; food still delivered to the founding chamber | Owner, phase 3 block 4 planning |
| 2026-12-07 | Room need 6 cells per worker, 2 per brood item, 20 for the queen; plan at 0.8 of the room; at most 8 new chambers; nav reach 160, 24 fields kept | Planner, phase 3 block 4 |
| 2026-12-07 | A site's cells are its tunnel then its chamber; `room_cells` counts the open cells of the founding chamber plus all cells of finished rooms, tunnels included; a site also keeps `tunnel` (its tunnel cell count) so work and the gap check can tell them apart | Build, phase 3 block 4 |
| 2026-12-07 | `beside` chambers sit 0 to 2 rows below the parent's floor (`ROOM_BESIDE_DROP`); the prototype's 0 to 4 could leave the level tunnel and the chamber touching only at a corner | Build, phase 3 block 4 |
| 2026-12-07 | The gap check skips open cells within `ROOM_GAP + TUNNEL_W` of the tunnel's first row (first column for `beside`) | Build, phase 3 block 4 |
| 2026-12-07 | A branch site's path is the parent's path minus its width plus tunnel rows plus the new width (it leaves from the near end) | Build, phase 3 block 4 |
| 2026-12-07 | Diggers at a planned face use tasks `face`, `cut`, `carry`; a digger with nothing to dig goes home and rests, then `done` (re-pick only through `pick_role`) | Build, phase 3 block 4 |
| 2026-12-07 | A room is marked done in `Colony.room_check` (every 30 s), so `room_work` can read 0 for up to 30 s before `rooms` counts it | Build, phase 3 block 4 |
| 2026-12-07 | Pupae on the way to a room count toward that room's `PILE_CAP` | Build, phase 3 block 4 |
| 2026-12-07 | Any task `home` (and `eat`) picks the resting room at random through `go_home` / `pick_room`; forage deliveries still go to the founding chamber first | Build, phase 3 block 4 |
| 2026-12-07 | `tests/test_nursing.py` allows the `clean` role (added in block 3; the test's list was stale and failed once timings changed) | Build, phase 3 block 4 |
| 2026-12-07 | Draw timing this block: one tick plus a forced rebuild and draw, 100 frames, quartiles; start and now measured twice each in one session because the Pi's noise is about 10 percent | Build, phase 3 block 4 |
| 2026-12-07 | A forager carrying food walks to the founding chamber (not its picked room) until it delivers, then on to its room | Fix, phase 3 block 4 round 1 |
| 2026-12-07 | Queen lives 1 to 2 colony years (`QUEEN_LIFE_D` 365 to 730) for now; raise it later when more is going on | Owner, phase 3 block 5 planning |
| 2026-12-07 | When the colony ends: the simulation stops and a centred card (layout A) shows the run's numbers for about 1 hour, then a new world; each colony's numbers go to `colonies.jsonl` (last 100) | Owner, from `.screenshots/phase-3-block-5/demo-a.png` |
| 2026-12-07 | Colony size stays about 80 workers; a wider scrolling world, an action camera and touch to move the camera are parked for later | Owner, phase 3 block 5 planning |
| 2026-12-07 | Phase 3 split: queen death and colony end in block 5, levelling off without hard caps and a lifecycle check in block 6. At the real pace seed 42 reached day 150 with 39 workers, food at its cap and no hunger deaths (346 s headless); starvation was a `--brood-speed` artefact | Planner, phase 3 block 5 |
| 2026-12-07 | End card cause line for the alone rule reads "The queen died alone after ..." (plan named no wording); the countdown says "1 minute" at one; queen life shows 1 decimal as in the demo | Build, phase 3 block 5 |
| 2026-12-07 | An old save's queen has `life_d` 0.0 (the Ant default), so a falsy `life_d` counts as missing: she gets the middle of `QUEEN_LIFE_D`, age from `sealed_t`; a missing `peak` is the born workers at load | Build, phase 3 block 5 |
| 2026-12-07 | A pile that still overflows at the floor's full width keeps that width; a 5-row room with 12 pupae then reaches its own top row (inside the chamber, not one row below it) | Build, phase 3 block 5 |
| 2026-12-07 | `brood.step` treats the nest as open when `nest.opened` or the queen is in `colony` phase (test stand-ins have no nest) | Build, phase 3 block 5 |
| 2026-12-07 | The queen's alone days count whenever no born worker is left in the open nest, whatever her reserve (it has no running cost and stalls above `FEED_MIN_RESERVE`); `ended()` ignores eggs and larvae once the queen is dead and no born worker is left (nobody feeds them), but waits for pupae, which eclose alone | Fix, phase 3 block 5 round 1 |
| 2026-12-07 | End card changed to layout B, a banner across the top (no dimming, countdown at the right of the title, stats in three columns); the cause line says how long the colony ran on screen | Owner, after seeing both layouts |
| 2026-12-07 | Block 6: deaths from each individual's own state, not colony rules: larvae have their own hunger and starve unfed (nurses eat them, some food back); eggs and pupae need care and die untended; the queen's reserve has a daily cost and she starves at zero (replaces the alone rule); the colony ends when nothing is alive. Deaths and failures are chances that rise with neglect, not fixed cut-offs | Owner ("add probabilities too") |
| 2026-12-07 | Phase 3 split again: block 6 brings deaths from each individual's state with chances (larval hunger 6 days, food back 0.004 from a starved larva, egg and pupa neglect 4 days, queen upkeep 0.002 a day, worker starvation from hunger 0.7); block 7 levels off without hard caps and adds the lifecycle check on CI | Planner, phase 3 block 6 |
| 2026-12-07 | A grown larva (fed 1, waiting to pupate) is still fed to keep its hunger down, at a share of the feeding cost equal to the hunger it loses (a growing larva pays the full cost); the queen and nurses feed in one order, hungriest then oldest | Build, phase 3 block 6 |
| 2026-12-07 | Eggs and pupae count as cared for while the queen is alive in any phase after her flight or any born worker lives (not only nurses); a starved larva gives food back to `colony.food` only in an open nest with a born worker, else to a living queen's reserve, both capped | Build, phase 3 block 6 |
| 2026-12-07 | Tests: the `fast` helper (20 s days) scales `QUEEN_UPKEEP_D` by 20/864, as it scales `STARVE_D`, because digging runs in sim seconds (about 180 colony days at that pace); without it the queen starved before the first nanitics. Upkeep tests set the real value back | Build, phase 3 block 6 |
| 2026-12-07 | The CI `lifecycle` job runs on `ubuntu-24.04-arm` in Bookworm like the soak, 180 minute limit, and keeps the stats file 14 days | Build, phase 3 block 6 |
| 2026-12-08 | Spoil mound wears down over time (highest point first; grains carry no age) from phase 3 block 7; phase 6 rain washes it down instead and the wear is removed. Refuse decay stays as it is (cases and husks 10 colony days, bodies 30, at most 60 outside) | Owner |
| 2026-12-08 | Grown colony about 60 workers, reached through food and nurses (meal cost 0.05, queen fed only above 0.2 food, 8 brood per nurse), no hard caps; `BROOD_MAX` and the `MAX_WORKERS` pupa drop go | Owner (size), planner (how), phase 3 block 7 |
| 2026-12-08 | Safety limit 120 workers plus brood stops laying, never drops anything; the lifecycle judge fails if reached | Owner, phase 3 block 7 |
| 2026-12-08 | Lifecycle check runs the whole life of seed 42 (6,000,000 ticks, about 690 colony days) and `tools/lifecycle.py` judges it | Owner, phase 3 block 7 |
| 2026-12-08 | Mound wear one grain every 120 sim s | Owner, phase 3 block 7 |
| 2026-12-08 | Larvae fed danger first (hunger 0.5 and up, hungriest), then oldest; worker hunger and queen upkeep count base days so `--brood-speed` does not shorten them | Planner, phase 3 block 7 |
| 2026-12-08 | Larvae outside danger: oldest first, ties to the most fed (not the hungriest), so the same larvae keep being fed instead of taking turns | Build, phase 3 block 7 |
| 2026-12-08 | Test pace: worker hunger and the queen's upkeep count `LIFE_DAY_BASE`, so `test_opening.fast` and the claustral and state helpers drop their `STARVE_D` and `QUEEN_UPKEEP_D` scaling (the base day gives the same pace); tests that want the real rate per 20 s day scale it explicitly (`* LIFE_DAY_BASE / LIFE_DAY_S`) | Build, phase 3 block 7 |
| 2026-12-08 | Only the queen's upkeep moved to the base day; her starvation chance per day and the worker death chance keep `LIFE_DAY_S` | Build, phase 3 block 7 |
| 2026-12-08 | Tests changed by the meal cost 0.05: `test_hunger` eat amounts follow `MEAL_FOOD`; `test_starve_without_food` clears finds being carried; `test_forage` checks only food carries (new workers now clean); `test_nurse_cap_oldest_first` checks the others are fed once in danger | Build, phase 3 block 7 |
| 2026-12-08 | The `test_nursing` pin is gone; it passes on seeds 1 and 2 without it | Build, phase 3 block 7 |
| 2026-12-08 | Mound wear: the top cell is the first non-air cell of a column above `nest.ground`; `surface[x]` moves to the next solid cell; a timer more than one period behind drops the extra periods | Build, phase 3 block 7 |
| 2026-12-08 | Lifecycle judge: window rows are colony 1 rows from day 250 while the queen lives; the halves differ relative to the larger mean; it reads rotated parts (`stats.N.jsonl`) before `stats.jsonl`, since 6,000,000 ticks write about 16 MB | Build, phase 3 block 7 |
| 2026-12-08 | Feeding-order test at the colony's own limit: 1 nurse raises 8 larvae with none starving; with 30 larvae at least 1 pupates (the plan's 4 of 30 is out of reach at 4 larvae per nurse); `NURSE_LARVAE` stays 4 | Owner, phase 3 block 7 build question |
| 2026-12-08 | Action camera next after phase 3: always on with an auto director; swipe pans, pinch zooms (whole steps 1x to 4x), double tap back to auto, back to auto after 30 s without a touch | Owner |
| 2026-12-08 | Gestures: tap on release at most 0.35 s and 12 px; double tap within 0.40 s and 40 px of the first (the first still a tap, a third starts a new pair); drag once past 12 px (first drag carries the whole move); pinch only in pinch mode (distance ratio and midpoint, midpoint move also a drag); release after a drag or pinch | Plan, phase 4 block 1 |
| 2026-12-08 | Gesture mode `fallback` by default until the touch probe shows two fingers; `touch.gestures` switches to `pinch` (provisional, overnight) | Plan, phase 4 block 1 |
| 2026-12-08 | Manual badge option B: a pill at the top right, 12 px in, zoom step in accent then "manual", font 20, panel at alpha 215; hidden under the end card (provisional, overnight) | Plan, phase 4 block 1 |
| 2026-12-08 | Camera numbers: zoom 1 to 4 whole steps, back to auto after 30 s without a touch, ease time constant 0.5 s, one zoom step per 0.3 s while easing back, pinch step 1.4; view `ceil(800/z)` by `ceil(480/z)` | Plan, phase 4 block 1 |
| 2026-12-08 | The camera is not saved; a restart starts on auto | Plan, phase 4 block 1 |
| 2026-12-08 | `Renderer.draw(screen, view, badge)`: view is `(x, y, w, h, zoom)` or None; zoom 1 is drawn as None (today's path); the badge surface is cached per zoom step by the module | Build, phase 4 block 1 |
| 2026-12-08 | Runner wake check: a press start is `MOUSEBUTTONDOWN` button 1 or a `FINGERDOWN` while the recognizer knows no finger down; a wake cancels the recognizer so the synthesized mouse events of that press are dropped too | Build, phase 4 block 1 |
| 2026-12-08 | Camera touch count: a drag or pinch press counts once (until `release`); a double tap counts once | Build, phase 4 block 1 |
| 2026-12-08 | Director events: kind, place in cells, sim time and an optional ant; same kind merged by ant or within 24 cells on both axes; at most 24, the weakest dropped; in memory only, never saved (a resumed colony starts with none and a wide shot) | Plan, phase 4 block 2 |
| 2026-12-08 | Event kinds (weight, decay s, zoom): arrive 10/120/2, lay 4/60/3, hatch 6/90/3, prey 7/60/2, dig 2/60/3, refuse 3/60/2, end 100/3600/1; plug digging and sealing emit nothing | Plan, phase 4 block 2 |
| 2026-12-08 | Director rules: close-ups held at least 20 s; a wide shot (zoom 1, whole farm) for at least 30 s after every 3 close-ups or when no event scores 1.0; a kind shot in the last 300 s scores a quarter; `end` and `arrive` cut in at once; a followed ant recentres the shot only when it leaves the middle half of the view; a dead ant leaves the shot on its last place. Pacing provisional (overnight) | Plan, phase 4 block 2 |
| 2026-12-08 | The director steps every 0.5 sim s inside the module's `update` (sim time), also during the end card, so headless runs and tests drive it; the camera eases to its target only in auto | Plan, phase 4 block 2 |
| 2026-12-08 | The director takes (removes) the event it films, so the `end` event is gone from the list once the end shot starts; tests check the director's kind for it | Build, phase 4 block 2 |
| 2026-12-08 | Worker face digs did not happen in the hook test's hour of seed 1, so that hook is tested on a hand-set ant with task `cut` (`tests/test_event_hooks.py`); the hour test keeps the bar of 3 close-up kinds with seed 1 | Build, phase 4 block 2 |
| 2026-12-08 | Camera ease test uses target (2, 300, 180): with the zoom stepping first, a target at the frame corner is still under a pixel off at 3 s | Build, phase 4 block 2 |
| 2026-12-08 | Edge layer: the ground drawn at 2 px per cell; each cell's four quarters take their open or solid state from a 3x3 blur of the open mask sampled bilinearly (9/16, 3/16, 3/16, 1/16) at the quarter centres, threshold 0.5; a flipped quarter takes material and shade from the first neighbour (own-side horizontal, vertical, diagonal, then the other five) whose open state matches | Plan, phase 4 block 3 |
| 2026-12-08 | Edge guard: four flipped quarters draw the cell square; three (a convex corner cell, which a 3x3 blur always gives) flip only the outer corner quarter, opposite the one that stayed. The plain "more than two: square" rule left every convex corner square | Build, phase 4 block 3 |
| 2026-12-08 | Wall line (option D, provisional overnight): open `TUNNEL` quarters 4-next to a solid quarter become `LINE`, colour `tunnel_edge`, dimmed with the light; never on the `AIR` side. `EDGE_LINE = False` gives option C | Plan, phase 4 block 3 |
| 2026-12-08 | Edge tiles of 16 cells, 3 cells of context; a changed cell dirties tiles within 3 cells (the plan said 2: the guard of a cell 2 away reads quarters that changed, and the wall line reads one more ring), checked by the incremental equals full test. More than `EDGE_FULL` (60) tiles at once: one full build. A light change only recolours the cached layer | Build, phase 4 block 3 |
| 2026-12-08 | Timing on the Pi, 100 runs, quartiles, same session, seed 42 at noon: one frame after one dug cell 1.78 / 1.85 / 2.01 ms before, 5.80 / 8.66 / 9.16 ms after (edge tiles about 6.2 ms of it, after padding each array once; 17 ms before that cut); full rebuild 6.7 / 6.9 / 7.0 ms before, 108 / 110 / 112 ms after. Over the plan's 1 ms margin: kept, the device check (CPU at 1x and 4x, `edge_ms`) decides | Build, phase 4 block 3 |
| 2026-12-08 | Baseline for phase 5 block 1 (seed 42, real pace, colony day 60, before surface food): peak workers 6, workers 6, food 0.40, finds 43, deaths_hunger 0, nav_ms 1280.5 | Build, phase 5 block 1 |
| 2026-12-08 | Food spawning waits until a nest exists (its entrance is the centre); the queen's landing x was not used. Items still spawn and spoil before the nest opens | Build, phase 5 block 1 |
| 2026-12-08 | `food.lift` runs inside `Colony.lift`: an item in a cell turned solid moves up, then any item over an open cell falls to rest. A take bumps `colony.version` from the forager | Build, phase 5 block 1 |
| 2026-12-08 | Tests at the 20 s or 200 s test day scale `FOOD_EVERY_S` (and `FOOD_LIFE_D` in the fed test) to that pace, as the old supply scaled with `LIFE_DAY_S`; forage tests spawn every 2 to 20 s. `test_husk_per_prey` keeps husks from decaying and counts carried ones (more prey now reach the midden). `test_stats` gained the four keys `born`, `workers`, `worn`, `laying_ok` it was already failing on | Build, phase 5 block 1 |
| 2026-12-08 | Tuning run after surface food (seed 42, colony day 60), try 1, no values changed: peak workers 6 (baseline 6), workers 6, food 0.75 (0.40), finds 66 (43), deaths_hunger 0 (0), nav_ms 1526.4 (1280.5). Spoiled share 126 / 144 = 0.88: above 0.5, foragers rarely reach most items; for block 2 (trails) | Build, phase 5 block 1 |
| 2026-12-09 | Trail spread and keep are masked to walkable cells above ground (rows under `world.surface[x]`), not only walkable cells in the band: spread otherwise leaks trail into the entrance shaft and tunnels in the band | Build, phase 5 block 2 |
| 2026-12-09 | A follower with no trail cell ahead (turns of 90 degrees or less) but trail under it turns round in place (the dead-end turn) and tries again; with none under it either it is lost (back to `search`, `trail_wait` 30 s). A follower that leaves `FORAGE_RANGE` goes back to `search` with no wait | Build, phase 5 block 2 |
| 2026-12-09 | Laying covers the Bresenham line from the cell before the update's walk to the cell after it, the start cell left out (laid the update before); the cell where the load was taken gets trail only through spread | Build, phase 5 block 2 |
| 2026-12-09 | Steps 2 and 3 went in one commit (both edit the same forage branch). Trail tests reset the fixture's grid and counters, since the opening run already lays and follows | Build, phase 5 block 2 |
| 2026-12-09 | Tuning run with trails (seed 42, colony day 60, 518400 ticks), try 1, no values changed: peak workers 6 (block 1: 6), workers 6, food 0.61 (0.75), finds 61 (66), deaths_hunger 0 (0), spoiled share 124 / 140 = 0.89 (0.88, not lower: written down, not chased), trail_follows 6, trail_ignores 24, trail_ms 2061.1 (34 ms per colony day, under 50), nav_ms 1609.4 (1526.4). Trails first exceed 20 cells near day 55 (sim 47820 s); most of the run has no trail | Build, phase 5 block 2 |
| 2026-12-09 | Replaces the "with no wait" part of the row above: a follower that leaves `FORAGE_RANGE` is lost like any other (back to `search`, `trail_wait` = `PHER_RECHECK_S`). The trail band and above-ground mask rebuild when `World.surface_rev` changes (mound settle, wear); cells left outside a smaller band are zeroed | Build, phase 5 block 3 |
| 2026-12-09 | Store heap: pellet widths 4 px (seed) and 3 px (drop), rows sit 2 px higher each; a row stops at the first pellet that would pass the floor's far edge and rows above the chamber top are dropped, so a narrow floor shows fewer pellets. The heap redraws when `store_count(food)` changes, with no ant moving | Build, phase 5 block 3 |
| 2026-12-09 | Tap to drop: the keep moves a tap to the nearer outside column (ties to the left); the gap rule counts every item, dropped or spawned; the end card cancels a pending tap at drop time; a double tap clears the pending tap before the camera sees it | Build, phase 5 block 3 |
| 2026-12-09 | Steps 3, 4 and 5 went in one commit (same files: colony, state, module, food, workers, config). `test_state` round trip now also leaves out `trail_ms` (a timing, like `nav_ms`): with the range fix trails appear in that run | Build, phase 5 block 3 |
| 2026-12-09 | Meals test: 3 and 6 idle workers, hunger staggered from `EAT_AT`, store held full, 8 colony days: food used per day in proportion within 1.6 to 2.4 (passes; no retuning) | Build, phase 5 block 3 |
| 2026-12-09 | Tuning run (seed 42, colony day 60, 518400 ticks), block 3: peak 6 (block 2: 6), workers 6, deaths_hunger 0 (0), food min 0.0 max 0.68 last 0.61 (0.61), food rose in 37 records and fell in 28, never below 0; finds 61 (61), food_in 1.22, food_used 0.607, food_over 0.0 (in minus used 0.613 = last food), spoiled share 124 / 140 = 0.89, trail_follows 6, trail_ignores 24, max trail_cells 78, trail_ms 1982.0, nav_ms 1587.9 | Build, phase 5 block 3 |
| 2026-12-09 | Autostart: systemd user service started by an XDG autostart entry (A) over `lwrespawn` (B) or a system service with autologin (C). Provisional (overnight) | Plan, phase 6 block 1 |
| 2026-12-09 | Restart always, 10 s apart, never give up; Esc exits and is restarted too. Provisional (overnight) | Plan, phase 6 block 1 |
| 2026-12-09 | Memory cap `MemoryMax=400M` (3x the largest RSS seen). Provisional (overnight) | Plan, phase 6 block 1 |
| 2026-12-09 | Log: `farm.log` in the data folder, 1 MB, 2 older files; stdout to the volatile journal. Provisional (overnight) | Plan, phase 6 block 1 |
| 2026-12-09 | A SystemExit not caused by SIGTERM logs `stop exit`; the clean stop line is written at the end of the try, before the final save in `finally`. `tools/stats.py` lists no columns, unchanged | Build, phase 6 block 1 |
| 2026-12-09 | The `farm` logger is cleared before and after every test by an autouse fixture in `tests/conftest.py` | Fix, phase 6 block 1 round 1 |
| 2026-12-09 | Health limits: memory slope at most 4 MB a day per run of 12 h or more (first hour left out), peak footprint 300 MB, objects 1000 a day, CPU median 25 and p95 50, median fps 13, no gap over 10 min, no crash, no unclean start. Provisional (overnight) | Plan, phase 6 block 2 |
| 2026-12-09 | Memory footprint is `rss_mb + swap_mb` (new `swap_mb` stat). Provisional (overnight) | Plan, phase 6 block 2 |
| 2026-12-09 | A new `tools/health.py`, not an extension of `tools/soak.py`. Provisional (overnight) | Plan, phase 6 block 2 |
| 2026-12-09 | Health: a start after a crash counts as neither clean nor unclean (the crash check covers it); steps 2 and 3 committed together since `main` uses both | Build, phase 6 block 2 |
| 2026-12-09 | Simulated weather model and numbers as in the plan step 1 (start, next-state weights, durations, strengths, looks, 10 min easing, 20 min build-up, wet in 30 min, dry in 3 h). Provisional (overnight) | Build, phase 7 block 1 |
| 2026-12-09 | Looks: rain drops A, wet soil A (grass, topsoil, spoil up to 30 percent darker). Provisional (overnight) | Build, phase 7 block 1 |
| 2026-12-09 | Weather runs on the sky clock, deterministic from world seed and local date, not saved; a new world keeps the Weather object | Build, phase 7 block 1 |
| 2026-12-09 | Rain drops do not rebuild the scene: they set the ants path (compose plus sprites) each frame; the drop list is fixed at 90 | Build, phase 7 block 1 |
| 2026-12-09 | Renderer takes an injectable `mono` for the rain; `set_light` renamed `set_tone(light, wet)` | Build, phase 7 block 1 |
