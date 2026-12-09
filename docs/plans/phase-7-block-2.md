# Phase 7 block 2: ants in rain, weather events for the director

Phase 7 (weather) in four blocks:
- Block 1 (done, reviewed): simulated weather in the sky, rain drops, wet soil, `--weather`.
- Block 2 (this plan): ants shelter in rain (foraging and dumping pause, ants outside go home), a few plug the entrance in a storm and reopen it after; director events for rain starting, a storm, strong wind and plugging.
- Block 3: rain washes the spoil mound down; the phase 3 mound wear (`Colony.wear_step`, `SPOIL_WEAR_S`) is removed.
- Block 4: real local weather from Open-Meteo, mapped onto the same states; offline falls back to the simulated weather.

## Why

- Goal: the colony visibly changes behaviour in rain (roadmap phase 7 "Done when"), and the camera goes to the surface or the entrance when the weather changes (owner, 2026-12-08).
- Evidence: block 1 gives `Weather.state`, `strength`, `rain`, `wind` every frame but nothing in the colony reads them. The plug machinery exists: `nest.plug` cells, `next_plug` and `push_out` reopen a plug from below, `plug_open_column` tells open from closed, `Colony.lift` clears cells that become solid. The director takes any kind listed in `CAM_EVENTS`.
- Alternative: make rain a stimulus in the role rule (`roles.decide`). Roles are re-picked only every `ROLE_CHECK_S`, so ants would stay outside for minutes after rain starts; a colony-level shelter flag acts at once and stays out of the role tuning.
- Risk: weather runs on the sky clock, the colony on sim time. In fast-forward (`--speed 1000`, soak, lifecycle runs) one real hour of rain is 1000 sim hours, and `--weather rain` holds rain forever: ants kept in that long starve. Bounded by `SHELTER_MAX_S` (one shelter lasts at most 1.5 sim hours, the longest simulated shower) and by hunger (a hungry colony with an empty store goes out anyway). Second risk: ants locked outside by the plug; the plug is placed only when no worker is above ground or carrying a pupa through the shaft.
- How we will know: unit tests on shelter start and end, recall of ants outside, the cap and hunger bravery, plugging only with everyone inside, unplugging after the hold, no dig of the rain plug during rain, the events; a save round trip in rain; screenshots of the plugged entrance in `--weather rain`.

## Done when

- While it rains (`rain >= SHELTER_RAIN`) and the nest is open, no worker starts foraging or carrying refuse out; foragers and cleaners above ground go home (food carriers keep their load, refuse is dropped where the ant is). Shelter ends when rain falls below `SHELTER_END_RAIN`, after `SHELTER_MAX_S` sim s, or when the store is empty and a worker is hungry.
- In a storm (rain strength `>= STORM_AT`, eased rain `>= PLUG_RAIN`) up to `PLUG_ANTS` workers fill the top plug cell of every shaft column with soil once every worker is inside; the entrance is closed (`plug_open_column` False). `PLUG_HOLD_S` sim s after the shelter ends they dig it open again (grains pushed out beside the entrance as when the nest first opened). Nobody digs the rain plug while the shelter holds.
- Director events `rain`, `storm`, `wind`, `plug`, `unplug` are emitted and filmed.
- Stats records carry `shelter`, `plugged`, `plugs`, `shelters`. The save keeps the shelter and plug state (additive); a colony resumed in rain stays plugged.
- `python3 main.py --weather rain` on a colony with an open nest shows the plugged entrance; screenshot in `.screenshots/phase-7-block-2/`.
- Light checks pass (pyflakes, py_compile, the named tests).

## Steps

