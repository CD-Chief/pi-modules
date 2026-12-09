# Phase 4 block 1: touch gestures, a camera that pans and zooms, zoomed drawing

Roadmap: `docs/roadmap.md`, "Phase 4: Action camera and smoother look". Phase 4 is split in three blocks; this is the first.

## Goal

The owner can look around the farm by touch. The runner turns raw pygame touch and mouse events into gestures (tap, double tap, drag, pinch) and hands them to the module; the ant farm gets a camera with whole-step zoom (1x to 4x) that draws the 800x480 frame scaled up from a view rectangle (nearest neighbour), only while zoomed. After 30 s without a touch, or on the return gesture, the camera eases back to auto. In this block "auto" is the whole farm at 1x; the auto director that follows events is block 2. A touch probe tool settles whether pinch arrives on the Pi screen; until the owner runs it, the fallback gestures are the default.

## Done when

- `tools/touch_probe.py` runs headless in a test and its `summarize()` reports the most fingers down at once, finger events, multigesture events and mouse events marked as touch.
- `runner/gestures.py` turns synthetic event sequences into the right gestures in tests: a short press is one tap; two taps within 0.4 s and 40 px are a double tap; a press that moves more than 12 px is a drag (no tap); in pinch mode two fingers moving apart give pinch factors above 1 around their midpoint; mouse events marked `touch` are ignored in pinch mode.
- A tap that wakes the dimmed screen is used up: no tap, drag or double tap follows from the same press (test).
- `modules/antfarm/camera.py` in tests: pan moves the view by the drag divided by the zoom and stays inside the frame; pinch steps the zoom by whole steps about the pinch point; fallback double tap steps 1, 2, 3, 4, then back to auto; 30 s after the last touch the mode is auto and the view eases back to the whole frame within 3 s; the view at zoom z is `ceil(800/z)` by `ceil(480/z)`.
- At zoom 1 with the camera on auto the screen is pixel for pixel what it is today (test against a renderer drawn without a camera). At zoom 2 a cell is 4 screen pixels wide (test). The end card is never zoomed.
- `--camera 2,400,300` gives a screenshot zoomed 2x on that frame point with the manual badge; screenshots of 1x, 2x and 4x saved in `.screenshots/phase-4-block-1/`.
- Stats carry `cam_mode`, `cam_zoom`, `cam_touches`, `cam_back`, `cam_zoom_ms`.
- Light checks pass: `python3 -m pyflakes` and `python3 -m pytest -q` on the changed and new test files.

## Steps

### 1. Touch probe tool

Files: `tools/touch_probe.py` (new), `tests/test_touch_probe.py` (new).

- `python3 tools/touch_probe.py [--seconds 30] [--out PATH]`: opens the display fullscreen (windowed when `SDL_VIDEODRIVER=dummy`), draws one line of text ("Touch with one finger, then pinch with two. Esc or wait to end."), and records every `FINGERDOWN`, `FINGERMOTION`, `FINGERUP`, `MULTIGESTURE`, `MOUSEBUTTONDOWN`, `MOUSEMOTION`, `MOUSEBUTTONUP` event as a dict: `{"t", "type", "finger_id", "x", "y", "num_fingers", "touch"}` (missing attributes as None; finger x and y are 0 to 1 as SDL gives them). Ends after `--seconds` or on Esc. Writes the events as JSON lines to `--out` when given, then prints the summary.
- `summarize(events) -> dict`: `max_fingers` (most finger ids down at once, from down and up events), `finger_events`, `multigesture`, `mouse_events`, `mouse_touch` (mouse events with `touch` true), and `pinch` ("yes" if `max_fingers >= 2`, else "no").
- `main(argv, events=None)` takes injected events for the test so no real touch is needed.
- Tests: `summarize` on a hand-built two-finger sequence gives `max_fingers == 2` and `pinch == "yes"`; on mouse-only events `pinch == "no"`; `main` with `SDL_VIDEODRIVER=dummy`, `--seconds 0` and injected events writes the JSON lines file.
- Check: `python3 -m pyflakes tools/touch_probe.py tests/test_touch_probe.py && python3 -m pytest -q tests/test_touch_probe.py`.

### 2. Gesture recognizer in the runner

