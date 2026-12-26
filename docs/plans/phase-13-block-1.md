# Phase 13 block 1: the director follows one ant, with a caption

## Why

- Goal: now and then the camera follows one ant for a minute or two and a caption says what it is doing (owner, 2026-12-25, roadmap phase 13).
- Look approved by the owner, 2026-12-26: caption option E (`docs/design/phase-13-captions-dirt.png`, drawn by `phase-13-caption-sheet-2.py`) and the cream outline round the followed ant (`docs/design/phase-13-captions-outline.png`, drawn by `phase-13-outline-shot.py` and `phase-13-caption-sheet-3.py`).
- Evidence: `Director` already keeps an ant in an event shot, but for 20 s, with no words, and it recentres only when the ant leaves the middle half of the view. Every worker already has `role`, `task`, `carrying`, `held`, `share_t`, so the caption can be read off the ant with no sim change.
- Alternative: a follow as one more event kind in `CAM_EVENTS`. Rejected: it would compete by score, last 20 s and depend on an event being emitted.
- Risks: (1) the view moves for a minute or two, so the scene is composed far more often than in a still shot; zoom 3 composes a ninth of the zoom 1 area. (2) A forager far out can leave the painted flora span, which repaints it (`flora_builds`). (3) A caption that flickers on short tasks: it stays at least 2 s. (4) An ant up a stem keeps its cell at the foot, so the camera has to use the stem point.
- How we will know: `tests/test_follow.py` passes, the CI push run is green, the perf run compares a follow with a plain zoom 3 view in the same run, and the screenshots match the approved sheets.

This is the whole phase in one block. No next block is planned.

## Goal

From a wide shot, at most about every 10 minutes, the director picks a working forager, digger or nurse, follows it at zoom 3 for 60 to 120 s with the cream outline and the turf caption, then goes back to its usual cuts. Touch takes over as today.

## Done when

- `Director` starts a follow only from a wide shot whose hold is over, first 120 s after a start, then no sooner than 600 s after the last follow ended; it lasts 60 to 120 s and ends early when the ant dies or rests.
- The caption names the job and the step (table in step 1) and changes with the ant's task.
- The followed ant has a 1 screen px cream ring with a 1 px dark ring outside it, round the ant and what it carries, at every zoom.
- In manual mode and with the end card up there is no caption and no outline; while following there is no manual badge.
- A still scene still returns False from `Renderer.draw`; the caption surface is built once per text.
- pyflakes clean, `tests/test_follow.py` and `tests/test_director.py` pass, CI push run green.
- The follow's draw median and CPU in the perf run are within 10 percent of the plain zoom 3 view of the same run, and the usual numbers are within 10 percent of phase 12 block 3, or the rise is recorded with its cause.
- Screenshots in `.screenshots/phase-13-block-1/`.

## Steps

One commit each. Check per step: `python3 -m pyflakes` on the changed files and `timeout 300 python3 -m pytest -q` on the test files named.

### 1. Caption words

Files: `modules/antfarm/captions.py` (new, no pygame), `tests/test_follow.py` (new).

- `caption(a, col)` returns `(role, step)`, or None when the ant is between tasks (`task == ""`, or a task not in the table). The caller keeps the last caption on None.
- Role words: nurse "Nurse", dig "Digger", forage "Forager", clean "Cleaner", idle "Worker".
- `trip(a)` returns the kind of ant worth following, else None (also None for `role == "test"`, `emerge > 0`):
  - "forage": role forage, task `out`, `search`, `trail`, `climb`, `milk`, `prey`, or `home` with `carrying` in `workers.FOOD_CARRIES`
  - "dig": role dig, task `go`, `face`, `dig`, `cut`, `carry`, `pack`
  - "nurse": role nurse, task `fill`, `pile`, `feed`, `queen`, `move`
- Step words, first match wins:

| Condition | Step |
|---|---|
| `share_t > 0`, task `feed` | feeding the larvae |
| `share_t > 0`, `share_food`, task `queen` | feeding the queen |
| `share_t > 0`, `share_food` | sharing food with a nestmate |
| `share_t > 0`, task `eat` | asking a nestmate for food |
| `share_t > 0` | meeting a nestmate |
| task `eat` | going for a meal |
| task `plug` | closing the entrance |
| task `unplug` | opening the entrance again |
| task `home`, carrying seed / prey / crop | carrying a seed home / carrying prey home / carrying honeydew home |
| task `home`, above ground | heading home |
| task `home` or `settle` | going for a rest |
| task `rest` | resting |
| task `go` | heading for the blocked entrance |
| task `dig` | digging the entrance open |
| task `face` | heading for the dig |
| task `cut` | digging |
| task `carry` | carrying soil out |
| task `pack` | filling in an old tunnel |
| task `fill` | fetching food from the store |
| task `pile`, `crop >= SHARE_MIN` and `hungry_larvae(col)` | taking food to the larvae |
| task `pile` | going to the brood |
| task `feed` | feeding the larvae |
| task `queen` | taking food to the queen |
| task `court` | grooming the queen |
| task `tend` | tending the brood |
| task `move`, `held["stage"]` egg / larva / pupa | moving an egg / moving a larva / moving a cocoon |
| task `out`, role clean, or `dump`: carrying `body` or `body_s` | carrying out a dead nestmate |
| task `out`, role clean, or `dump`: anything else | carrying out waste |
| task `out` | heading out to search |
| task `search`, `far > 0` | scouting far out |
| task `search` | searching for food |
| task `trail` | following a trail |
| task `climb`, `climb_to > 0` | climbing a stem |
| task `climb`, carrying `crop` | carrying honeydew down |
| task `climb` | climbing back down |
| task `milk` | milking aphids |
| task `prey`, `share_food` | feeding prey to the larvae |
| task `prey` | taking prey to the larvae |
| task `fetch` | fetching waste |
| task `corner` | putting waste in a corner |

- Tests: one parametrised case per table row on a plain `Ant` with a small stub or a real colony; every role word; None for task `""`; `trip` for each kind, and None for a resting ant, a test ant and an emerging one.

### 2. The follow shot

Files: `modules/antfarm/director.py`, `modules/antfarm/config.py`, `tests/test_follow.py`.

