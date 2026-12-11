# Phase 9 block 2: a slower growth ramp, nurses feed larvae and the queen from their crops

## Why

- Goal: two owner asks (2026-12-11).
  - The colony grew too fast after the founding: "a boom after".
  - Food passes mouth to mouth inside the nest: nurses fill their crops at the store and feed the larvae and the queen, so feeding shows on screen (roadmap phase 9, block 2).
- Evidence, the old live colony (`stats.jsonl`, `docs/live-farm.md`):
  - 6 workers at colony day 60, 58 at day 172 (about one real day at 14.4 real minutes a colony day), a peak of about 70, then 46 to 55 as deaths of age caught up.
  - The binding limit is the brood cap in `brood_ok`: `BROOD_PER_WORKER * workers + BROOD_BASE` (0.4 W + 8). With about 47 days from egg to worker, growth is about W' = (0.4 W + 8) / 47, which gives about 47 workers by day 172 from 6 at day 60, close to what the farm did.
  - The founding (first clutch, nanitics) uses its own rules (`want_lay`), and the owner likes its pace.
- Today feeding is abstract. `brood.feed_open` feeds `NURSE_LARVAE` larvae per nurse from `colony.food` wherever the nurses are, and refills the queen's reserve from the store at `QUEEN_FEED_D`. Nothing shows it.
- Real ants: *Lasius niger* grows exponentially in its early ("ergonomic") stage ([AntWiki, Colony Foundation](https://antwiki.org/wiki/Colony_Foundation)). A first-year worker count was not found at a source, so the target below is the owner's choice for the screen, not a measured figure. Workers feed larvae and the queen by trophallaxis.
- Alternative for growth: seasons with a winter pause (parked on the roadmap, owner 2026-12-11). Alternative for feeding: keep it abstract and only draw nurses at the pile. Rejected: the owner asked for food to really pass mouth to mouth.
- Risk:
  - Larvae starve if nurses spend too much time walking. Covered by `FEED_BOOST` and a live-save check against fix 2.
  - The queen starves if no nurse brings food. Covered by the queen in the nurse stimulus and a test.
  - The lifecycle judge fails because the colony levels lower. Covered by a ramp that reaches full strength at `RAMP_N` workers, and the CI lifecycle run.
- How we will know: tests for the ramp, the fill, the feeding hold, the queen fed and the stimulus. Growth runs show 20 to 30 workers at day 170. The live-save check shows larval deaths and larval hunger no worse than fix 2's.

## Goal

While the colony is small, it allows less brood, ramping to today's allowance at `RAMP_N` workers, so growth after the founding is a steady climb, not a boom. Nurses fill their crops at the store, walk to the brood pile and feed larvae there, standing still with a drop at the mouth. A nurse with crop left goes to the queen and feeds her face to face. All larval and queen food in an open nest comes from nurse crops.

## Done when

- Growth ramp:
  - `brood_ok` uses `cap = (BROOD_PER_WORKER * workers + BROOD_BASE) * ramp(workers)`, where `ramp(w) = RAMP_MIN + (1 - RAMP_MIN) * min(1, w / RAMP_N)`. Start with `RAMP_MIN` 0.5 and `RAMP_N` 40 (config values with comments).
  - The nurse and `COLONY_MAX` rules stay. The founding (`want_lay`, sealed phase) is unchanged.
  - Tests in `tests/test_level.py` (it holds the `brood_ok` and `feed_open` tests): `ramp(0) == RAMP_MIN`, `ramp(RAMP_N) == 1`, and the cap at 6 workers is lower than before.
- Growth check: headless runs at the real pace, seeds 42 and 7, to colony day 200:
  - Command: `SDL_VIDEODRIVER=dummy python3 main.py --seed S --new-world --persist --ticks 1750000 --speed 1000 --data-dir <scratch>/S`, both seeds in parallel in the background. Wait on their PIDs.
  - Read `m_workers` against `m_queen_age_d` from each `stats.jsonl`.
  - Target: workers at day 170 between 20 and 30 for both seeds, and the founding's first nanitic day within 2 days of the old code's on the same seed. Run the old code (8939346) on one seed for that comparison.
  - If outside the target, change `RAMP_MIN` once (0.35 if too many, 0.65 if too few) and run again. Record every run.
- Nurses fill their crops:
  - A nurse whose crop is below `SHARE_MIN`, with hungry larvae or a hungry queen, goes to the store (the founding chamber, `chamber_field`) in a new task `fill`. There it takes `min(NURSE_CROP, colony.food)` into `a.crop`. `NURSE_CROP` is 0.02, the same as `FOOD_LOAD`.
  - The food leaves `colony.food` and is counted the way block 1 counts crop food (`food_used` when fed out; the books balance, with a test).
  - With the store empty, the nurse tends as today.
- Feeding at the pile:
  - A nurse with crop goes to pile 0 (task `pile`, as today), then task `feed`.
  - In `feed`, it does holds: each hold sets `share_t = SHARE_S` and `share_food = True`, so the block 1 drop shows at its head and the nurse stands still. It faces the pile anchor between holds, then waits `TEND_S`.
  - In `brood.step`, each worker in task `feed` with crop feeds up to `NURSE_LARVAE` larvae in `feed_order`. It uses `feed_one(b, days * FEED_BOOST)`, at cost `FEED_COST_D * days * FEED_BOOST * share`, taken from its crop. `FEED_BOOST` starts at 2.0, because nurses are at the pile only part of the time.
  - `feed_open` no longer feeds from `colony.food`.
  - A nurse leaves `feed` when its crop is empty (to `fill`), when no larva is hungry, or after `FEED_MAX_S` (60 s). After that it takes a pupa to move as today (`_take_pupa`), or goes on to the queen.
- The queen fed:
  - A nurse with crop of at least `SHARE_MIN`, when `queen.reserve < QUEEN_FEED_AT` (0.9), goes to the queen in task `queen`. It seeks a nav field to her cell, keyed by `("queen", x, y)`, so it is rebuilt only when she moves.
  - Within `SHARE_DX` and `SHARE_DY` of her, it gives `min(crop, QUEEN_MEAL, 1 - reserve)` (`QUEEN_MEAL` 0.02). Both stand for `SHARE_S`, facing each other with the drop, using `share._hold` or the same fields. If the queen does not keep `share_t`, she is held by her own timer.
  - The abstract queen refill in `feed_open` (`QUEEN_FEED_D`, `FOOD_SPARE`) is removed. A nurse fills a crop for the queen only while `colony.food > FOOD_SPARE`, so the store keeps a little back for the larvae.
- The nurse stimulus in `roles.decide` becomes `max(the larvae term today, (QUEEN_FEED_AT - reserve) / QUEEN_FEED_AT)` while the nest is open, so a hungry queen draws nurses even with no larvae.
- Tests in `tests/test_nurse_feed.py`:
  - A nurse with an empty crop fills at the store (store down, crop up).
  - A nurse with crop at the pile feeds a hungry larva (fed up, crop down, `share_t > 0`).
  - With the store empty, larvae are not fed from nowhere.
  - A queen at reserve 0.5 gets food from a nurse.
  - The stimulus with no larvae and a hungry queen is above 0.
  - The books balance over 2000 sim s of an opened colony, as in block 1's test.
- Camera: `CAM_EVENTS["feed"]` (weight 3.0, decay 60, merge 2), emitted when a nurse starts a feeding hold at the pile or with the queen, at most once per nurse per `feed` task.
- Stats: `nurse_feeds` (larval feeding holds, cumulative), `queen_feeds` (holds with the queen, cumulative) and `nurse_food` (food passed from nurse crops, cumulative). They are in the colony stats, passed through `stats()` in `modules/antfarm/__init__.py`, saved (colony, default 0), with asserts in `tests/test_modules.py` and the stat key lists.
- Save: no new ant fields (`crop`, `share_t`, `share_food` exist). The new task names are saved as strings like any task, and a loaded ant in `fill`, `feed` or `queen` resumes. A fix 2 save loads and runs (test).
- Live-save check on a copy of `/home/pi/farm-data.backup-2026-12-11-before-new/antfarm/save.final.json` (the old colony, 72 ants, with brood; never write to `/home/pi/farm-data`). Run 2592 sim s at dt 0.1 on 8939346 (fix 2) and on the new code. Record in one decisions row:
  - workers, hunger deaths, mean worker hunger
  - eggs, larvae and pupae at the end; `dead_larvae`; mean and max `larva_hunger`
  - queen reserve (min and at the end)
  - store, `food_in_d`, `food_use_d`
  - `nurse_feeds`, `queen_feeds`, `nurse_food`, nurses (mean)
  - nav ms and builds, tick mean and max
- Expected: `dead_larvae` no higher than fix 2's plus 1, mean `larva_hunger` no more than 0.05 above fix 2's, the queen's reserve never below `LAY_MIN_RESERVE` + 0.1, and the books error under 1e-9.
- If larvae do worse, raise `FEED_BOOST` to 3.0 once and record both. If they still do worse, say so in status and stop for the owner.
- Screenshot: one capture at zoom 3 of a nurse feeding at the pile, into `.screenshots/phase-9-block-2/`.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, before and after, with the numbers in the decisions row.
- CI lifecycle: after the push, start the whole-life run with `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`, and note its run id in status. The review reads the result if it has finished. The judge (`tools/lifecycle.py`: peak at least 40, a mean of 45 to 75 from day 250) must pass. If it fails only on the levels, say so for the owner rather than retuning the ramp past the growth target.
- Light checks pass on each step's test files, and the full suite passes on CI after the push.

## Steps

1. Growth ramp (`modules/antfarm/config.py`, `modules/antfarm/brood.py`, `tests/test_level.py`).
   - `RAMP_MIN`, `RAMP_N`, `ramp()` and the cap as in Done when.
   - Tests as in Done when.
   - Start the growth runs in the background now, and read them in step 6.
   - Check: `timeout 300 python3 -m pytest -q tests/test_level.py`, then pyflakes on `modules/antfarm`.

2. Nurses fill their crops (`modules/antfarm/config.py`, `modules/antfarm/workers.py`, `tests/test_nurse_feed.py`).
   - Task `fill` and `NURSE_CROP`, with the accounting as in Done when.
   - The nurse flow: an empty crop leads to `fill`, then `pile`, then `feed`; tend as today with the store empty.
   - Tests: the fill, and the empty store.
   - Check: `timeout 300 python3 -m pytest -q tests/test_nurse_feed.py`, then pyflakes on `modules/antfarm`.

3. Feeding at the pile (`modules/antfarm/config.py`, `modules/antfarm/brood.py`, `modules/antfarm/workers.py`, `tests/test_nurse_feed.py`, `tests/test_level.py`).
   - Task `feed` with holds; `FEED_BOOST`, `FEED_MAX_S`; feeding from crops in `brood.step`; larvae no longer fed from `colony.food`.
   - Existing `feed_open` tests keep their intent: larvae get fed when nurses have food. Say in the commit which ones changed.
   - Check: `timeout 300 python3 -m pytest -q tests/test_nurse_feed.py tests/test_level.py`, then pyflakes on `modules/antfarm`.

4. The queen fed by nurses (`modules/antfarm/config.py`, `modules/antfarm/workers.py`, `modules/antfarm/brood.py`, `modules/antfarm/roles.py`, `tests/test_nurse_feed.py`, `tests/test_roles.py`).
   - Task `queen`, `QUEEN_FEED_AT`, `QUEEN_MEAL`, the nav field to her cell; remove the abstract refill; the nurse stimulus.
   - Tests as in Done when.
   - Check: `timeout 300 python3 -m pytest -q tests/test_nurse_feed.py tests/test_roles.py`, then pyflakes on `modules/antfarm`.

5. Camera event, stats, save (`modules/antfarm/config.py`, `modules/antfarm/colony.py`, `modules/antfarm/state.py`, `modules/antfarm/__init__.py`, `tests/test_modules.py`, `tests/test_state.py`).
   - `CAM_EVENTS["feed"]`, the three stats, saved; a fix 2 save loads.
   - Check: `timeout 300 python3 -m pytest -q tests/test_modules.py tests/test_state.py`, then pyflakes on `modules/antfarm`.

6. Checks and docs (`docs/decisions.md`, `docs/status.md`).
   - Read the growth runs and tune once if needed.
   - The live-save check, the screenshot, perf.
   - One decisions row for growth and one for feeding, with the numbers.
   - Status: the block, its numbers, the lifecycle run id. The live farm is on 8939346 with a new world (2026-12-11), and needs this block deployed after review, while the colony is still young.
   - Check: pyflakes on `modules/antfarm`. Then push `dev`, and start the CI lifecycle run.

## Data model

- Colony, saved and additive: `nurse_feeds`, `queen_feeds` (int, default 0) and `nurse_food` (float, default 0.0). There are no new ant fields, and save format stays 1.
- New tasks: `fill`, `feed`, `queen`.
- New config: `RAMP_MIN`, `RAMP_N`, `NURSE_CROP`, `FEED_BOOST`, `FEED_MAX_S`, `QUEEN_FEED_AT`, `QUEEN_MEAL` and `CAM_EVENTS["feed"]`.
- Removed from use: `QUEEN_FEED_D`. Delete it if nothing else reads it.
- New stats: `nurse_feeds`, `queen_feeds`, `nurse_food`.

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU:
  - The feeding loop in `brood.step` runs over workers in task `feed` (a few) instead of over nurses.
  - The queen nav field is rebuilt when she moves a cell (she rests most of the time).
  - The live-save check records nav ms.
- Founding chamber traffic: nurses walk between the store and pile 0, both in the founding chamber, so it is busier until phase 10 adds room.
- Lifecycle: the colony grows more slowly early. The level from day 250 should be unchanged, and the CI run checks it.
- Phase 9 block 1 sharing: nurses with crop may also be asked by hungry nestmates in the contact pass, as any ant with crop. That is fine and realistic.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on the dev branch, light checks only, plain commits with no attribution, no em dashes.
- Ground rules in `docs/roadmap.md`: ants act on what is near them, and CPU stays low.
- Block 1's books: every unit of food is counted once in `food_in` and once in `food_used` (see `share.transfer`, `fill_crop` and the books test).
- Waiting for a run: never `until ! pgrep -f "<pattern>"`. Run tests in the foreground with `timeout`, and wait on the background growth runs by PID.

## Out of scope

Block 3 (owner, 2026-12-11, the split):
- prey fed to larvae
- brood kept in clear piles by stage
- the queen walking in her chamber with a few workers tending her (with a demo)

Also out of scope:
- Seasons (parked).
- A bigger nest (phase 10).

## Left out on purpose

- A slower laying schedule (`LAY_OPEN_D`): the brood cap, not the queen's pace, limits growth (see Why).
- Feeding larvae in piles other than 0: larvae are only in pile 0; pupae are the ones moved.
- A retinue around the queen: block 3, with the queen walking.

## Decisions

- Block 2 split: growth ramp and crop feeding now; prey, piles and the queen walking in block 3 (owner, 2026-12-11).
- Growth target: roughly 20 to 30 workers by colony day 170, the same 50 to 70 later; the founding pace kept (owner, 2026-12-11, option 1 of 2: ramp now, seasons parked).
- Ramp on the brood cap, not on the laying pace (planner, from the growth sum in Why).
- All larval and queen food in an open nest comes from nurse crops (planner, from the owner's ask for real mouth-to-mouth feeding).
- The feeding drop reuses block 1's option B (owner's earlier choice), so there is no new demo for this block.
- The live farm started a new world on 2026-12-11 and runs fix 2 (8939346); this block is deployed after review, while the colony is young (owner).

## Next steps

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-9-block-2.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-9-block-2.md -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-9-block-2.md -OpusEffort medium -NoQuestions > .run-block/phase-9-block-2.log 2>&1 &
```