Files: `runner/gestures.py` (new), `tests/test_gestures.py` (new).

The runner knows nothing about ants; gestures are generic screen-pixel gestures any module may use.

- `class Gestures(mode="fallback", size=(800, 480), mono=time.monotonic)`. `feed(ev) -> list` of gesture tuples, `cancel()` ignores events until the current press ends (every finger and the mouse button up).
- Gesture tuples, all in screen pixels:
  - `("tap", x, y)`: on release, when the press lasted at most `TAP_S = 0.35` s and moved at most `TAP_MOVE_PX = 12`.
  - `("double_tap", x, y)`: on release of a second tap within `DOUBLE_S = 0.40` s and `DOUBLE_PX = 40` of the first. The first tap is still sent as a tap. A third tap starts a new pair.
  - `("drag", dx, dy)`: once a one-finger press has moved more than `TAP_MOVE_PX` from its start, every further move gives its delta (the first drag carries the whole move so far). No tap follows that press.
  - `("pinch", factor, cx, cy)`: pinch mode only, while two fingers are down: factor is the new finger distance over the previous one (skip when either distance is under 1 px), cx, cy their midpoint. The midpoint's move between two events is sent as a `drag` too, so two fingers also pan.
  - `("release",)`: when the last finger or the mouse button comes up after a drag or pinch (lets the camera note the end of a touch).
- Mode `"fallback"`: only mouse events (`MOUSEBUTTONDOWN` and `MOUSEBUTTONUP` with button 1, `MOUSEMOTION` with `buttons[0]`), touch or not; finger events are ignored. SDL turns one finger into mouse events, so this works on any screen.
- Mode `"pinch"`: only finger events; finger x and y (0 to 1) times `size`; mouse events with `getattr(ev, "touch", False)` true are ignored, other mouse events (a real mouse on a desktop run) are handled as in fallback. A second finger down turns the press into a pinch (no tap, no drag from that press until all fingers are up). `MULTIGESTURE` events are ignored (the finger events carry the same).
- Tests with `types.SimpleNamespace` events and an injected clock: tap; slow press (over 0.35 s) is no tap; double tap; two taps 0.5 s apart are two taps and no double tap; drag deltas sum to the move; pinch apart gives factors over 1 and a midpoint; `touch` mouse events ignored in pinch mode, used in fallback; `cancel()` drops the rest of the press and the next press works.
- Check: `python3 -m pyflakes runner/gestures.py tests/test_gestures.py && python3 -m pytest -q tests/test_gestures.py`.

### 3. Runner wiring and the module interface

Files: `main.py`, `modules/base.py`, `runner/settings.py`, `settings.example.json`, `tests/test_loop.py` or a new `tests/test_touch_wiring.py`, `tests/test_settings.py`.

- `modules/base.py`: `handle_gesture(self, kind, *args)` default no-op, documented with the tuple forms from step 2. `handle_touch(x, y)` stays and is now called for every `tap`.
- `runner/settings.py` `DEFAULTS`: `"touch": {"gestures": "fallback"}`; accepted values `"fallback"` and `"pinch"`, anything else falls back to `"fallback"` with one line on stderr. Same key in `settings.example.json`.
- `main.py` `live_loop`: build `Gestures(settings["touch"]["gestures"], SCREEN)`; pass it in (add a parameter; keep the call in `main`). For each event: a press start (`MOUSEBUTTONDOWN` button 1, or `FINGERDOWN` with no finger down) that the dimmer uses to wake calls `gestures.cancel()` and is skipped, as today. Every other event goes through `gestures.feed(ev)`; each gesture goes to `module.handle_gesture(kind, *args)`, and a `tap` also to `module.handle_touch(x, y)`. Taps now arrive on release instead of on press; nothing in the ant farm depends on the timing (`last_tap` only).
- To keep `live_loop` testable, put the event handling in one function `dispatch(ev, gestures, module, dimmer)` and test it with fake events, a stub module that records calls and a stub dimmer.
- Tests: a press and release gives `handle_touch` once and `handle_gesture("tap", ...)` once; a press that wakes gives nothing; a drag gives drag gestures and no tap; settings default and a bad value.
- Check: `python3 -m pyflakes main.py modules/base.py runner/ tests/ && python3 -m pytest -q tests/test_loop.py tests/test_settings.py tests/test_modules.py` plus the new test file.

