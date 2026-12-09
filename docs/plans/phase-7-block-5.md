# Phase 7 block 5: three tests that fail on CI

Light plan

## Goal

The full suite passes on GitHub again. Run 48242329789 (dev at 356a216, 2026-12-09) failed 3 of 731 tests. All three are test faults, not game faults. The causes were found by hand while planning:

1. **`tests/test_director.py::test_module_back_to_auto_heads_for_director_target`.** `load_module("antfarm", {"seed": 4})` builds `Weather` with no fixed weather, so it follows the simulated day plan for today's real date. On 2026-12-09 that is rain, so the director picks the `storm` event over the test's `arrive`. With `weather_fixed: "clear"` it passes. Any test that loads the module without fixing the weather depends on the date the same way.
2. **`tests/test_rooms.py::test_diggers_dig_the_room[1]`.** A pupa hatches during the loop (seed 1, t 176.5 s, born 7). A new worker starts `idle` with `role_t` 0 by design (`Colony.hatch`) and picks its role on its next update. The test asserts `role == "dig"` for every worker on every tick, new ones included.
3. **`tests/test_live_weather.py::test_source_change_logs`.** It fails only after `tests/test_applog.py` has run: `python3 -m pytest -q tests/test_applog.py tests/test_live_weather.py` fails, while the file alone passes. `runner/applog` sets `propagate = False` on the `farm` logger, and `clear_farm_log` in `tests/conftest.py` removes the handlers but leaves that flag, so `caplog` sees nothing.

Evidence: CI log of run 48242329789; local reruns 2026-12-09. Alternative considered: making the game wait for a role at hatch. Rejected, because `idle` at hatch is intended and the fault is in the test. Risk: low, since only tests change. How we will know: the push run passes the full suite.

## Done when

- The three tests pass alone, in the order `tests/test_applog.py tests/test_live_weather.py`, and on the CI push run.
- No test that loads the antfarm module depends on today's date: each one passes `weather_fixed` (`"clear"` unless the test is about weather), or uses the weather tests' own setup.

## Steps

1. **Weather fixed in module tests.**
   - Every `load_module("antfarm", ...)` call in `tests/` gets `"weather_fixed": "clear"`, except in tests that are about the weather and set it themselves. Find them with `grep -rn load_module tests`.
   - Check: `python3 -m pytest -q tests/test_director.py` plus each other file changed.
2. **Digger test checks the original diggers.**
   - `tests/test_rooms.py::test_diggers_dig_the_room` records the workers present at the start and asserts `role == "dig"` only for those.
   - Add a short comment: hatchlings start idle by design.
   - Check: `python3 -m pytest -q tests/test_rooms.py`.
3. **The farm logger reset between tests.**
   - `clear_farm_log` in `tests/conftest.py` also sets `propagate = True` and the level back to `logging.NOTSET` on the `farm` logger, before and after every test.
   - Check: `python3 -m pytest -q tests/test_applog.py tests/test_live_weather.py tests/test_appliance.py tests/test_health.py`.
   - Then rewrite `docs/status.md` to its 500-word limit (it grew to about 2,200 words overnight). Keep where we are, the lifecycle run, the open owner decisions, the saved-data summary and what has not been run. Move block-by-block detail to `docs/decisions.md` only if it is not there already. Say the failures are fixed in tests, and that CI confirms on the next push. The builder does not push. Commit each step separately.

## Data model

None.

## Effects on other areas

None. Only tests change.

## Skills and rules the builder must load and keep

- CLAUDE.md: work on `dev`, plain commit messages with no attribution, no em dashes, light checks only, no push.

## Out of scope

- The lifecycle check (run 48242319616) and any balance change it calls for.
- Merging into `main`.

## Left out on purpose

- Making `Weather` take a date source for tests: fixing the weather per test is enough, and the weather tests already control their own time.

## Next steps

Build this block:

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-7-block-5.md
```

Or run build, review and fix unattended, in the terminal:

```
pwsh scripts/run-block.ps1 docs/plans/phase-7-block-5.md -OpusEffort medium
```

Or detached, stopping instead of asking:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-7-block-5.md -OpusEffort medium -NoQuestions > .run-block/phase-7-block-5.log 2>&1 &
```
