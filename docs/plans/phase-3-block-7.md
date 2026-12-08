# Phase 3 block 7: the colony levels off on its own, the mound wears down, the lifecycle check

## Goal

A grown colony settles at about 60 workers because food runs short, not because of hard caps. The hard caps go: `BROOD_MAX` (30 brood) and the `MAX_WORKERS` drop of pupae in `hatch`. Instead:
- workers cost more food;
- the queen is only fed while the colony has food to spare, so she lays less when food is short;
- she lays only while the brood is small enough for the nurses to care for.

A high safety limit (120 workers plus brood) stops her laying but never throws anything away. Nurses feed larvae in danger first and the oldest after, so a short-handed brood finishes growing instead of starving together. `--brood-speed` no longer shortens worker hunger or the queen's upkeep. The spoil mound wears down slowly (owner, 2026-12-08). `tools/lifecycle.py` judges a whole-life run of seed 42 on GitHub: it grows, levels off, has no hunger spiral, the queen dies, the colony ends and a new world starts. With that, phase 3 is done.

## Done when

- **Feeding order.** `brood.feed_order` puts larvae with hunger at or above `LARVA_DANGER` (0.5, where a death chance starts) first, hungriest first. All other larvae follow, oldest first. With 1 nurse and food kept at 1 (20 s days, 40 days, seeds 1 to 5): 8 larvae (`BROOD_PER_NURSE`) all pupate and none starve; 30 larvae, at least 1 pupates (block 6: none). Owner, 2026-12-08, after the build found the first bar (4 of 30) out of reach for one nurse feeding 4 at a time.
- **Hunger on the base day.** Worker hunger (`STARVE_D`) and the queen's upkeep (`QUEEN_UPKEEP_D`) count days of `C.LIFE_DAY_BASE`, not `C.LIFE_DAY_S`. With `--brood-speed 50`, a worker still takes 8 base days to starve. Brood stages, lifespans, laying, larval hunger and food supply keep `LIFE_DAY_S`.
- **Levelling off.**
  - `MEAL_FOOD` 0.01 becomes 0.05, so a worker costs about 0.006 food a colony day.
  - `feed_open` refills the queen's reserve only while `colony.food > FOOD_SPARE` (0.2).
  - `want_lay_open(queen, brood, nurses, workers)` needs all of:
    - `len(brood) < BROOD_PER_NURSE * max(1, nurses)` (8 per nurse);
    - `workers + len(brood) < COLONY_MAX` (120);
    - the reserve and day rules as now.
  - `BROOD_MAX` and `MAX_WORKERS` are removed, and `hatch` turns every pupa that comes out into a worker.
- **The mound wears down.** Every `SPOIL_WEAR_S` (120 sim s, about one grain every 2 minutes at speed 1), one spoil grain goes, at most one per step. The grain must meet all of these:
  - it is the top cell of a column, and it is `SPOIL`;
  - it lies above the old ground (`nest.ground[x]`);
  - its column is outside `nest.keep`;
  - no ant or item is in its column;
  - no grains are still falling (`colony.grains` empty).

  The highest such column goes first (lowest `surface[x]`, ties by `colony.rng`). The cell becomes `AIR` and `surface[x]` moves down to the next solid cell. The colony counts worn grains in `worn`. Natural ground (below `nest.ground`) never wears.
- **Stats.** `workers` (born workers, test workers left out), `born`, `worn`, `laying_ok` (1 when the brood and safety rules allow laying, else 0), in `Colony.stats` and `AntFarm.stats`.
- **The judge.** `tools/lifecycle.py STATS` judges the first colony's rows (`m_colony_n == 1`) and prints one line per check: PASS or FAIL, with its numbers. It exits 1 if any check fails, else 0. The window runs from colony day 250 to the queen's death; if that is under 60 days, the window check FAILs. Days are `m_queen_age_d`. The checks:
  1. **grows**: `m_peak` at least 40.
  2. **levels off**: mean `m_workers` over the window is 45 to 75, and the means of the two halves of the window differ by under 15 percent.
  3. **no hunger spiral**: `m_deaths_hunger` at most 10 percent of `m_born`; dead larvae at most 25 percent of `m_laid`; in the window, no 10-day span with more than 5 worker hunger deaths.
  4. **under the safety limit**: `m_workers` plus brood never reaches `COLONY_MAX`.
  5. **the queen dies of age**: a row has `m_queen == "dead"` and `m_queen_age_d >= m_queen_life_d - 1`.
  6. **the colony ends**: a row has `m_ended` true.
  7. **a new world starts**: any row has `m_colony_n == 2`.
