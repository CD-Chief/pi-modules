# Phase 5 block 4: the colony counts the mouths on the way (food balance)

## Goal

The colony settles at about 60 workers without waves of starvation. Today laying reacts about 47 days too late.

The lifecycle run 48242319616 (dev at 356a216, seed 42, 2026-12-09) shows it:
- The colony grows on plenty of food until day 140. Food then drops to 0 at day 160 with 58 brood still on the way.
- Workers rise to 75, then starve: 82 of 261 born starved, up to 28 in 10 days, and 114 of 377 larvae died.
- The same wave comes back at days 260 and 340.
- Intake is steady at about 23 finds a day, so foraging is not the limit. Up to 52 foragers are out.

The causes:
1. The queen lays from her own reserve (up to 1.0, an egg costs 0.02). She can lay about 35 eggs after food stops coming in.
2. Nothing counts the brood already on the way. Each brood item will eat as a worker in about 3 to 47 days.
3. The colony store holds 1.0, about 2 days of use at 60 workers.

The fix:
- The queen lays only while the food coming in covers today's use plus what the brood on the way will eat once they are workers.
- A bigger store buffers bad spells.

Real colonies do the same: brood production follows the protein coming in.

## Done when

- **Food trend.** The colony keeps smoothed rates in food per colony day: `food_in_d` (food brought in) and `food_use_d` (food eaten by workers, fed to larvae and fed to the queen). Both are exponential moving averages over `FOOD_TREND_D` days, stepped on brood steps, starting at 0, and saved.
- **Laying gate.** In an open colony, `want_lay_open` also needs
  `food_in_d >= food_use_d + len(brood) * WORKER_DAY_COST + LAY_MARGIN_D`,
  with `WORKER_DAY_COST = MEAL_FOOD / STARVE_D` (derived, not a new number to tune).
  - It also needs `colony.food >= LAY_FOOD_MIN`.
  - The brood-per-nurse and safety rules stay. The queen's reserve rule stays as a lower bound.
  - While the nest is sealed (founding), nothing changes.
- **Store.** `FOOD_MAX` goes from 1.0 to 3.0. `FOOD_SPARE` (the queen fed only above it) is checked against the bigger store, so the queen is still fed in a healthy colony.
- **Stats.** `food_in_d`, `food_use_d`, `food_need_d` (the right-hand side of the gate), and `laying_ok` now including the food gate.
- **Tests.**
  - The gate opens and closes at its edge.
  - The brood on the way closes it: same intake and use, more brood, no laying.
  - The trend rates converge on a steady intake within about 3 × `FOOD_TREND_D` days.
  - Founding is untouched (`tests/test_opening.py`, `tests/test_claustral.py` pass).
  - Old saves load: the new fields are read with `.get` and default to 0.0.
- **Lifecycle.** A whole-life lifecycle run on CI (seed 42) passes `tools/lifecycle.py`. The builder cannot run it: the owner or the next session pushes and runs it. The numbers are planner values, and the fix round tunes them from that run.

## Numbers (planner values)

| What | Value | Constant |
| --- | --- | --- |
| Days the food trend smooths over | 5 | `FOOD_TREND_D` |
| Surplus kept before laying, food per day | 0.02 | `LAY_MARGIN_D` |
| Store at least this full to lay | 0.5 | `LAY_FOOD_MIN` |
| Colony store | 3.0 (was 1.0) | `FOOD_MAX` |

A rough check: at about 23 finds a day the intake is about 0.46 food a day.
- Workers alone eat 0.375 a day at 60 (0.00625 each).
- With 15 brood on the way, the need is about 0.375 + 0.094 + 0.02 ≈ 0.49, so laying pauses.
- At 50 workers and 10 brood the need is about 0.40, so laying goes on.

The colony should settle around 55 to 60 workers with a small brood, instead of growing past what it can feed.

## Steps

