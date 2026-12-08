# Phase 4 block 2: the auto director

Roadmap: `docs/roadmap.md`, "Phase 4: Action camera and smoother look". Phase 4 is split in three blocks; block 1 (touch, camera, zoomed drawing) is built and reviewed; this is the second.

## Goal

Left alone, the camera behaves like a nature film. The simulation emits events with a place, a weight and a decay (the queen flying in, the queen laying, a pupa coming out, a forager bringing prey, digging at a chamber face, refuse carried out, the end card). A director picks a shot from them, holds it at least 20 s, eases to the next, follows a moving ant when the event has one, and returns to the whole farm now and then. In auto mode the camera eases toward the director's shot instead of the fixed whole view of block 1. Touch works as in block 1; when the camera goes back to auto it goes to the current shot.

## Done when

- `modules/antfarm/events.py` in tests: `emit` stores an event with kind, place, time and optional ant; a second event of the same kind within `CAM_MERGE_CELLS` (or with the same ant) refreshes the first instead of adding one; the list never holds more than `CAM_EVENTS_MAX`; `score` falls by `exp(-age / decay)`.
- Each hook emits its event in a test: `arrive` when the queen starts flying in, `lay` when the queen lays, `hatch` when a pupa comes out, `prey` when a forager picks up prey, `dig` when a cell is dug by a worker at a chamber face or by the queen while founding, `refuse` when a cleaner sets off out of the nest with refuse, `end` when the colony ends. A save restored with `state.restore` has an empty event list and runs.
- `modules/antfarm/director.py` in tests with synthetic events and sim times: a shot is held at least `CAM_HOLD_S`; `end` and `arrive` cut in at once; after `CAM_WIDE_EVERY` close-ups the next shot is wide (zoom 1, whole farm) for `CAM_WIDE_S`; with no event at or above `CAM_MIN_SCORE` the shot is wide; a kind shot within `CAM_REPEAT_S` scores `CAM_REPEAT_K` times less; a followed ant moving out of the middle half of the view recentres the target, inside it does not; a followed ant that dies leaves the shot on its last place.
- In auto mode the camera eases toward the director's target (zoom steps every `CAM_STEP_S`, centre by the block 1 ease); in manual mode the target is ignored; going back to auto goes to the current target (tests).
- A fast colony (the `test_opening.fast` pace, opened nest) run for 3600 sim s with the module's director shows at least 3 kinds of close-up and at least one wide shot (test).
- Stats carry `cam_kind` (current shot kind, or `wide`), `cam_shots` (shots started since the last record), `cam_events` (events held), also in headless `--ticks` runs.
- Light checks pass: `python3 -m pyflakes` and `python3 -m pytest -q` on the changed and new test files.

## Steps

### 1. The event list

Files: `modules/antfarm/events.py` (new), `modules/antfarm/config.py`, `tests/test_events.py` (new).

- Config (planner values, frame pixels where noted):
  - `CAM_EVENTS = {kind: (weight, decay_s, zoom)}`:
    `"arrive": (10.0, 120.0, 2)`, `"lay": (4.0, 60.0, 3)`, `"hatch": (6.0, 90.0, 3)`, `"prey": (7.0, 60.0, 2)`, `"dig": (2.0, 60.0, 3)`, `"refuse": (3.0, 60.0, 2)`, `"end": (100.0, 3600.0, 1)`.
    Later phases add kinds here (foraging trails, rain, alarms).
  - `CAM_EVENTS_MAX = 24`, `CAM_MERGE_CELLS = 24` (same kind this close in cells, on both axes, is one event).
  - `CAM_PREEMPT = ("end", "arrive")` (cut in without waiting for the hold).
- `class Events`: `t` (sim s, set by the colony each update; see step 2), `items` (list of dicts).
  - Event dict: `{"kind", "x", "y", "t", "ant"}`; x, y in cells; `ant` an Ant object or None (in memory only, never saved).
  - `emit(kind, x, y, ant=None)`: unknown kind is ignored. If an event of the same kind has the same ant (ant not None), or no ant and both within `CAM_MERGE_CELLS` on x and y, update its x, y and set its `t` to `self.t`. Otherwise append. If over `CAM_EVENTS_MAX`, drop the lowest score at `self.t`.
  - `score(ev, now) -> float`: `weight * exp(-(now - ev["t"]) / decay)`.
  - `take(ev)`: remove it (the director consumes the event it films).
  - `clear()`.
