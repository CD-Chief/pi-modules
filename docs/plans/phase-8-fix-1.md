# Phase 8 fix 1: the action camera never cuts to a close-up on a resumed old colony

Light plan.

## Why

- Goal: the owner saw the live farm sit on the wide shot all the time (2026-12-09: "it should be zoomed into the nest"). The live stats agree: `m_cam_kind` was `wide` in all 120 records from 16:25 to 18:25, `m_cam_shots` 0.
- Evidence: the live save has `sim_time` 173469.7, colony `start_t` 0.0, colony `t` 71164.1 (colony number 1). `Colony.update` stamps events with `events.t = start_t + t` (`colony.py`, `update`), but `AntFarm._direct` passes `self.sim_time` to `Director.step`, which ages events by that clock (`events.score(ev, now)`). The two clocks are 102305 s apart, so every event scores as 28 hours old and never reaches `CAM_MIN_SCORE`. The colony's `t` was added after this colony was founded: its save had no `t`, read as 0.0 on load, while `sim_time` kept running. Reproduced with the live code (ac0e178) on a copy of the live save: 1200 sim s, events emitted (refuse 18, prey 12, trail 122, hatch 1), director shots 0.
- Alternative tried and dropped: realigning in `state.restore` broke 9 round-trip tests in `tests/test_state.py`, which snapshot at sim times that do not match `start_t + t` on purpose. The module is the right place: it owns `sim_time` and the director.
- Risk: the end card. While it shows, the ended colony may not update, so `start_t + t` falls behind `sim_time` by design; realign only when no end card is showing (`self.summary is None`).
- How we will know: a module test that resumes a lagging save and gets a close-up from an event; the headless check on a copy of the live save shows `cam_shots` above 0 and close-up kinds.

## Goal

After a resume, events are stamped on the director's clock, so the auto director cuts to close-ups again.

## Done when

- `AntFarm._build_world`, after a successful resume and only when no end card shows (`self.summary is None`), sets `self.colony.start_t = self.sim_time - self.colony.t` when `abs(self.colony.start_t + self.colony.t - self.sim_time) > 1.0`; a log line `colony clock realigned by N s` (farm logger, info) when it does.
- `state.restore` and the save format are unchanged; `tests/test_state.py` untouched and passing.
- A test resumes a save whose colony clock lags by 100000 s, emits an event through `Colony.update` (or `events.emit` after an update), steps the director and gets a non-wide shot.
- On a copy of the live save (`/home/pi/farm-data/antfarm/save.json`, copied to the scratchpad; never write the live data folder), 1200 sim s headless gives `cam_shots` above 0 and at least one kind other than `wide`. Write the counts in the decisions row.
- Light checks pass.

## Steps

1. Realign the clock on resume (`modules/antfarm/__init__.py`, `tests/test_resume.py` or a new `tests/test_camera_clock.py`, `docs/decisions.md`, `docs/status.md`).
   - The realignment and log line as in Done when.
   - Test: build a module on a scratch save dir (follow the patterns in `tests/test_resume.py`), write a save whose colony has `start_t` 0 and `t` 1000 with `sim_time` 101000, start the module, check `start_t + t == sim_time`; update the module long enough for one event (or emit one with `col.events.emit("lay", x, y)` after an update) and step `_direct`: the director's kind is not `wide` and `shots` grew. A second test: with an end card summary in the save, no realignment.
   - Headless check on the live save copy: load it with the module (or `state.restore` plus the same realignment), run 1200 sim s through `AntFarm.update`, read `director.shots` and the kinds seen. Do not touch `/home/pi/farm-data`.
   - Decisions row: cause (clock added after the colony began; events on `start_t + t`, director on `sim_time`), the fix, the check counts. Status: the fix, and that the live farm needs the fix deployed (or its save's `start_t` set to `sim_time - t`) before it shows close-ups.
   - Check: `python3 -m pytest -q tests/test_resume.py tests/test_director.py tests/test_event_hooks.py tests/test_state.py` plus the new test file, pyflakes on `modules/antfarm tests`.

## Data model

None. `start_t` is already saved; the next save writes the realigned value.

## Effects on other areas

- The ended-colony summary's `end_t` (`start_t + t`) now matches sim time for realigned colonies.
- Runner, rendering, saves: none.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (dev branch, light checks only, plain commits with no attribution, no em dashes).
- Never write to `/home/pi/farm-data` or stop the live farm.

## Out of scope

- Pinch zoom on the device: the farm runs `"gestures": "fallback"` by default (`runner/settings.py`), so pinch is off until the owner runs the touch probe (`docs/owner-todo.md`, the phase 4 touch section) and sets `"pinch"`. Not a code fault.
- Changing the director's pace or shot weights.
- Deploying to the live farm.

## Left out on purpose

- Moving the director to the colony clock: it also runs during the end card, when the colony is frozen; one realignment at load keeps a single clock.
- Realigning inside `state.restore`: breaks round-trip tests that save at arbitrary sim times.

## Decisions

- Fix in the module at load, not in the save code. Planner, 2026-12-09 (owner asked for a Sonnet fix run, unattended).

## Next steps

Review round 1: no blocking findings. Next block: phase 8 block 3 (climbing).

```
/clear
```
```
/model opus
```
```
/plan-next phase 8
```
```
pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-8-block-3.log 2>&1 &
```
