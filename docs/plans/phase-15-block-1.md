# Phase 15 block 1: the flight day

## Why

- Goal (roadmap phase 15): one warm summer day the colony's winged queens and males leave, take off and mate in the air with males from elsewhere. This block builds the flight you see; the winged ants are not raised from brood yet and nothing changes in the colony's food or numbers.
- Evidence, look: approved by the owner (2026-12-26), `docs/design/phase-15-winged.gif`; sprites and wing beat are in `docs/design/phase-15-winged-sheet.py`. No new demo.
- Evidence, live save (73 workers, winter of year 2) and `tests/data/save-400x240.json.gz`: 4 grass blades of 170 to 260 px without aphids stand within 75 columns of the entrance on the live farm, 4 on the test save. A climb to the tip takes about 43 s at `CLIMB_SPEED`, so a queen takes off from part of the way up.
- Evidence, code: `col.warm` follows the real air temperature (20 C and up), so with live weather it would block every flight while it is winter outside. The colony's own summer is the warmth here; from the real sky only daylight and no rain count. `set_weather` gets `sun` with the clouds taken off, so daylight must be handed over by itself.
- Evidence, clock: a colony summer lasts 35.5 hours at speed 1. Its days 40 to 148 are 26 hours, so they always hold one whole real day.
- Alternative: raise the winged brood first. Rejected as the first block: it changes the balance and shows little; as with the spider, the look and movement come first, harmless.
- Risks: a winged ant in the shaft while the storm plug closes (step 1); drawing about 20 beating wings each frame (step 5 measures it).

## Goal

Once a colony year, on a dry, light day in colony summer, winged queens and males walk out of the nest, climb blades, take off, meet males that fly in from off screen, pair in the air and fly away.

## Done when