- Tests: emit and score; merge by place and by ant; two ants, two events; cap with the weakest dropped; unknown kind ignored.
- Check: `python3 -m pyflakes modules/antfarm/events.py tests/test_events.py && python3 -m pytest -q tests/test_events.py`.

### 2. The simulation emits events

Files: `modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/state.py`, `modules/antfarm/__init__.py` (the `end` event only), `tests/test_events.py` (or `tests/test_event_hooks.py`, new).

- `Colony.__init__`: `self.events = Events()`. `state.colony_from_dict`: `c.events = Events()` (a resumed colony starts with none; nothing saved). In `Colony.update`, right after `self.t += dt`: `self.events.t = self.start_t + self.t` (the same clock as the module's `sim_time`).
- Hooks (each one line; positions in cells):
  - `arrive`: `Queen._flying`, the first moving step after the delay (`self.t == 0.0` before it is advanced), when `col is not None`: `col.events.emit("arrive", self.lx, self.ly, self)` (the shot follows her from the place she will land).
  - `lay`: `Colony.update`, where `q.laid` is compared: if it grew, `emit("lay", q.x, q.y, q)`.
  - `hatch`: `Colony.hatch`, per worker made: `emit("hatch", x, y)` (several pupae in one pile merge into one event).
  - `prey`: `workers._run_forage`, where the ant picks up `"prey"`: `emit("prey", a.x, a.y, a)`.
  - `dig`: `workers._run_dig` when a face cell is cut (`old` not None, task `cut`) at the face cell, and `Queen._work` after `world.dig` while `self.phase == "digging"` at the dug cell. Plug cells are left out (a short, dull job).
  - `refuse`: `workers._run_clean` where the task becomes `"out"`: `emit("refuse", a.x, a.y, a)`.
  - `end`: `AntFarm.end_colony`: `self.colony.events.emit("end", C.GRID_W // 2, C.GRID_H // 2)`.
- Tests (use `test_opening.fast` and `opened_colony` from `tests/test_opening.py` for a grown colony; for single hooks call the worker functions on a hand-set ant as the existing worker tests do): each kind above appears in `col.events.items` at its hook; a colony restored from `state.snapshot` then `state.restore` has `events.items == []` and runs 10 updates.
- Check: `python3 -m pyflakes modules/antfarm tests/test_events.py && python3 -m pytest -q tests/test_events.py tests/test_state.py tests/test_forage.py tests/test_refuse.py tests/test_rooms.py tests/test_founding.py`.

### 3. The director

Files: `modules/antfarm/director.py` (new), `modules/antfarm/config.py`, `tests/test_director.py` (new).

- Config: `CAM_HOLD_S = 20.0` (a shot lasts at least this), `CAM_WIDE_S = 30.0` (a wide shot lasts at least this), `CAM_WIDE_EVERY = 3` (close-ups between wide shots), `CAM_MIN_SCORE = 1.0`, `CAM_REPEAT_S = 300.0`, `CAM_REPEAT_K = 0.25`, `CAM_DIRECT_S = 0.5` (sim s between director steps), `CAM_FOLLOW_BOX = 0.5` (the followed ant may move inside this middle part of the view before the target recentres).
- `class Director`: fields `kind` ("wide" at start), `zoom`, `cx`, `cy` (frame pixels; start `1, 400, 240`), `ant`, `start` (sim s the shot began), `close` (close-ups since the last wide), `last` (`{kind: sim s the last shot of it began}`), `shots` (count, for stats), `next_t`.
- `step(now, events, alive) -> (zoom, cx, cy)`; `alive(ant) -> bool` given by the module (`ant is col.queen or ant in col.workers`). Returns the current target every call; does its work only when `now >= next_t` (then `next_t = now + CAM_DIRECT_S`).
  1. Follow: if `self.ant` and `alive(ant)`: the ant's frame point `(x * SCALE + SCALE / 2, y * SCALE + SCALE / 2)`; if it is outside the middle `CAM_FOLLOW_BOX` of the view of size `view_size(zoom)` centred on `cx, cy`, set `cx, cy` to it. If the ant is gone, `self.ant = None` (the shot stays on its last place).
  2. Best event: highest `score(ev, now)`, times `CAM_REPEAT_K` when `now - last.get(kind, -inf) < CAM_REPEAT_S`.
  3. Cut in: if the best is in `CAM_PREEMPT` with a raw score of at least `CAM_MIN_SCORE` and its kind differs from the current shot's, start it now.
  4. Otherwise, once `now - start >= hold` (`CAM_WIDE_S` for wide, `CAM_HOLD_S` otherwise): if `close >= CAM_WIDE_EVERY`, or no best at or above `CAM_MIN_SCORE`, start a wide shot (when already wide and nothing qualifies, stay; no new shot is counted); else start the best.
  - Starting an event shot: `kind`, `zoom` from `CAM_EVENTS`, `cx, cy` from the event's place (the ant's place if it has one), `ant`, `start = now`, `last[kind] = now`, `close += 1` (not for `end`, which is zoom 1), `shots += 1`, `events.take(ev)`. Starting wide: `kind "wide"`, `1, 400, 240`, `ant None`, `close = 0`, `shots += 1`.
  - `reset()`: back to the starting wide shot (a new world).