1. Shelter: config, colony state, weather input, pauses and recall (`modules/antfarm/config.py`, new `modules/antfarm/shelter.py`, `modules/antfarm/colony.py`, `modules/antfarm/workers.py`, new `tests/test_shelter.py`).
   - Config constants (with comments): `SHELTER_RAIN = 0.2` (eased rain at which the shelter starts; drops show from about here), `SHELTER_END_RAIN = 0.1` (ends below this; the gap stops flicker), `SHELTER_MAX_S = 5400.0` (sim s one shelter may last; fast-forward and `--weather rain` hold rain far longer than the colony can wait), `SHELTER_BRAVE_HUNGER = 0.7` (a worker this hungry with the store below one meal ends the shelter), `STORM_AT = 0.7` (rain strength from which rain is a storm), `PLUG_RAIN = 0.5` (eased rain at which a storm plug starts), `PLUG_ANTS = 2`, `PLUG_HOLD_S = 120.0` (sim s after the shelter ends before the plug is opened), `WIND_EVENT_AT = 0.8` (wind for a strong-wind event).
   - Colony fields (in `__init__`, `.get` defaults on restore in step 3): `wx = {"state": "clear", "strength": 0.0, "rain": 0.0, "wind": 0.0}` (the last weather seen, not saved), `shelter = False`, `shelter_t = 0.0` (sim s in this shelter), `brave = False` (the cap or hunger ended this shelter; cleared when rain falls below `SHELTER_END_RAIN`), `rain_plug = False`, `plug_hold = 0.0` (sim s left before unplugging), `plugs = 0`, `shelters = 0`.
   - `Colony.set_weather(state, strength, rain, wind)`: stores `wx`. Called by the module before every `update` (step 4); tests call it directly. A colony that never gets it behaves as today (clear).
   - `shelter.py`: `step(col, dt)` called from `Colony.update` after the workers loop (no pygame). Only when `col.nest` exists and is opened (a sealed nest is already closed). Rain below `SHELTER_END_RAIN` clears `brave`. Start: not `shelter`, not `brave`, rain `>= SHELTER_RAIN`: `shelter = True`, `shelter_t = 0`, `shelters += 1`, `recall(col)`. While on: `shelter_t += dt`; end when rain `< SHELTER_END_RAIN`, or `shelter_t >= SHELTER_MAX_S` (sets `brave`), or `hungry(col)` (sets `brave`): `shelter = False`, and when `rain_plug`, `plug_hold = PLUG_HOLD_S`. `hungry(col)`: `col.food < C.MEAL_FOOD` and any born worker with `hunger >= SHELTER_BRAVE_HUNGER`. Returns True when it changed anything drawn.
   - `recall(col)`: for each born worker (not `"test"`): forage tasks `out`, `search`, `trail` go home (`WK.go_home`); clean task `dump` above ground drops its refuse where it is (`_drop_refuse`, which goes home); clean task `out` still inside switches to `corner` (drop at the chamber corner, as while sealed). Food carriers on their way home are left alone.
   - Pauses in `workers.py`: `_start_forage` goes home while `col.shelter` or `col.rain_plug`; `_start_clean` goes home while `col.shelter`; in `_run_clean` "fetch", the task after picking up is `"out"` only when the nest is open and not `col.shelter`, else `"corner"`. `roles.decide`: forage stimulus 0 while `colony.shelter` (no new foragers drawn for nothing).
   - Tests: no shelter before the nest opens; rain 0.3 starts it, 0.15 keeps it, 0.05 ends it; ants searching above ground go home, a carrier keeps its seed, a dumper drops its refuse above ground; no ant starts `out` while sheltering (forage or clean); the cap ends it after `SHELTER_MAX_S` and it does not restart until rain falls below `SHELTER_END_RAIN` and rises again; an empty store with a worker at hunger 0.8 ends it; `shelters` counts starts.
   - Check: `python3 -m pytest -q tests/test_shelter.py tests/test_forage.py tests/test_refuse.py tests/test_roles.py`, pyflakes on `modules/antfarm tests/test_shelter.py`.