- A flight runs from the first winged ant to the last by itself within `FLIGHT_MAX_S` plus 180 sim s, at most once a colony year, also over a restart; tested.
- It starts only in colony summer from day `FLIGHT_FROM_D`, by day, dry, from `FLIGHT_MIN_WORKERS` workers, with no spider, prey, beetle or burrow; each condition tested alone.
- At least one queen pairs with a male from elsewhere in the test flight; every winged ant is gone at the end.
- Rain in the middle: no new ones come out, those in the air leave, the storm plug waits for those on foot, no one is shut in.
- `col.rng` is not drawn by the flight; workers, brood, food and deaths are untouched.
- Drawn as in the approved sheet: walking, up a blade, wings beating (up, level, down, level), male over queen while pairing.
- The camera shows the swarm and a pair.
- pyflakes clean, tests of each step pass, CI push run green. The perf run is recorded.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tests/<file>` (step 5 also `tools/perf.py`) and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **The flight's clock and the way out.** New `modules/antfarm/flight.py`, `tests/test_flight.py`; `config.py`, `colony.py`, `state.py`, `shelter.py`, `spider.py`, `bigprey.py`, `intruder.py`, `__init__.py`.
   - `Flyer(Ant)`, slots added: `sex` ("queen" or "male"), `own` (True: from this nest), `state`, `fx, fy` (frame px of its feet), `goal` (frame px point), `mate`, `air_t`, `wait`, `beat` (0 to 3, start of its wing beat), `side_x` (target column). `kind` is "gyne" or "male", never "queen" (that kind means the founding queen everywhere). `role` stays "test", but a flyer is never in `col.workers`. Build it with `col.flight_rng`.
   - `FL.init(col)` beside every `IN.init` (colony and state): `flyers` [], `flight` None, `flight_rng` = `random.Random(seed ^ FLIGHT_MIX)`, `flight_wait` from `FLIGHT_WAIT_S`, `flight_demo` False, counts `flights`, `mated`. Not saved. Saved: `flight_year` (0), the last colony year with a flight, read with `d.get("flight_year", 0)`; set when a flight starts, never by the demo.
   - `Flight` (slots): `t`, `queue` (own winged ants still to come: list of sexes, shuffled), `next_t`, `guests` (left to come), `guest_t`, `x` (entrance column), `stems`, `over`.
   - `set_weather(..., day=None)`: `col.day` = `day`, None counts as day. `_feed_weather` passes `daylight(self.sky.elev)`.
   - `FL.allowed(col)`: `FLIGHT_ON`, not ended, open nest, `seasons.at(t)` is summer with day >= `FLIGHT_FROM_D` and its year above `flight_year`, not `indoors`, no `rain_plug`, `wx["rain"]` 0, `day` >= `FLIGHT_DAY`, born workers >= `FLIGHT_MIN_WORKERS`, no spider, quarry, intruder or burrow. `flight_wait` runs down only while allowed; at 0 it starts. `SP.allowed`, `BP.allowed`, `IN.allowed` need `col.flight is None` (not in their demos).
   - `FL.step(col, dt)` after `IN.step` in `Colony.update`; returns True when a flyer on foot or on a stem changed (that bumps `version`; those in the air do not, step 4 draws them).
   - Out: every `FLIGHT_OUT_S` the next of `queue` appears on a floor cell of the finished room nearest by path that is not home, not the pantry and not growing, else the founding chamber. State "out": `seek` over `WK.out_field(col, side)` (side by its target column; these fields exist already for foragers) at `QUEEN_SPEED` or `WORKER_SPEED`. There: state "go", one column at a time along `surface - 1`, normal (0, -1), to `side_x`.
   - Targets: queens take the nearest stems (at most `FLIGHT_STEMS`) that `AP.shown`, have no aphid cluster, are at least `FLIGHT_STEM_MIN` px long, lie within `FLIGHT_NEAR` columns and not `in_keep`, in turn; without a stem, and for males, a column 6 to 30 cells past the keep on either side.
   - A flyer still in state out after `FLIGHT_LOST_S` is taken away.
   - `Colony.lift` also moves flyers on foot. `shelter.everyone_in` is False while a flyer is in state out, or on foot in a mouth, so the plug waits.
   - Tests: each condition alone; once a year and again the next year; a round trip and a save without `flight_year`; the way out on a hand-made nest; no stem near; the plug waits; `col.rng.getstate()` unchanged by `FL.step`.
2. **Up, off and in the air.** `flight.py`, `config.py`, `tests/test_flight.py`.
   - Queen at her stem: state "climb" (`perch`, `climb` in px at `CLIMB_SPEED`) to a height from `FLIGHT_PERCH`, at most 0.8 of the stem; she waits at the foot while another is lower than 30 px on it. Then "beat" for `FLIGHT_BEAT_S`, then "air". Males go to "beat" on the ground.
   - Air: `fx, fy` move towards `goal` at a speed from `FLIGHT_SPEED` px a sim s; a new goal in the swarm box when within 10 px: `FLIGHT_BOX` px to each side of the entrance and up from the surface, inside the frame. `x, y` are the clamped cell of `fx, fy` (camera), `dir` 0 or 4 by the way it flies.
   - Guests: from the first climb on, males with `own` False come in from both edges in turn, one every `FLIGHT_GUEST_S`, 20 px outside the frame, at a height inside the box.
   - Pairing: a queen in the air for `FLIGHT_COURT_S` takes the nearest free guest inside the box; his goal is her place. Within 8 px both are "mate" for `FLIGHT_MATE_S`: he sits at (+5 to her front, -7) px, she flies at half speed. Then `mated` + 1 and both "leave". Own males never pair with own queens.
   - Leave: goal past the nearer side edge and above the box, then out of the list. A queen in the air for `FLIGHT_QUEEN_S` without a mate leaves; males leave after `FLIGHT_MALE_S` or once no queen is left on foot, on a stem or in the air.
   - Rain above 0 or `indoors`: `queue` and `guests` empty, everyone in the air leaves at once, pairs part, those on a stem or on the grass take off now, those in the nest walk on and take off at the edge of the keep.
   - After `FLIGHT_MAX_S` the same. The flight is over when the queue, guests and flyers are empty.
   - Tests: a whole flight with `FL.step` alone at dt 0.1 and at dt 0.5 (both end in time, a pair forms, all go); one queen, no guests; rain at each state; a partner taken away mid pair leaves no dangling `mate`; nobody outside the frame for longer than the way in or out.
3. **Sprites.** `sprites.py`, `palette.py`, new `tests/test_flight_look.py`.
   - `MALE_FINE_TEXT` = `MALE_TEXT` of the sheet, its colours M, H, A, e into the species' palette as `"male"`.
   - `SpriteBank.flyer(kind, left, beat)`: `flyer()` of the sheet, body without the folded wings, two wings hinged at the thorax, beat 0 to 3. Built once per key and kept (16 surfaces); ants are not dimmed by light, so these are not either.
   - `sprite_for` for "gyne" and "male": `side_views` of `QUEEN_WINGED_FINE_TEXT` and `MALE_FINE_TEXT`; on the back wall the queen's and the worker's top view with the gaster painted as wing except its middle line. `climb_sprite` takes them from the same side views. The founding queen's branch (`winged`) is unchanged.
   - Tests: sizes, mirror, four beats differ, every normal and direction gives a sprite, the founding queen's sprites are the same as before.
4. **Drawing and camera.** `render.py`, `config.py`, `__init__.py`, `tests/test_flight_look.py`.
   - `_build_blits`: flyers in state out, go and climb go through the ants' loop (sorted after the workers, before the queen; no poses, no loads). `_on_stems` is True with a flyer on a stem.
   - `_flight_step(rect)` beside `_intruder_step`: flyers in beat, air, mate and leave within the view plus 40 px. Beat index `(int(mono * FLIGHT_BEAT_FPS) + beat) % 4`, a wobble of 3 px up and down in the air, stem sway added for one on a stem. True when the list of (sprite key, x, y) changed. Drawn right after `blit_list`; a mating male over his queen. No `_build_blits` and no `_compose_big` from it.
   - Camera: event `"swarm"` at the first climb, at the entrance column, 60 rows above the surface, without an ant; `"pair"` when a pair forms, with the queen as its ant. `_direct`: `a in col.flyers` is alive. `"swarm"` joins `CAM_PREEMPT`.
   - Tests: nothing worked out outside the view; the key changes with time and place; no `_build_blits` for one in the air; the founding queen and workers draw as before; both events reach the director and the pair is followed.
5. **Switch, numbers, docs, push.** `main.py`, `__init__.py`, `colony.py`, `tests/test_colony.py` (stats keys), `tools/perf.py`, README, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - `--flight` in `main.py`, `settings["flight"]`, `FL.demo(col)` in both places beside `IN.demo`: a flight at once, again 10 sim s after the last, needing only a living colony, an open nest, no rain and not `indoors`.
   - Stats, also in the module's list: `flights`, `flyers` (now), `mated`.
   - `tools/perf.py --flight`, as `--spider`. The block's one headless run: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather clear --flight --seconds 120 --json .screenshots/phase-15-block-1/perf.json`. Compare with phase 13 block 1 (tick 1.004 ms, draw1 4.2, draw2 4.668, CPU 13.2, RSS 159.3; that run had rain). More than 3 ms extra per draw at zoom 1: record it for the review, do not tune.
   - Screenshots into `.screenshots/phase-15-block-1/`: queens on blades, the swarm at zoom 2, a pair at zoom 3. Compare with the approved sheet.
   - Push `dev`, wait once for the CI push run. No lifecycle run: the balance does not change.
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/flight && python3 main.py --persist --flight --data-dir /tmp/flight`, after the first spring days, since nobody goes out in winter.

## Time budget

One headless run on the Pi, `tools/perf.py` with `--flight`, about 5 minutes, because the block changes drawing. No live-save check, no grow runs, no extra seeds.

## Data model

Save format 1, additive: `flight_year` (int) in the colony. Flyers, the flight, its timers and counts are not saved: a restart ends a flight, and the year counts as flown.

All numbers provisional (overnight):

| Group | Values |
| --- | --- |
| When | `FLIGHT_ON` True, `FLIGHT_FROM_D` 40, `FLIGHT_DAY` 0.8, `FLIGHT_MIN_WORKERS` 50, `FLIGHT_WAIT_S` (600, 5400), `FLIGHT_MIX` 0xF1E5 |
| Who | `FLIGHT_QUEENS` (5, 8), `FLIGHT_MALES` (10, 16), `FLIGHT_GUESTS` (12, 18) |
| Out | `FLIGHT_OUT_S` (4, 9), `FLIGHT_LOST_S` 240, `FLIGHT_STEMS` 3, `FLIGHT_STEM_MIN` 100 px, `FLIGHT_NEAR` 75 columns, `FLIGHT_PERCH` (50, 110) px, `FLIGHT_BEAT_S` (3, 6) |
| Air | `FLIGHT_SPEED` (24, 34) px a sim s, `FLIGHT_BOX` 160 px to each side and (60, 210) px up, `FLIGHT_GUEST_S` (2, 5), `FLIGHT_COURT_S` (15, 40), `FLIGHT_MATE_S` (8, 14), `FLIGHT_QUEEN_S` 150, `FLIGHT_MALE_S` (90, 180), `FLIGHT_MAX_S` 900, `FLIGHT_BEAT_FPS` 12 |
| Camera | `CAM_EVENTS["swarm"]` (11.0, 180.0, 2), `CAM_EVENTS["pair"]` (10.0, 60.0, 3) |

## Effects on other areas

- Threats and big prey do not start during a flight (at most about 18 minutes a colony year).
- The storm plug may close a little later when rain breaks into a flight.
- Runner and autostart: none, but `main.py` gets `--flight`.
- Performance: only during a flight and only in view.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. The flight draws from `col.flight_rng`, never from `col.rng`. Never remove from `col.flyers` while looping over it. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Raising winged brood (block 2), queens that come back (block 3), several laying queens (block 4).

## Left out on purpose

- Real air temperature as a condition: a farm in a cold month would never see a flight.
- Workers crowding round the entrance: it needs a new ant task; looked at in block 2.
- Spiders or birds catching winged ants: one thing at a time.
- Captions for winged ants: the follow picks workers only.
- Dead males on the ground: more refuse for the cleaners, a balance change.

## Decisions

Owner (2026-12-25, 2026-12-26): males come from off screen, no other colony on screen; one flight on a warm summer day; most new queens fly away; the look of the approved sheet.

Provisional (overnight), in `docs/owner-review.md`:

- The flight comes first; raising, coming back and laying are the next blocks.
- The day is set by colony summer plus real daylight and no rain, not by the real temperature.
- 5 to 8 queens, 10 to 16 males and 12 to 18 guests, once a year from 50 workers.
- A queen takes off 50 to 110 px up a blade, not from the tip.
- Our queens pair only with males from elsewhere.
- Build: a chosen male flies 1.5 times as fast as his own speed until he reaches her.

## Next blocks

- Block 2: winged brood. In spring some larvae grow into winged queens and males, they cost food and wait in the rooms until the flight; the flight takes these. Changes the balance: live-save check and CI lifecycle run.
- Block 3: a few mated queens glide down, pull off their wings and walk into the nest as extra queens; saved, fed and tended, not laying yet.
- Block 4: the extra queens lay, brood and tenders split between them, and the colony ends with its last queen. Live-save check and CI lifecycle run.

## Next steps

```
/clear
```
```
/model opus
```
```
/plan-next phase 15
```

Or in the terminal (plan, build, review and fixes):

```
pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-15-block-2.log 2>&1 &
```