- Tests with a fake event list and plain sim times: hold (a stronger event at 10 s does not cut in, at 21 s it does); `end` and `arrive` cut in at once; wide after 3 close-ups and held 30 s; wide when every score is under the minimum; repeat penalty picks the other kind; follow recentres only outside the box; dead ant keeps the place; `step` between director steps returns the same target and changes nothing.
- Check: `python3 -m pyflakes modules/antfarm/director.py tests/test_director.py && python3 -m pytest -q tests/test_director.py`.

### 4. Camera target, module wiring, stats

Files: `modules/antfarm/camera.py`, `modules/antfarm/__init__.py`, `tests/test_camera.py`, `tests/test_modules.py` or `tests/test_director.py`.

- `Camera`: `self.target = AUTO_TARGET` (tuple `(zoom, cx, cy)`); `set_target(zoom, cx, cy)` stores it (clamped zoom 1 to `CAM_ZOOM_MAX`); `tick()` in auto eases toward `self.target` instead of the constant (same zoom stepping and centre ease as block 1; the centre target is clamped for the target zoom so the ease does not chase a point the view cannot reach). Block 1 tests keep passing (the default target is the whole frame).
- `AntFarm`: `self.director = Director()` made in `start()`; `new_world` calls `director.reset()` when it exists. `update(dt)`: after the colony update and also during the end card, `self._direct()`: `target = self.director.step(self.sim_time, self.colony.events, alive)` then `self.camera.set_target(*target)`. The director runs in `update` (sim time), so headless runs and tests drive it without drawing. Manual mode leaves the director running; the camera ignores its target until it goes auto.
- Stats (additive): `cam_kind` (director kind), `cam_shots` (shots since the last record, like `cam_touches`), `cam_events` (`len(colony.events.items)`).
- Tests: camera in auto with target `(2, 200, 120)` reaches zoom 2 and that centre within 3 s of 15 fps ticks; manual ignores a new target; back to auto heads for it. Module: `handle_gesture("drag", ...)` then 31 s later the camera heads for the director's target. The hour test: under `fast`, an opened colony (from `opened_colony`) put into an `AntFarm` (or the director driven directly with `col.events` and the same `alive`), 3600 sim s of `update(0.5)`; record `director.kind` at every new shot; at least 3 distinct close-up kinds and at least one `wide`. If a seed gives fewer, try seeds 1 to 3 and keep the one that passes; do not lower the bar below 3 kinds without recording why in decisions.md.
- Light screenshot (one): `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --test-workers 20 --ticks 600 --screenshot .screenshots/phase-4-block-2/auto.png`; it should look like block 1's z1 (the camera starts at the whole view and eases only while drawing).
- Check: `python3 -m pyflakes modules/antfarm tests/ && python3 -m pytest -q tests/test_camera.py tests/test_director.py tests/test_events.py tests/test_modules.py tests/test_render.py`.

### 5. Docs

Files: `docs/decisions.md`, `docs/status.md`, `README.md` (the "Touch and camera" section), `docs/owner-todo.md`, this plan's Next steps.

- Decisions rows: events with place, weight, decay and optional ant, merged by place or ant, capped at 24, not saved; the event kinds and weights; the director rules (hold 20 s, wide every 3 close-ups for 30 s, minimum score, repeat penalty, cut-in kinds, follow box); director in `update` on sim time; the pacing values provisional (overnight).
- README: one paragraph on what auto mode shows and how a later phase adds an event kind (one `CAM_EVENTS` row and one `emit`).
- Owner to-do, "Phase 4 block 2: device check": leave the farm alone for an hour with an opened colony, then check `cam_kind` and `cam_shots` in `stats.jsonl` (`grep -o '"cam_kind":"[a-z]*"' stats.jsonl | sort | uniq -c`) and watch a few shots for pace; say if close-ups should be longer, shorter or more often wide.
- Status rewritten (under 500 words).