- Config, after `CAM_FOLLOW_BOX`: `CAM_FOLLOW_ZOOM = 3`, `CAM_FOLLOW_S = (60.0, 120.0)`, `CAM_FOLLOW_FIRST_S = 120.0`, `CAM_FOLLOW_GAP_S = 600.0`, `CAM_FOLLOW_ANT_BOX = 0.2`, `CAM_FOLLOW_REST_S = 12.0`, `CAM_FOLLOW_LOST_S = 4.0`, `CAM_FOLLOW_CUT = ("end", "arrive", "drop", "storm")`, `CAPTION_MIN_S = 2.0`.
- `Director(seed=0)`: `self.rng = random.Random(seed ^ 0xF0110)` (never the colony's rng). `reset` sets `next_follow = None`, `until = full_until = 0.0`, `rest_t = None`, `caption = None`, `caption_t = 0.0`, `last_trip = None`. Add a counter `follows = 0` in `__init__`.
- The first `step` with a colony and `next_follow is None` sets it to `now + CAM_FOLLOW_FIRST_S`. With `colony=None` a follow never starts, so the existing tests keep their behaviour.
- `pick(colony)`: group the workers by `captions.trip`. Drop the kind of the last follow when another kind is there. Choose a kind at random, then an ant of it at random; for nurses choose among those with `held` first when there are any. None when nobody qualifies.
- `start_follow(ant, now, colony)` (public: the perf tool and screenshots call it): kind "follow", zoom `CAM_FOLLOW_ZOOM`, centre on the ant, `until = full_until = now + rng.uniform(*CAM_FOLLOW_S)`, `last_trip = trip(ant)`, caption at once, `close += 1`, `shots += 1`, `follows += 1`.
- `ant_point(a, colony)`: frame px. With `climb > 0` and `0 <= perch < len(colony.stems)`: `st = colony.stems[perch]`, `(px, py) = aphids.point(st, climb)`, point `(2 * st["x"] + st["bx"] + px, 2 * surface[st["x"]] + 1 + py)`; else `_point(a.x, a.y)`.
- In `step`, when `kind == "follow"`, a `_track(now, alive, colony)` replaces `_follow(alive)`:
  - ant not alive: `ant = None`, `caption = None`, `until = min(until, now + CAM_FOLLOW_LOST_S)`; the shot stays on its last place
  - recentre on `ant_point` when it leaves the middle `CAM_FOLLOW_ANT_BOX` of the view
  - task `rest`: `rest_t` set to `now` the first time, `until = min(until, rest_t + CAM_FOLLOW_REST_S)`; any other task clears `rest_t` and sets `until = full_until`
  - caption: take `captions.caption` when it is not None, differs, and the current one has been up `CAPTION_MIN_S`
- Cuts: during a follow only `CAM_FOLLOW_CUT` kinds preempt, else `CAM_PREEMPT` as today.
- End: a follow is over at `now >= until`, then the usual choice (best event, else a wide shot). When any shot replaces a follow: `next_follow = now + CAM_FOLLOW_GAP_S`, `caption = None`.
- Start: when the current kind is "wide", its hold is over, `now >= next_follow` and `pick` gives an ant, start a follow instead of the best event.
- Tests with stub ants and a stub colony (`workers`, `stems`, `world`, `nest`, `queen`): no follow before 120 s; one starts from a wide shot after it; it lasts 60 to 120 s; the next not within 600 s of the end; a dead ant ends it within `CAM_FOLLOW_LOST_S` plus one step with no caption; a resting ant ends it after 12 s, and one that gets up in time keeps its full length; `hatch` does not cut it, `drop` does; the kind changes between two follows when another is there; a climbing ant's target is above its foot; a task change shows in the caption, not sooner than 2 s after the last change.

### 3. Caption panel and outline

Files: `modules/antfarm/follow.py` (new, pygame), `modules/antfarm/palette.py`, `modules/antfarm/render.py`, `tests/test_follow.py`.

- Palette `FOLLOW`: `role` and `ring` (236, 214, 162), `step` (226, 220, 204), `rim` (30, 20, 12), `shadow` (12, 8, 5, 170), `ring_dark` (28, 18, 10).
- `follow.py`: port `_walk` and `clod` from `docs/design/phase-13-caption-sheet-2.py` and `ring` from `docs/design/phase-13-outline-shot.py` unchanged in look (do not import from `docs/`).
  - `build_caption(role, step)`: `option_e` of the sheet without the frame blit (font 20, clod seed 11, 20 cells high, sod, bite 2, text at x 18, gap 6). Init `pygame.font` as `build_badge` does.
  - `outline(parts, zoom)`: parts `[(sprite, (x, y))]` in frame px. One mask of all parts, scaled by zoom, inner ring in `ring`, outer ring in `ring_dark` with the inner ring and the ant erased. Returns `(surface, (dx, dy))`: one surface holding both rings, and its offset in screen px from `parts[0]`'s top left times zoom.
- `Renderer.draw(screen, view=None, badge=None, follow=None, caption=None)`: `follow` is the ant or None, `caption` a surface or None.
  - `_build_blits` keeps `self.follow_parts`: the blits the ants loop added for `self.follow` (note the start index when the ant's turn begins and the end index at the next ant or after the loop; the loop has `continue`s, so do not append at its end).
  - A changed `follow` sets `ants_changed` (the blit list rebuilds); a changed `caption` (`is not`) sets `changed`, like the badge.
  - After the zoomed (or plain) view is on the screen and before the card, badge and caption: blit the outline at `((x - vx) * z + dx, (y - vy) * z + dy)` for `parts[0]` at `(x, y)`. Cache by `(zoom, tuple of (id(sprite), offset to parts[0]))`, keeping the sprites in the value so an id is never reused; clear it when `follow` changes and at 64 entries.
  - Caption at `(10, screen height - 10 - caption height)`, never with the end card.
- Tests: ring pixels lie only outside the ant's scaled mask, inner cream and outer dark, at zoom 1 and 3; a carried pellet is inside the outline; the second draw of the same sprite frame reuses the cached surface; a caption is drawn bottom left; `draw` returns False on a second call with nothing changed, and True when only the caption or the followed ant changed; no outline with `follow=None`.

### 4. Wiring, perf, screenshots, docs

Files: `modules/antfarm/__init__.py`, `tools/perf.py`, `tests/test_follow.py`, `tests/test_perf_tool.py`, `README.md`, `docs/decisions.md`, `docs/status.md`, `docs/roadmap.md`, `docs/owner-todo.md`, `docs/owner-review.md` (append only, if the build makes a new choice).

- `start` builds `Director(self.seed)`.
- `AntFarm.draw`: when the camera is on auto, there is no summary, `director.kind == "follow"` and `director.ant` is set, pass the ant and the caption surface; else None for both. Caption surfaces in `self.captions` keyed by `(role, step)`, cleared at 32 entries.
- `_cam_stats`: add `cam_follows` (follows since the last record), also in the no-camera branch.
- `tools/perf.py`, after the zoom 2 part: 15 s (`seconds / 4`, at least 1) at `set_view(3, ...)` on a worker given by `director.pick(colony)`, then as long with `cam.to_auto()` and `director.start_follow(ant, module.sim_time, colony)` on the same ant. New keys `draw3_med`, `cpu3_pct`, `drawf_med`, `cpuf_pct`; 0.0 for all four when no worker qualifies. Add them to `KEYS` in the test.
- Module tests: following passes the ant and caption to the renderer; a drag hides both and shows the badge; back on auto they return; the end card hides both; `stats()` has `cam_follows`.
- Perf, the block's one headless run: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json .screenshots/phase-13-block-1/perf.json`. Compare `drawf_med` with `draw3_med`, `cpuf_pct` with `cpu3_pct`, and the usual keys with the phase 12 block 3 row in `docs/decisions.md`. Over 10 percent: record it with the likely cause, no second run.
- Screenshots: a scratch script (not committed) on a copy of the fixture save, using `start_follow`, into `.screenshots/phase-13-block-1/`: a forager on the surface, a nurse or digger in the nest, one ant with a load, one at night. Compare with the approved sheets.
- README, "Touch and camera": two sentences on the follow and its caption. Roadmap: phase 13 built. Owner-todo: device check "wait for a follow (first about 2 minutes after a start, if ants are at work): is 60 to 120 s right, does the pan feel smooth, do the words read well at arm's length".

## Live-save check

None: no change to food, growth or lifecycle.

## Time budget

About 30 minutes. One headless run on the Pi: `tools/perf.py` in step 4 (about 3 minutes). No new-world runs and no CI lifecycle run.

## Data model

None saved. Runtime only: the `Director` fields above, `AntFarm.captions`, the renderer's `follow`, `follow_parts` and outline cache. New stats key `cam_follows`.

## Effects on other areas

- Runner, other modules, autostart: none.
- Sim: none; the follow reads ants and never draws from the colony's rng.
- Director: a due follow takes the place of the best event after a wide shot; `hatch` waits during a follow.
- Performance: the view moves more often while following; measured in step 4.
- `docs/design/phase-13-outline-shot.py` patches `Renderer.draw` with the old arguments and stops working; its images stay as the record.

## Skills and rules the builder must load and keep

- CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end, wait once for the CI push run.
- `.claude/skills/build/SKILL.md`.
- Pygame 2.1.2 only, no new dependencies.
- The approved look and the words in the table are fixed; a missing case is a question or an owner-review entry, not a new phrase slipped in.
- A failing seeded test is fixed at its cause, never by pinning another seed.

## Out of scope

- Tapping an ant to follow it, names or life stories for ants, following the queen or creatures.
- Changes to ant behaviour or to the usual event cuts.

## Left out on purpose

- Starting a follow on a cleaner: the roadmap names foragers, diggers and nurses; the words cover cleaners in case the ant changes jobs.
- A time bar: not part of option E.
- Toning the caption for night: it is screen text, like the badge and the end card.
- A new HTML demo: the owner approved the look on the sheets named above.

## Decisions

- Caption option E and the cream outline, no manual badge while following: owner, 2026-12-26.
- Provisional (overnight): the timing (first after 120 s, 60 to 120 s long, 600 s apart, only from a wide shot).
- Provisional (overnight): zoom 3, recentring when the ant leaves the middle fifth of the view.
- Provisional (overnight): the follow ends after 12 s of rest; a hatching does not cut into it.
- Provisional (overnight): the caption words in step 1. "feeding the larvae" replaces the sheet's sample "feeding a larva", since one hold can feed several.

See `docs/owner-review.md`.

## Next steps

Phase 13 is done (no blocking findings). Merging is your call: it also takes phases 10 to 12 to `main`, and there is no soak yet on the phase 11 block 9 code or later (Actions tab, "Run workflow" on `dev`).

```
git checkout main && git merge --no-ff dev -m "Merge dev into main"
```
```
git push origin main
```
```
git checkout dev
```

Then plan phase 14:

```
/clear
```
```
/model opus
```
```
/plan-next phase 14
```

Or unattended:

```
pwsh scripts/run-block.ps1 -Phase "phase 14" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 14" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-14.log 2>&1 &
```