- **CI.** The `lifecycle` job's `ticks` default goes from 1300000 to 6000000 (about 690 colony days at 0.1 sim s per tick). After the stats summary, the job runs `python3 tools/lifecycle.py life-data/antfarm/stats.jsonl`, and the job fails if the judge fails. The stats are still uploaded.
- **Pins and saves.**
  - The block 6 pin in `tests/test_nursing.py` is removed: the first nanitics are no longer forced to be nurses that never die. The test passes on seed 2 at the test pace.
  - Saves keep `wear_acc` and `worn` (read with `.get`). Block 6 and older saves load. A save made with brood over the old cap loads, and nothing is thrown away.
- **Founding** still works on seeds 1 to 3 (`tests/test_opening.py`, `tests/test_claustral.py`). Values changed by the new meal cost are adjusted, and the build says which.

## Numbers (planner values; the first CI run judges, the fix round tunes)

| What | Value | Constant |
| --- | --- | --- |
| Food per unit of worker hunger | 0.05 (was 0.01) | `MEAL_FOOD` |
| Colony food kept back before the queen is fed | 0.2 | `FOOD_SPARE` |
| Brood items per nurse before the queen pauses | 8 | `BROOD_PER_NURSE` |
| Safety limit, workers plus brood | 120 | `COLONY_MAX` |
| Larval hunger that counts as danger | 0.5 | `LARVA_DANGER` |
| Sim seconds per worn grain | 120 | `SPOIL_WEAR_S` |

Rough balance at 60 workers:
- **Cost:** about 0.42 food a colony day:
  - workers: 60 × 0.00625;
  - new workers: about 0.5 a day × 0.08 (egg plus larva);
  - the queen: 0.002.
- **Income:** the supply cap is 20 finds × 0.02 = 0.4 a day. The 150-day run collected about 12 finds a day with 3 to 5 foragers.

So growth should stall between about 50 and 65 workers. If the CI run lands outside 45 to 75, the fix round tunes `MEAL_FOOD` first, then `FOOD_SPARE`. Founding: 6 to 9 nanitics eating from her reserve for about a day before opening cost her about 0.05, and `FEED_MIN_RESERVE` still protects her.

## Steps

1. **Feeding order.**
   - `brood.py`: `LARVA_DANGER` in config. `feed_order` as in Done when, used by both the sealed queen and the nurses.
   - Tests in `tests/test_wellbeing.py`: 30 larvae with 1 nurse, as in Done when, on seeds 1 to 5. A larva in danger is fed before an older one that is not. `test_hungriest_first_keeps_the_oldest_alive` still passes, or is reworded and the build says how.
   - Check: pyflakes on the files, `python3 -m pytest -q tests/test_wellbeing.py tests/test_brood.py tests/test_claustral.py`.
