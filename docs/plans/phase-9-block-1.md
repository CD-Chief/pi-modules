# Phase 9 block 1: food passed mouth to mouth

## Why

- Goal (roadmap phase 9): food passes from mouth to mouth (trophallaxis) instead of every ant walking to the store by itself. Lasius niger keeps most of its food as liquid in the workers' crops (the social stomach) and passes it on at contacts.
- Evidence: today a forager walks the load straight to the founding chamber (`workers._run_forage`, branch `home`), and a hungry worker walks to a chamber and eats from `colony.food` (`workers.eat`). Nothing passes between ants. The live colony (70 ants) sends hungry ants out to forage (fix 3: hunger raises the forage stimulus), so food never reaches ants that stay in.
- Alternative: keep the store and only draw fake "sharing" poses. Rejected: the owner wants food to reach ants that never went out.
- Risk: a load (0.02) is 0.4 of a meal, so sharing spreads food thinner than eating at the store does. Hunger deaths or more hungry foragers would show it. Checked on a copy of the live save. CPU: one contact pass per sim second over the ants below ground, bucketed by cell, not every pair.
- How we will know: tests for the crop, the contact pass, begging and the books balancing. A live-save run shows shares, food eaten by ants that are not foragers, and no rise in hunger deaths. Perf ticks hold.

## Goal

A forager with honeydew in its crop feeds hungry nestmates it meets inside the nest, the hungriest first, and the rest goes to the store. A hungry ant on its way to eat asks up to 2 nestmates it touches. When food passes, the two ants stand head to head, still, with a 1-cell honeydew drop between their mouths. The director cuts to it now and then.

## Done when

- Each ant has a crop (`a.crop`, food units). A forager that takes a honeydew load (`FD.take` returns `"crop"`) gets `a.crop = FOOD_LOAD`. Seeds and prey bits go to the store as today (owner).
- At the founding chamber a `"crop"` forager puts `a.crop` (what is left) into the store, not `FOOD_LOAD`. Room left in the store goes to `food_in` and the rest to `food_over`, as today. Then `a.crop = 0`. `finds` still counts the trip. Other loads keep `FOOD_LOAD`.
- Contact pass (`modules/antfarm/share.py`, `step(col, dt)`, called from `Colony.update` after the workers loop) runs every `SHARE_CHECK_S` (1.0 sim s, accumulator `share_acc`). It buckets born workers (role not `"test"`) that are below the surface, not in a share (`share_t <= 0`), not holding a pupa, and not in task `plug` or `unplug`. Buckets are keyed `(x // SHARE_DX, y // SHARE_DY)`, and a lookup reads the 3x3 neighbouring buckets.
  - Donors: ants with `a.crop >= SHARE_MIN` (0.002).
  - A donor picks the hungriest ant within `|dx| <= SHARE_DX` (7 cells, about a body length) and `|dy| <= SHARE_DY` (2) with `hunger >= SHARE_AT` (0.15). Each ant takes part in at most one share per pass.
  - Transfer: the recipient eats `got = min(donor.crop, MEAL_FOOD * r.hunger)`, and its hunger drops by `got / MEAL_FOOD`. If the donor still holds at least `SHARE_MIN` and the recipient is not a forager, the recipient also keeps `min(left, CROP_KEEP)` (`CROP_KEEP` 0.005) in its own crop to pass on. A fed ant then shares like any donor. Recipients must be hungry, so food cannot bounce back.
  - Books: `food_used += got`. When the donor is a forager still carrying `"crop"`, everything it hands over (eaten plus kept) also goes to `food_in`. Food passed between ants that are not carrying a load was already counted. Invariant: `store + sum(a.crop for ants not carrying "crop") == start + food_in - food_used`, to float tolerance.
  - Both ants: `share_t = SHARE_S` (3.0 sim s), `frame = 0`, each facing the other (dir 0 or 4 by dx; by dy when dx is 0). `col.shares += 1`, `col.share_food += got + kept`, and `col.share_others += got` when the recipient's role is not `"forage"`. The event `"share"` is emitted with the donor.