2. Plugging and unplugging (`modules/antfarm/shelter.py`, `modules/antfarm/workers.py`, `modules/antfarm/roles.py`, `modules/antfarm/nest.py`, `tests/test_shelter.py`).
   - `nest.plug_tops(nest)`: for each shaft column x0..x1 the plug cell with the smallest y (columns without plug cells skipped). These are the rain plug: one cell per column, the entrance row.
   - Storm: `col.shelter` and `wx["state"] == "rain"` and `wx["strength"] >= STORM_AT` and rain `>= PLUG_RAIN` and not `rain_plug` and no plug top is solid yet in every column (`plug_open_column`): recruit. Recruit: up to `PLUG_ANTS` born workers minus those already on `"plug"`, nearest to the entrance by cell distance, not carrying, not holding a pupa, task not `"eat"`; set `a.task = "plug"`, `a.target = None`. Recruiting is checked once a sim second (a small accumulator), not every tick.
   - `"plug"` task (`shelter.run_plug(a, dt, col)`), dispatched in `workers.update` before the role, like `"eat"`: pick the open plug top cell with the largest y (fill from the lowest top first, any order works; one row) not targeted by the other plugger; walk to a stand cell below it (`stand_cells(world, x, y, y + 1)` under nav key `("plug_fill", x, y)`), work `DIG_CELL_S` like digging (`a.timer`, frame 0, face the cell), then place soil only when `everyone_in(col)`: no born worker or queen above ground (`y < world.surface[x]`) and no worker standing in a plug top cell; else wait there. Place: `world.set_cell(x, y, W.SPOIL, shade)` with `shade = W.spoil_shade(W.TOPSOIL)`, `col.lift()`, `col.plugs += 1`, `col.version += 1`, `col.events.emit("plug", x, y, a)`. When no open top is left: `rain_plug = True` (when not already), the ant goes home (`go_home`), role kept.
   - A storm that ends before the plug is done: shelter off, pluggers go home at their next step; any placed cells count as the rain plug (`rain_plug = True` when at least one top was placed by a plugger this shelter) so they are reopened after the hold.
   - Unplug: when `rain_plug` and not `shelter`: `plug_hold -= dt`; at 0 recruit up to `PLUG_ANTS` as above with `a.task = "unplug"`. `"unplug"` task: target `next_plug(world, nest)` (deepest solid plug cell with an open side); dig it as `_run_dig` does for `"go"`/`"dig"` (share `_dig_at`; on finish `col.push_out(W.spoil_shade(old))`, `nest.dug` unchanged since these cells were dug before); first cell dug emits `"unplug"` at the entrance. When `plug_open_column` is True and no plug top is solid: `rain_plug = False`, the ants go home. A new shelter during the hold cancels the unplug (`plug_hold` kept at 0, tasks back home) and the plug stays.
   - `roles.decide`: the plug share dig stimulus is 0 while `colony.rain_plug` (rooms still dug), so the normal dig role never opens the rain plug early.
   - Pluggers and unpluggers do not lay trail and are skipped by `recall`.
   - Tests: a storm with all workers inside closes the entrance within a few hundred sim s and `plugs == SHAFT_W` columns with plug cells; a forager kept above ground (task forced each tick) stops the plug being placed; `roles.decide` gives dig 0 for the plug while `rain_plug`; after rain ends the plug is open again within `PLUG_HOLD_S` plus a few hundred sim s, the grains appear beside the entrance (`push_out`), and foragers go out after; light rain (strength 0.4) shelters without plugging; a worker standing in the top cell is lifted, never buried.
   - Check: `python3 -m pytest -q tests/test_shelter.py tests/test_opening.py tests/test_nest.py tests/test_roles.py`, pyflakes on `modules/antfarm`.