2. **Hunger on the base day.**
   - `workers.py` (hunger) and `colony.py` (the queen's upkeep) use `C.LIFE_DAY_BASE`.
   - The test helpers that scale `STARVE_D` and `QUEEN_UPKEEP_D` to the 20 s day now patch `LIFE_DAY_BASE` with `LIFE_DAY_S`, or keep their scaling against the base day. Pick one, use it in `tests/test_opening.py`, `tests/test_claustral.py` and `tests/test_state.py`, and record it in decisions.
   - New test in `tests/test_hunger.py`: hunger rises the same per sim second with `LIFE_DAY_S` at 864 and at 864 / 50.
   - Check: `python3 -m pytest -q tests/test_hunger.py tests/test_death.py tests/test_queen_death.py tests/test_opening.py tests/test_claustral.py`.
3. **Levelling off without hard caps.**
   - `config.py`: `MEAL_FOOD` 0.05, `FOOD_SPARE`, `BROOD_PER_NURSE`, `COLONY_MAX`. Remove `BROOD_MAX` and `MAX_WORKERS`.
   - `brood.feed_open`: refill the queen only above `FOOD_SPARE`.
   - `want_lay_open` takes `nurses` and `workers` (the colony passes the counts it already makes). `hatch` loses the cap.
   - Tests in `tests/test_brood.py`: replace the `BROOD_MAX` test with the per-nurse rule and the safety limit, both at the edge.
   - New `tests/test_level.py`:
     - no refill at or below `FOOD_SPARE`, refill above it;
     - with food held at 0 the queen stops laying once her reserve reaches `LAY_MIN_RESERVE`;
     - `hatch` makes a worker for every pupa, even past 80 workers.
   - Remove the pin in `tests/test_nursing.py`. It must pass on seed 2 without it; if it does not, say so in status and keep it with a note, not a silent pin.
   - Check: `python3 -m pytest -q tests/test_level.py tests/test_brood.py tests/test_nursing.py tests/test_hunger.py tests/test_forage.py tests/test_opening.py`.
4. **The mound wears down.**
   - `Colony.wear_step(dt)` as in Done when, called from `Colony.update` after `settle`. Returns True when a cell changed, so the renderer redraws. It does nothing before the nest exists.
   - `colony.worn` and `colony.wear_acc` saved in `state.py` and read with `.get`.
   - New `tests/test_wear.py`, on a small built world:
     - only `SPOIL` above `nest.ground` goes, highest column first;
     - `surface[x]` follows the cell that is gone;
     - keep columns, natural ground and columns with an ant or item are never touched;
     - nothing wears while grains fall;
     - a mound of N grains is gone after N × `SPOIL_WEAR_S` with nobody digging;
     - same seed, same grains;
     - a save round trip keeps `worn` and the timer.
   - Check: `python3 -m pytest -q tests/test_wear.py tests/test_state.py tests/test_resume.py tests/test_spoil*.py` (whichever spoil tests exist).
5. **Stats and the judge.**
   - Stats `workers`, `born`, `worn`, `laying_ok` in `Colony.stats` and `AntFarm.stats`.
   - New `tools/lifecycle.py`: standard library only, like `tools/stats.py`; checks as in Done when; thresholds as named constants at the top of the file.
   - New `tests/test_lifecycle_tool.py`, on small hand-made stats files: a good run passes. Each of these fails its own check:
     - never grows;
     - keeps growing (the halves differ);
     - a hunger spiral;
     - reaches the safety limit;
     - the queen never dies;
     - never ends;
     - no second colony;
     - a window under 60 days.
   - Check: `python3 -m pytest -q tests/test_lifecycle_tool.py tests/test_state.py`, and pyflakes on `tools/`.
6. **CI.**
   - `.github/workflows/checks.yml`, lifecycle job: `ticks` default 6000000. A step `python3 tools/lifecycle.py life-data/antfarm/stats.jsonl` after the summary. The upload step keeps `if: always()`.
   - The builder does not push. Status gives the push and the run command: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`.
   - Check: by eye against the soak job; the push runs it.
7. **Docs.**
   - `docs/decisions.md`: owner rows (below) and what the build decides.
   - `docs/status.md`: the run is waiting; the old caps are gone; how the colony now levels off.
   - README: how the colony levels off, the safety limit, the mound wearing down, the lifecycle check and how to run it.
   - `docs/owner-todo.md`: watch the mound shrink on the Pi; update `/home/pi/farm-live` after a backup of `/home/pi/farm-data`.
   - Commit.

## Data model

Additive; the save `FORMAT` stays 1.

- Colony: `worn` (int), `wear_acc` (float, sim s), read with `.get` (0, 0.0).
- Stats: `workers`, `born`, `worn`, `laying_ok`.
- World cells: worn `SPOIL` cells become `AIR`, and `surface` changes with them. Both are already saved.
- Config: `BROOD_MAX` and `MAX_WORKERS` removed. `MEAL_FOOD`, `FOOD_SPARE`, `BROOD_PER_NURSE`, `COLONY_MAX`, `LARVA_DANGER` and `SPOIL_WEAR_S` added or changed.

## Effects on other areas

- Runner and other modules: none.
- CI: the manual lifecycle job runs about 4.6 times longer (6,000,000 ticks, limit 180 minutes) and can now fail. Push and nightly runs are unchanged.
- Performance:
  - Up to about 60 workers on the Pi, against 25 today. The soak already runs 50 test workers, so this is within what it covers.
  - Wear changes one cell every 2 minutes. Nav rebuilds are already rate-limited by `NAV_REBUILD_S`, so the cost is below that of digging.
  - Watch `top` on the Pi once a grown colony exists (owner to-do).
- The live farm: after the update a resumed colony starts paying the new meal cost. Food is at its cap, so it has room.

## Skills and rules the builder must load and keep

- CLAUDE.md: work on `dev`, plain commit messages with no attribution, no em dashes, light checks only. Long runs go to GitHub Actions, not the Pi; the builder does not push.
- Roadmap ground rules:
  - no pygame in the simulation modules;
  - each ant decides from its own state;
  - colony choices go through `decide()` and plain helpers;
  - stats for tuning;
  - old saves load.
- Every chance uses `colony.rng`, never the `random` module.

## Out of scope

- Rain washing the mound (phase 6; it replaces this wear).
- Food from pheromone trails and real food sources (phase 4); the find supply stays the stopgap.
- Faster tests (owner: later).
- Changing how refuse rots (owner: keep as is).

## Left out on purpose

- **Per-grain age for "oldest first":** settled grains are plain world cells with no age. Wearing the highest point first shrinks the mound the same way, with nothing new to save. The roadmap wording is corrected to match.
- **A demo page:** nothing new is drawn. Worn cells simply turn to air, and the end card is unchanged.
- **A level-off rule tied to a target number:** the colony settles where food intake meets its cost. 60 is where the numbers point, not a rule.
- **Laying that speeds up again with rich food:** the reserve refill already restores laying. A second control would make tuning harder.

## Decisions

- Grown size about 60 workers. Owner, 2026-12-08.
- A safety limit of 120 workers plus brood stops laying and never throws anything away; the judge fails if a run reaches it. Owner.
- The lifecycle check runs the whole life of seed 42: about 6,000,000 ticks, the queen dies (408 days), the colony ends, and a new world starts. Owner.
- The mound wears one grain every 2 minutes, highest point first. Owner. A 530-grain mound clears in about 18 hours.
- Refuse rotting stays as it is. Owner, 2026-12-08.
- The colony levels off through food (meal cost, the queen fed only above a spare) and nurses (brood per nurse), with no hard caps. Planner, from the block 6 plan's next block and the 150-day run (33 workers, food at its cap, up to 24 idle: food was never short).
- Feeding order: danger first, then oldest. Planner, from block 6 review finding 1.
- After the review: phase 3 is done and `dev` is merged into `main` once the lifecycle run passes.

## Next blocks

- Phase 3 done after this block's review and a passing lifecycle run; merge `dev` into `main`.
- Phase 4: foraging and pheromones (`docs/roadmap.md`).
- Later (owner): faster tests.

## Next steps

Reviewed, round 1: no blocking findings (one minor can wait, see `docs/plans/phase-3-block-7-review.md`). Phase 3 is done once the lifecycle run passes. Push `dev` and start the run (about 3 hours):

```
git push origin dev
```
```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```
```
gh run watch $(gh run list --workflow checks.yml --branch dev --limit 1 --json databaseId -q '.[0].databaseId')
```

If the judge fails a check, tune as the plan's Numbers say (`MEAL_FOOD` first, then `FOOD_SPARE`) before merging. When it passes and the push checks are green, merge `dev` into `main`:

```
git checkout main
```
```
git merge --no-ff dev -m "Merge dev into main"
```
```
git push origin main
```
```
git checkout dev
```

Then plan the action camera, next after phase 3 (roadmap, owner 2026-12-08):

```
/clear
```
```
/model opus
```
```
/plan-next action camera
```

Or plan, build, review and fix it unattended, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "action camera" -MaxBlocks 1
```

Or detached, stopping instead of asking:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "action camera" -MaxBlocks 1 -NoQuestions > .run-block/action-camera.log 2>&1 &
```