## Data model

Nothing saved. Events and the director live only in memory; a resumed colony starts with no events and a wide shot. Save format and fields unchanged.

Event (in memory): `{"kind": str, "x": int, "y": int, "t": float, "ant": Ant | None}`.
New config: `CAM_EVENTS`, `CAM_EVENTS_MAX`, `CAM_MERGE_CELLS`, `CAM_PREEMPT`, `CAM_HOLD_S`, `CAM_WIDE_S`, `CAM_WIDE_EVERY`, `CAM_MIN_SCORE`, `CAM_REPEAT_S`, `CAM_REPEAT_K`, `CAM_DIRECT_S`, `CAM_FOLLOW_BOX`.
New stats keys (additive): `cam_kind` (str), `cam_shots` (int), `cam_events` (int).

## Effects on other areas

- Runner: none; the director is inside the ant farm module.
- Simulation: emits only; no behaviour changes. Emit is a short scan of at most 24 events, called a few times per sim second at most.
- Performance: the director steps every 0.5 sim s (a scan of 24 events and, while following, one `in` check over at most about 100 workers). Drawing: while the camera eases, frames redraw at up to 15 fps as in block 1; the follow box keeps a followed ant from moving the view every frame. More time zoomed than in block 1, so `cam_zoom_ms` matters more; CPU checked on the device (block 1 owner to-do).
- Headless `--ticks` runs and the soak: the director runs in `update`, so stats carry `cam_kind` and `cam_shots`; no drawing.
- Saves, lifecycle check, CI: untouched.

## Skills and rules the builder must load and keep

- No topic skills in this repo beyond the workflow ones; read CLAUDE.md (checks, no em dashes, no attribution in commits).
- The runner knows nothing about ants: events and the director stay in `modules/antfarm/`.
- Events hold Ant objects only in memory; never put them in `state.snapshot`.
- Simulation code calls `col.events.emit` only; it never reads the camera or the director.
- Light checks only; no full suite, no soak.

## Out of scope

- Auto-tiling of tunnel, chamber, surface, spoil and mound edges (block 3).
- Events from later phases (foraging trails, weather, alarms): they add rows to `CAM_EVENTS`.
- Sharper close-ups drawn at zoom.

## Left out on purpose

- A caption naming the shot ("the queen lays"): not asked for; a label on an always-on display soon gets old. Can come later.
- A screenshot mode that snaps to the director's shot: the director is checked by tests and stats; block 1's `--camera` covers zoomed screenshots.
- Zooming out and back in between two distant close-ups: the block 1 ease already glides; tune on the device first.
- Saving events or the shot: a restart on a wide shot is fine.
- Events for plug digging and the queen sealing: short, repetitive jobs at the same spot as the founding dig.

## Decisions

- Pacing and shot sizes (provisional, overnight, `docs/owner-review.md`): close-ups held at least 20 s, wide for at least 30 s after every 3 close-ups or when nothing is happening, a kind shot in the last 5 minutes scores a quarter, zoom 2 for moving subjects (the queen flying in, prey, refuse) and 3 for still ones (laying, hatching, digging); no caption. Planner values, tuned on the device.
- Event weights and decays: planner values (`CAM_EVENTS`), tuned from `cam_kind` in stats.
- Owner (roadmap, 2026-12-08): events carry a place, a weight and a decay; shots held about 20 s, eased, with returns to the whole farm now and then; the listed event kinds.
- No design demo: the block adds no new screen element (the badge and the zoomed drawing are block 1's); what the director shows is checked by tests and stats.

## Next blocks

- Phase 4 block 3: the smoother look. Demo first (auto-tile sets side by side), then neighbour-chosen tiles for tunnel, chamber and surface edges, settled spoil and the mound edge, cached per cell and redrawn only with changed cells; checked at 1x and 4x.

## Next steps

Review round 1: no blocking findings (one minor, from before this block: `tests/test_rooms.py::test_no_face_rests_keeps_role` fails; fix before the phase 4 merge). Next, plan phase 4 block 3 (the smoother look):

```
/clear
```
```
/model opus
```
```
/plan-next phase 4
```

Or plan and run it unattended, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 4" -MaxBlocks 1 -OpusEffort medium
```

Or detached, stopping instead of asking:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 4" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-4-block-3.log 2>&1 &
```