1. **Food trend.**
   - `Colony`: `food_in_d` and `food_use_d`. They are stepped where `food_in` and `food_used` are counted today: the brood step's feeding, worker meals and finds brought home.
   - Use one helper, `brood.trend(old, amount_per_step, days)`, an exponential moving average, so the rate is food per colony day.
   - Saved in `state.py`, read with `.get` (0.0).
   - Tests in a new `tests/test_food_trend.py`: convergence on a steady rate, the save round trip, and a block 7 save loads.
   - Check: pyflakes on the files, `python3 -m pytest -q tests/test_food_trend.py tests/test_state.py tests/test_resume.py`.
2. **The laying gate and the store.**
   - `brood.want_lay_open` takes the colony's rates and food (keep it a plain function; the colony passes the values).
   - The gate as in Done when. `FOOD_MAX` 3.0. New constants in `config.py` with comments.
   - `laying_ok` includes the gate.
   - Tests in `tests/test_level.py` and `tests/test_brood.py`: the edge, the brood on the way, the food minimum, and a sealed nest unaffected.
   - Fix tests that pinned `FOOD_MAX` 1.0, and say which in decisions.
   - Check: `python3 -m pytest -q tests/test_level.py tests/test_brood.py tests/test_opening.py tests/test_claustral.py tests/test_forage.py tests/test_nursing.py`.
3. **Stats and the store on screen.**
   - Stats `food_in_d`, `food_use_d`, `food_need_d` in `Colony.stats` and `AntFarm.stats`.
   - If the food store's drawing (phase 5 block 3) scales with `FOOD_MAX`, check that it still looks right at 3.0 with one screenshot in `.screenshots/phase-5-block-4/`.
   - Check: `python3 -m pytest -q tests/test_render.py tests/test_colony.py`.
4. **Docs.**
   - `docs/decisions.md`: the gate, the numbers, and why (the lifecycle run above).
   - `docs/status.md`, at most 500 words: the lifecycle run is waiting for a push, with the commands `git push origin dev` and `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`.
   - README: one line on how the colony limits itself.
   - The builder does not push. Commit.

## Data model

Additive; the save `FORMAT` stays 1.

- Colony: `food_in_d`, `food_use_d` (floats, food per colony day), read with `.get` (0.0).
- Stats: `food_in_d`, `food_use_d`, `food_need_d`.
- Config: `FOOD_TREND_D`, `LAY_MARGIN_D`, `LAY_FOOD_MIN` added; `FOOD_MAX` 3.0.

## Effects on other areas

- Runner, other modules: none.
- The live farm: none until it is updated (it runs block 6).
- Performance: two multiplications per brood step.

## Skills and rules the builder must load and keep

- CLAUDE.md: work on `dev`, plain commit messages with no attribution, no em dashes, light checks only, no push.
- Roadmap ground rules:
  - no pygame in the simulation modules;
  - colony choices through `decide()` and plain helpers;
  - stats for tuning;
  - old saves load.
- Every chance uses `colony.rng`.

## Out of scope

- Changing foraging, trails or the food sources (phase 5 blocks 1 to 3).
- Changing the lifecycle judge's thresholds.

## Left out on purpose

- **Making the queen's reserve smaller:** the gate makes the reserve irrelevant once the nest is open, and founding needs the reserve as it is.
- **Laying slowed in proportion to the surplus instead of a gate:** a gate with a margin is easier to test and tune. Proportional laying can come if the lifecycle run still waves.

## Decisions

- The owner asked for a balance block after the lifecycle run failed on starvation waves (2026-12-09).
- The fix: laying follows food intake against present use plus the brood on the way, and a store of 3.0. Planner.

## Next steps

Review round 2: no blocking findings. Push `dev` and start the lifecycle run (owner):

```
git push origin dev
```
```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```

Then the next block:

```
/clear
```
```
/model opus
```
```
/plan-next phase 5
```

Or unattended, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 5" -MaxBlocks 1 -OpusEffort medium
```

Or detached, stopping instead of asking:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 5" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-5-next.log 2>&1 &
```