3. Director events and save (`modules/antfarm/config.py`, `modules/antfarm/shelter.py`, `modules/antfarm/state.py`, `tests/test_shelter.py`, `tests/test_events.py` or `tests/test_director.py` if they list kinds, `tests/test_resume.py`).
   - `CAM_EVENTS` gains: `"rain": (9.0, 120.0, 2)`, `"storm": (12.0, 180.0, 1)` (wide: the whole sky and farm), `"wind": (6.0, 90.0, 2)`, `"plug": (9.0, 120.0, 3)`, `"unplug": (6.0, 90.0, 3)`. `CAM_PREEMPT` gains `"storm"` (cut in at once; storms are rare).
   - Emitted in `shelter.step` on rising edges of `wx` (kept as `col.wx_prev` flags in memory, not saved): `rain` when the shelter starts (place: the entrance surface, `entrance_x(nest)`, `world.surface[x] - 1`; before a nest exists, the middle of the farm's surface); `storm` when rain is a storm and eased rain first reaches `PLUG_RAIN`; `wind` when wind first reaches `WIND_EVENT_AT` (place: the entrance surface, or the middle). Rain and wind events also fire before the nest opens (the camera goes to the surface; the colony does not react). `plug` per placed cell (with the ant, merged by ant), `unplug` once per reopening.
   - Save: `colony_to_dict` adds `shelter`, `shelter_t`, `brave`, `rain_plug`, `plug_hold`, `plugs`, `shelters`; `colony_from_dict` reads them with `.get` (False, 0.0, 0). Ant `task` may be `"plug"` or `"unplug"` (saved as today; a resumed `"plug"` ant with no weather goes on harmlessly: no storm means it finds the shelter off and goes home).
   - Tests: each kind is emitted once per edge and not every tick; `storm` preempts in the director; a save taken while `rain_plug` restores it and the plug is not dug by the dig role on the next ticks with rain set; an old save without the keys loads with shelter off.
   - Check: `python3 -m pytest -q tests/test_shelter.py tests/test_events.py tests/test_director.py tests/test_resume.py tests/test_state.py`, pyflakes on `modules/antfarm`.

4. Module wiring, stats and screenshots (`modules/antfarm/__init__.py`, `tests/test_modules.py`, `tests/test_telemetry.py` if it lists keys).
   - `AntFarm.update`: before `self.colony.update(dt)`, when `self.weather` is set: `self.colony.set_weather(w.state, w.strength, w.rain, w.wind)`. Also after `new_world`. The weather values move only when the sky refreshes (on draw); fine.
   - `Colony.stats` adds `shelter` (0/1), `plugged` (1 when `rain_plug`), `plugs`, `shelters`; `AntFarm.stats` lists them with `c.get(...)` defaults like the rest.
   - Tests: a module started with `weather_fixed="rain"` and a colony with an open nest (build as other module tests do, or set the nest open) reports `shelter == 1` after updates; with `weather_fixed="clear"` `shelter == 0`; stats carry the four keys.
   - Screenshots: find with a short headless script (or the stats of a run) the tick count at which a `--seed 42 --new-world --weather rain` run first has `plugged == 1`; then `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --ticks T --speed 1000 --at 2026-06-21T12:00 --weather rain --camera 3,PX,PY --screenshot .screenshots/phase-7-block-2/plugged.png` with PX, PY the entrance in frame pixels (cell times `SCALE`), and the same without `--camera` as `wide.png`. Read both: soil closes the shaft top, no ant above ground, drops and wet soil as in block 1. If the run reaches `SHELTER_MAX_S` first (fixed rain), pick T inside the first shelter.
   - Check: `python3 -m pytest -q tests/test_modules.py tests/test_shelter.py tests/test_telemetry.py tests/test_recorder.py`, pyflakes on `main.py modules runner`.

5. Docs (`docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/live-farm.md` if it lists stats).
   - Decisions rows: shelter rule and numbers (thresholds, cap, hunger bravery); plug one row per column, only with everyone inside, reopened after the hold by pluggers and not the dig role; event kinds and weights, `storm` preempts; save keys.
   - Owner to-do: device check "Phase 7 block 2": with `--weather rain` on the live farm (or at the next real shower in block 4), look at the entrance close and reopen; note if the camera visits the entrance.
   - Status: block built, light checks, screenshots; not run: full suite, soak (note: CI soak uses the real-clock weather, so a shower during the soak keeps ants in for up to `SHELTER_MAX_S`), device check.

## Data model

- Save (colony, additive, read with `.get`): `shelter` (bool), `shelter_t` (float sim s), `brave` (bool), `rain_plug` (bool), `plug_hold` (float sim s), `plugs` (int), `shelters` (int). Ant `task` may be `"plug"` or `"unplug"`. Save format stays 1; older saves load with shelter off.
- In memory only: `Colony.wx` (last weather seen), the edge flags for events, the recruit accumulator.
- Stats records gain `shelter`, `plugged` (0/1), `plugs`, `shelters` (counts since the colony began).
- World: plug cells become `SPOIL` with the topsoil spoil shade; they are dug back with the normal dig and their grains pushed out.

## Effects on other areas

- Runner: none.
- Performance: one pass over workers when the shelter starts or ends; recruiting once a sim second; plug fields are small nav fields (one per plug cell, at most `SHAFT_W`). No per-frame cost.
- Fast-forward runs (soak, lifecycle, tuning) see real-clock weather: a shower keeps ants in for at most `SHELTER_MAX_S` sim s. `--weather rain` runs shelter once for that long, then ants go out until the next start (never, under fixed rain).
- Food intake drops during rain; tuning numbers (deaths_hunger, peak) of earlier blocks were taken without rain. Not retuned here.
- Director: five new kinds; `storm` cuts in.
- Block 3 (mound wash) and block 4 (Open-Meteo) read `Colony.wx` and the same `set_weather` call.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (no em dashes, light checks only, commit plainly with no attribution, work on `dev`).
- Ground rules in `docs/roadmap.md` (light CPU, no memory growth, only changed cells redrawn).
- Existing patterns: `_dig_at` and `push_out` for unplugging, `stand_cells` with a min row for working from below, `Colony.lift` after a cell turns solid, `.get` defaults in `state.py`.

## Out of scope

- Rain washing the mound and removing wear (block 3).
- Open-Meteo and the live weather source (block 4).
- Wind changing ant behaviour (only an event).
- Retuning food or hunger numbers for rain.
- A demo: no new look (plug cells are spoil cells as dug today; drops and wet soil from block 1).

## Left out on purpose

- Rain as a role stimulus: roles change only every `ROLE_CHECK_S`; a colony flag acts at once.
- Plugging the whole `PLUG_ROWS` depth: one row per column closes the entrance and keeps the work to a few cells.
- Soil for the plug taken from the mound: block 3 changes the mound; the plug soil is taken as scraped from the shaft wall (not counted), like grains lost today.
- Weather on sim time for fast-forward runs: the cap bounds the harm; moving weather to sim time is block 1's choice.
- Saving the weather edge flags: a restart in rain may emit `rain` once more, which is harmless.

## Decisions

Provisional (overnight); see `docs/owner-review.md`, "Plan phase 7 block 2".
- Shelter numbers: starts at rain 0.2, ends below 0.1, at most 5400 sim s, ended by hunger 0.7 with the store under one meal. Provisional (overnight).
- Plug: in a storm (strength 0.7 or more, rain eased to 0.5), 2 workers fill one cell per shaft column once everyone is inside, reopened 120 sim s after the shelter ends. Provisional (overnight).
- Director: rain 9/120/2, storm 12/180/1 and cuts in, wind 6/90/2, plug 9/120/3, unplug 6/90/3. Provisional (overnight).
- No demo: no new look in this block.

## Next steps

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-7-block-2.md
```
```
pwsh scripts/run-block.ps1 -Phase "phase 7" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 7" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-7.log 2>&1 &
```