### 4. The camera

Files: `modules/antfarm/camera.py` (new), `modules/antfarm/config.py`, `tests/test_camera.py` (new).

All camera numbers are frame pixels (the 800x480 frame the renderer composes today, cells times `SCALE`).

- Config: `CAM_ZOOM_MAX = 4`, `CAM_IDLE_S = 30.0` (back to auto after this long without a touch), `CAM_EASE_S = 0.5` (time constant of the ease toward the target), `CAM_STEP_S = 0.3` (while easing back, the zoom moves one step this often), `CAM_PINCH_STEP = 1.4` (a pinch that grows the distance this much steps the zoom up one; shrinking to 1/1.4 steps it down).
- `class Camera(mono=time.monotonic)`: fields `zoom` (int, 1 to 4), `cx`, `cy` (float, the view centre), `mode` ("auto" or "manual"), `last_touch`, `pinch_acc` (log of the pinch factor since the last step), counters `touches`, `backs` (returns to auto by the timeout).
- `view() -> (x, y, w, h)` ints: `w = ceil(800 / zoom)`, `h = ceil(480 / zoom)`, `x = round(cx - w / 2)` clamped to `[0, 800 - w]`, same for y. At zoom 1 always `(0, 0, 800, 480)`.
- `pan(dx, dy)`: screen pixels; `cx -= dx / zoom`, `cy -= dy / zoom`, then clamp the centre so the view stays inside. Sets manual.
- `zoom_about(new_zoom, sx, sy)`: keeps the frame point under screen point (sx, sy) in place: `fx = x + sx / old`, `new x = fx - sx / new`, centre from that, clamped. Sets manual.
- `pinch(factor, sx, sy)`: adds `log(factor)` to `pinch_acc`; at or above `log(CAM_PINCH_STEP)` zoom one step up about the point and reset; at or below minus that, one step down. Never past 1 or 4.
- `double_tap(sx, sy, mode)`: mode `"pinch"` returns to auto at once (`to_auto()`); mode `"fallback"` steps the zoom up about the point, and at 4 returns to auto.
- `release()`: notes the touch time (the 30 s count starts from the end of the touch).
- Every touch method sets `mode = "manual"`, `last_touch = mono()` and adds 1 to `touches` (pinch and drag count once per press: count on the first event after a `release`).
- `to_auto()`: `mode = "auto"`; the ease starts from where the view is.
- `tick() -> bool` once per drawn frame: in manual, after `CAM_IDLE_S` since `last_touch` it goes auto and `backs += 1`. In auto it eases toward the target `(1, 400, 240)` (block 2 replaces the target with the director's): centre by `1 - exp(-dt / CAM_EASE_S)` of the gap, snapping when within 0.5 px; zoom one step toward the target every `CAM_STEP_S`. dt from `mono()`, capped at 0.25 s so a stall does not jump. Returns True when `view()` changed since the last tick.
- `set_view(zoom, cx, cy)`: for `--camera` (manual at that view).
- Tests with an injected clock: view sizes for zoom 1 to 4 (zoom 3 is 267x160); pan at zoom 2 moves the view half the drag; clamping at all four edges; zoom about a point keeps that frame point under the finger; pinch 1.2 then 1.2 steps once (1.44 over 1.4), 0.7 steps down; fallback double tap cycle 1, 2, 3, 4, auto; pinch-mode double tap goes auto at once; idle 29 s still manual, 31 s auto with `backs == 1`; after going auto, 3 s of ticks at 15 fps reach zoom 1 and the full view; `tick()` False when nothing moves.
- Check: `python3 -m pyflakes modules/antfarm/camera.py tests/test_camera.py && python3 -m pytest -q tests/test_camera.py`.

### 5. Zoomed drawing, the manual badge, module wiring, stats, `--camera`

Files: `modules/antfarm/render.py`, `modules/antfarm/__init__.py`, `modules/antfarm/palette.py` (no new colours; the badge uses `UI`), `main.py` (`--camera`), `tests/test_render.py`, `tests/test_camera.py` or `tests/test_modules.py`.

- `Renderer.draw(screen, view=None, badge=None)`. With `view` None or zoom 1 the path is exactly today's (draw straight to the screen). Zoomed:
  - Compose as today into an off-screen `self.frame` (800x480, same format as the screen, made once like `self.big`): `big`, then the sprite blits.
  - `pygame.transform.scale(self.frame.subsurface((x, y, w, h)), (w * z, h * z), self.zoomed)` into a reused surface of that size (rebuilt only when the size changes), then `screen.blit(self.zoomed, (0, 0))` (the extra pixel at 3x is clipped).
  - The end card and the badge are blitted on the screen after the zoom, never zoomed.
  - The view (and zoom) is part of the change check: a new view redraws even when nothing else changed; an unchanged view with nothing else changed still returns False.
  - Time the zoomed draws: `zoom_ms` total and `zoom_draws`, read and reset by the module's stats.
- Badge, option B from the demo (owner choice provisional): a pill at the top right, 12 px in, panel colour at alpha 215 like the card, zoom step in `UI["accent"]` then "manual" in `UI["text"]`, pygame default font 20. Built once per text and cached. Shown only while the camera is manual and no end card shows.
- `AntFarm`: `self.camera = Camera()` made in `start()` (kept across `new_world`; a new world sends it to auto). `settings["camera_at"]` (from `--camera`) calls `set_view`. `draw()` calls `self.camera.tick()` then `renderer.draw(surface, self.camera.view() + (zoom,) or similar, badge)`; pick one clear form for the view argument and use it in tests. `handle_gesture(kind, *args)`: drag to `pan`, pinch to `pinch`, double_tap to `double_tap` with the runner's gesture mode (from `settings["touch"]["gestures"]`), release to `release`; anything else ignored. Taps do nothing to the camera.
- Stats (additive keys): `cam_mode` ("auto" or "manual"), `cam_zoom`, `cam_touches` and `cam_back` (counts since the last stats record), `cam_zoom_ms` (mean ms of zoomed draws since the last record, 0.0 when none).
- `main.py`: `--camera Z,X,Y` (zoom, frame-pixel centre), parsed and checked (zoom 1 to 4) into `settings["camera_at"]`; meant for screenshots and checks.
- Tests: zoom 1 auto draws the same pixels as a renderer drawn without a view (compare two surfaces with `pygame.image.tostring`); zoom 2 at view (0, 0, 400, 240): screen pixels (0,0) to (3,3) are one colour from cell (0,0); end card present while zoomed sits at `CARD_X, CARD_Y` unscaled (check a card pixel); badge only in manual; an unchanged view and world returns False on the second draw; a module-level test that `handle_gesture("drag", ...)` makes the camera manual and stats show `cam_mode == "manual"`.
- Screenshots (light, one each): `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --test-workers 20 --ticks 600 --screenshot .screenshots/phase-4-block-1/z1.png`, then the same with `--camera 2,440,260` (`z2.png`) and `--camera 4,440,260` (`z4.png`). Look at them: crisp square pixels, the badge at the top right on z2 and z4, ants placed on the same spots as in z1.
- Check: `python3 -m pyflakes modules/antfarm main.py tests/ && python3 -m pytest -q tests/test_render.py tests/test_camera.py tests/test_modules.py`.

### 6. Docs

Files: `docs/decisions.md`, `docs/status.md`, `README.md`, `docs/owner-todo.md`, `docs/live-farm.md` (one line), this plan's Next steps.

- Decisions rows for: the gesture tuples and thresholds, fallback as default until the probe, badge B, the camera numbers, the camera not saved (a restart starts on auto).
- README: a short "Touch and camera" section (gestures in each mode, `touch.gestures`, `--camera`, the probe tool).
- Owner to-do, "Phase 4 block 1: device checks": stop the live farm (`docs/live-farm.md`), run the probe, and if it says `pinch: yes`, set `"touch": {"gestures": "pinch"}` in `settings.local.json`; then try swipe, pinch (or the fallback), double tap and the 30 s return on the real screen; watch `top` 30 s at 4x with the farm busy (target under 10 percent CPU), with `cam_zoom_ms` from `stats.jsonl`. Exact probe command:
  `cd /home/pi/modules && WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 tools/touch_probe.py --seconds 30 --out /home/pi/farm-data/touch-probe.jsonl`
- `docs/live-farm.md`: the camera is not saved; a restart starts on auto.
- Status rewritten (under 500 words).

## Data model

Nothing saved. The camera lives only in memory and starts on auto after every restart; save format and fields unchanged.

New settings key (merged under the local file): `"touch": {"gestures": "fallback" | "pinch"}`.
New runtime-only setting: `settings["camera_at"] = (zoom, cx, cy)` or None.
New stats keys (additive): `cam_mode` (str), `cam_zoom` (int), `cam_touches` (int), `cam_back` (int), `cam_zoom_ms` (float).

## Effects on other areas

- Runner: gestures are generic; `handle_gesture` is optional (base no-op), so other modules are unaffected. Taps reach `handle_touch` on release, not press. The wake-on-press stays first and still eats the whole press.
- Performance: at 1x nothing changes. Zoomed, each changed frame adds one 800x480 compose into an off-screen surface and one scale of a view up to 400x240 (about 2 to 4 ms on the Pi 4, to be measured as `cam_zoom_ms`); while the camera eases, every frame redraws (at most 15 fps). CPU checked by the owner on the device.
- Headless `--ticks` runs and the soak never draw, so they are untouched; `--screenshot` draws once.
- Saves, lifecycle check, CI: untouched.

## Skills and rules the builder must load and keep

- No topic skills in this repo beyond the workflow ones; read CLAUDE.md (checks, no em dashes, no attribution in commits).
- The runner knows nothing about ants (roadmap ground rules): gestures in `runner/`, the camera in `modules/antfarm/`.
- pygame 2.1.2 / SDL 2.26: finger events carry 0 to 1 coordinates; mouse events synthesized from touch carry `touch = True` (read with `getattr`, default False).
- Nearest neighbour only (`pygame.transform.scale`, never `smoothscale`) so pixels stay crisp.
- No new per-frame allocations in the zoomed path: reuse `frame` and `zoomed` surfaces; a `subsurface` per frame is cheap but may be cached per view.
- Light checks only; no full suite, no soak.

## Out of scope

- The auto director, events from the simulation, shots per hour and target kind (block 2).
- Auto-tiling of tunnel, chamber, surface, spoil and mound edges, with its demo (block 3).
- Sharper close-ups drawn at zoom (later, per the roadmap).
- Weather events for the camera (phase 7).

## Left out on purpose

- Smooth (fractional) zoom: the owner chose whole steps so the pixel art stays crisp.
- Saving the camera: a restart on auto is what an always-on display should do; nothing is lost.
- Reading `MULTIGESTURE`: finger events carry the same and are easier to test.
- Auto-detecting pinch support at run time: a press would mean different things before and after the first two-finger touch; a setting is plainer.
- Inertia (fling) after a swipe: not asked for; can come later if panning feels stiff.

## Decisions

- Gesture mode default `"fallback"` until the probe proves two fingers arrive; the owner switches with `touch.gestures`. Provisional (overnight), `docs/owner-review.md`.
- Manual badge: option B (small pill, top right, zoom step and "manual"). Provisional (overnight), demo `docs/design/phase-4-block-1.html`, `docs/owner-review.md`.
- Planner values: tap 0.35 s and 12 px, double tap 0.40 s and 40 px, pinch step 1.4, ease 0.5 s, zoom step every 0.3 s while easing back; tuned on the device if they feel wrong.
- Owner (roadmap, 2026-12-08): whole zoom steps 1x to 4x, double tap back to auto, back to auto after 30 s, a single tap still wakes the dimmed screen, the touch probe first with a fallback.

## Next blocks

- Phase 4 block 2: the auto director. Simulation events with a place, a weight and a decay (queen landing, laying, pupae coming out, a forager bringing prey, diggers at a new chamber face, refuse carried out, the end card); shots held at least about 20 s, eased, a return to the whole farm now and then; stats shots per hour and target kind.
- Phase 4 block 3: the smoother look. Demo first (auto-tile sets side by side), then neighbour-chosen tiles for tunnel, chamber and surface edges, settled spoil and the mound edge, cached per cell and redrawn only with changed cells; checked at 1x and 4x.

## Next steps

Review round 1: no blocking findings. Next, plan phase 4 block 2 (the auto director):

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
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 4" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-4-block-2.log 2>&1 &
```