- Begging: an ant whose task is `"eat"` and that was not fed this pass asks one nestmate within the same range (any not in a share) while `a.asks > 0`. Both get `share_t = ASK_S` (1.0 sim s), `a.asks -= 1`, `col.asks += 1`. If that nestmate has crop it becomes a share instead (same transfer). `a.asks = ASK_MAX` (2) when task `"eat"` starts. After 2 empty asks the ant eats at the store as today.
- An ant fed below `EAT_AT` while in task `"eat"` drops the task (`task = ""`). An ant with `hunger >= EAT_AT` and `crop > 0` eats from its own crop first, with the same books as a share. It goes to the store only for what is still missing.
- While `share_t > 0`, `workers.update` decrements it and returns early (the ant stays still, hunger still rises, role timers still run). `share_t > 0` is part of `_snap`, so the start and end of a share redraw.
- Drawing: an ant with `share_t > 0` that is in a food share (not an empty ask: slot `share_food` true) gets a 1-cell honeydew drop in `#e8c45a` (the store's drop colour, through the palette, dimmed with the light like the store) just in front of its head. Owner chose option B in `docs/design/phase-9-block-1.html`. Screenshots at zoom 1 and 3 in `.screenshots/phase-9-block-1/`.
- Director: `CAM_EVENTS["share"] = (4.0, 60.0, 3)`. Not in `CAM_PREEMPT`. `CAM_REPEAT_S` keeps it occasional.
- Save: ant slots `crop` (0.0), `share_t` (0.0), `share_food` (False), `asks` (0) in `ANT_DEFAULTS`, and in `NOT_COORD["ant"]` where they are not coordinates. Colony fields `share_acc`, `shares`, `share_food`, `share_others`, `asks` are read with defaults. A loaded ant carrying `"crop"` with crop 0 gets `FOOD_LOAD` (saves from before this block). Save format stays 1. A test loads a phase 8 save and runs.
- Stats: `shares`, `share_food`, `share_others`, `asks` (cumulative), `crop_food` (sum of crops now), `sharing` (ants with `share_t > 0` now). They go in the colony stats, through `stats()` in `modules/antfarm/__init__.py`, and into `tests/test_modules.py` and `tests/test_colony.py::test_stats`.
- Live-save check (below) recorded in `docs/decisions.md`. Perf numbers before and after.
- Light checks pass on each step's test files. The full suite passes on CI after the push.

## Steps

1. **Crop and the store** (`ants.py`, `config.py`, `workers.py`, `state.py`).
   - Add the slots `crop`, `share_t`, `share_food` and `asks`. Add the constants `SHARE_CHECK_S`, `SHARE_DX`, `SHARE_DY`, `SHARE_MIN`, `SHARE_AT`, `CROP_KEEP`, `SHARE_S`, `ASK_S` and `ASK_MAX`, with comments.
   - A honeydew take sets `a.crop`. The chamber unload uses `a.crop` for `"crop"`. Eating from the ant's own crop comes first, in `eat` (books as above).
   - Save defaults, `NOT_COORD`, and the old-save fix for `"crop"` carriers.
   - Tests: new `tests/test_share.py` (crop set on take, partial unload, own-crop eating, books). `tests/test_state.py`: round trip plus a pre-phase-9 save.
   - Check: `python3 -m pyflakes modules tests` and `timeout 300 python3 -m pytest -q tests/test_share.py tests/test_state.py`.
2. **Contact pass** (`share.py`, `colony.py`).
   - `step(col, dt)` with buckets, donor picks the hungriest, the transfer, facing, `share_t`, and the counters. The `workers.update` early return while `share_t > 0`, plus `_snap`.
   - Colony counters and save fields.
   - Tests in `tests/test_share.py`:
     - a forager next to a hungry ant feeds it;
     - the hungriest of three is fed first;
     - a sated ant and a far ant are not fed;
     - no share above ground;
     - both ants still for `SHARE_S`, then they move on;
     - kept crop is passed on in a chain of 3;
     - the books invariant over a 2000-tick run with test foragers.
   - Check: pyflakes, plus `timeout 300 python3 -m pytest -q tests/test_share.py tests/test_hunger.py`.
3. **Begging** (`share.py`, `workers.py`).
   - `asks` reset when task `"eat"` starts, empty asks with `ASK_S`, an ask that finds crop becomes a share, and fed ants drop task `"eat"`.
   - Tests:
     - 2 empty asks, then the ant eats at the store;
     - an ask beside an ant with crop gets fed and does not reach the store;
     - asks never go past `ASK_MAX` in a trip.
   - Check: pyflakes, plus `timeout 300 python3 -m pytest -q tests/test_share.py tests/test_hunger.py`.
4. **Drawing and the director** (`palette.py`, `sprites.py` or `render.py`, `config.py`).
   - The drop in front of the head for food shares. `share_t` and `share_food` count in the blit cache through the colony version, as other ant changes do.
   - `CAM_EVENTS["share"]`.
   - Screenshots: put two ants face to face in a headless run (a test helper or a small script in the scratchpad), then `SDL_VIDEODRIVER=dummy python3 main.py --screenshot` style captures at zoom 1 and 3 into `.screenshots/phase-9-block-1/`. Compare with the demo.
   - Tests: `tests/test_render.py` (an ant in a share gets one extra blit of the drop colour, and an empty ask gets none). `tests/test_director.py` (a `"share"` event can win a close-up).
   - Check: pyflakes, plus `timeout 300 python3 -m pytest -q tests/test_render.py tests/test_director.py`.
5. **Stats** (`colony.py`, `__init__.py`).
   - `shares`, `share_food`, `share_others`, `asks`, `crop_food`, `sharing`.
   - Tests: `tests/test_modules.py` and `tests/test_colony.py::test_stats`.
   - Check: pyflakes, plus `timeout 300 python3 -m pytest -q tests/test_modules.py tests/test_colony.py`.
6. **Live-save check, perf, docs** (`docs/decisions.md`, `docs/status.md`).
   - Live-save check (balance: hunger and food flow). Use a copy in the scratchpad of `/home/pi/farm-data.backup-2026-12-10-fix5` or a fresh copy of `save.json`. Never write `/home/pi/farm-data`. Run 3 colony days (2592 sim s) on 21a343f (fix 5, what runs live) and on the new code.
   - Record in a decisions row: workers, `deaths_hunger`, mean `hunger`, ants in task `"eat"` at the end, store `food`, `food_in_d`, `food_use_d`, foragers above ground, `shares`, `share_food`, `share_others`, `asks`, `crop_food`, and the books invariant at the end.
   - Expected: `share_others > 0`, deaths no higher than fix 5's, mean hunger no higher than fix 5's plus 0.05, and the books balance. If hunger rises beyond that, try `SHARE_AT = 0.25` once and record both. If it still rises, say so in status and stop for the owner.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, before and after, in the same row. Tick ms within the 10 percent noise.
   - Status and decisions rows for the build choices.

## Live-save check

Yes (step 6): the block changes how hunger is fed.

## Data model

Additive, save format 1.

- Ant: `crop` float (0.0), `share_t` float sim s (0.0), `share_food` bool (False), `asks` int (0).
- Colony: `share_acc` float (0.0), `shares` int (0), `share_food` float (0.0), `share_others` float (0.0), `asks` int (0).
- Stats: `shares`, `share_food`, `share_others`, `asks`, `crop_food`, `sharing`.
- Config: `SHARE_CHECK_S` 1.0, `SHARE_DX` 7, `SHARE_DY` 2, `SHARE_MIN` 0.002, `SHARE_AT` 0.15, `CROP_KEEP` 0.005, `SHARE_S` 3.0, `ASK_S` 1.0, `ASK_MAX` 2, and `CAM_EVENTS["share"]` (4.0, 60.0, 3).

## Effects on other areas

- Runner: none (new stats only).
- Performance: one pass per sim second over the ants below ground, dict buckets. At about 100 ants this is well under 1 ms. Perf before and after in step 6.
- Food books (phase 5): store, gate and brood cap unchanged. `food_in` now also counts food handed over by a forager on the way, so `food_in + food_over` per honeydew find is still `FOOD_LOAD`, minus what the forager ate itself (that goes to `food_in` and `food_used` alike).
- Lifecycle: ants in a share stand still for 3 sim s; hungry ants may be fed before they reach the store. Checked by the live-save run. The lifecycle check runs on CI.
- Director: one more close-up kind.

## Skills and rules the builder must load and keep

- CLAUDE.md: work on `dev`; plain commits with no attribution; no em dashes; light checks only on the step's test files; push `dev` at the end so CI runs the full suite.
- Ground rules (roadmap):
  - ants sense only what is next to them, and each ant chooses for itself;
  - no "queen brain";
  - stats from day one;
  - always on, low CPU, no memory growth.
- Saves: every new field read with a default (`state.py` `ANT_DEFAULTS`, `NOT_COORD`, colony `d.get`).
- Never write `/home/pi/farm-data`; the live-save check works on a scratch copy.

## Out of scope

- Nurses filling their crops at the store and feeding larvae and the queen from them (block 2).
- Prey fed to larvae (block 2).
- A real pantry chamber (owner, this planning session: moved to phase 10, which rebuilds digging).
- Repletes or store ants.

## Left out on purpose

- Seeds and prey bits shared: owner chose honeydew only. Solid food is not passed mouth to mouth.
- A share cooldown: recipients must be hungry, so food cannot bounce back.
- Antennae drawn touching: the sprite has no antenna frames. The drop and the still pose read clearly at zoom 2 to 3.
- A partner reference saved per ant: both ants just hold still for `share_t`, so a save in the middle of a share resumes without one.

## Decisions

- Look: option B, heads together and still with a 1-cell honeydew drop between the mouths (owner, 2026-12-10, `docs/design/phase-9-block-1.html`).
- Shared loads: honeydew only; seeds and prey bits go to the store as today (owner).
- Begging: yes; a hungry ant asks at most 2 nestmates it touches, even ones with nothing to give, then eats at the store (owner).
- Split: two blocks. Block 1 covers crops, sharing, begging and the director cut. Block 2 covers nurses feeding larvae and the queen from their crops, prey to larvae, and a tuning run (owner).
- Food store: the owner asked whether the store heap is real. Lasius niger keeps food in crops and has no pantry; granaries belong to harvester ants. This is from general knowledge, not yet checked at a source. The owner chose a real pantry chamber anyway, dug as the colony grows: added to phase 10 (nest digging). Block 1 keeps the heap in the founding chamber.

## Next steps

No blocking findings (round 2). Next: phase 9 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 9
```
```
pwsh scripts/run-block.ps1 -Phase "phase 9" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 9" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-9.log 2>&1 &
```
