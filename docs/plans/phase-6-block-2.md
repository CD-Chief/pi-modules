# Phase 6 block 2: multi-day health judge

Phase 6 (appliance) in two blocks:
- Block 1 (`docs/plans/phase-6-block-1.md`, reviewed): systemd user service, restart on any exit, `farm.log`, `cpu_pct` in stats, install scripts.
- Block 2 (this plan): `swap_mb` in stats and `tools/health.py`, which judges a multi-day run on the device from `stats.jsonl` and `farm.log`. Last block of phase 6. Then the owner installs the service, runs the farm 3 days and runs the judge; a passing judge plus the block 1 device checks close the phase.

## Why

- Goal: one command that says whether the last 3 days on the device were healthy: memory flat, CPU light, frames on time, no crash, no unexplained restart, no gap.
- Evidence: `tools/soak.py` judges a fast headless run by sim time and fails on a restart-free curve only; it knows nothing of wall days, restarts or the log. The live farm's `stats.jsonl` (2026-12-07 to 2026-12-09) shows `rss_mb` 128, then 83, then 39 while `objects` stays near 39,200: RSS falls when the Pi swaps the farm out under memory pressure (VS Code, Claude sessions), so RSS alone can hide a leak or fake a drop. `/proc/self/status` `VmSwap` gives the swapped part; RSS plus swap is the real footprint. The same file shows `sim_time` falling back to 7,920 after a hand restart (it counts this process's ticks): a restart is visible in stats as `sim_time` going down.
- Alternative: extend `tools/soak.py`. It is pinned by CI and judges sim time with fixed first and last quarters; a wall-time judge with restarts and a log is a different job, so a new tool that reuses `soak.load` for the rotated parts.
- Risk: limits set by guess fail a healthy farm or pass a slow leak. They are provisional (overnight); the tool prints every measured value so the owner can move a limit after the first real run.
- How we will know: unit tests on hand-made stats and log files (flat, leaking, swapping, crash, kill, gap, too short); the owner's 3 day run.

## Done when

- Every stats record carries `swap_mb` (the process's `VmSwap` in MB, rounded to 0.01; 0.0 when unreadable). Tests pin it.
- `python3 tools/health.py DATA_DIR [--module antfarm] [--since ISO] [--min-days 3]` reads `DATA_DIR/<module>/stats.jsonl` (rotated parts first) and `DATA_DIR/farm.log` (`.2`, `.1`, then `farm.log`), prints one `PASS` or `FAIL` line per check with the measured values, and exits 0 (all pass), 1 (any fail) or 2 (no stats, or the records cover less than `--min-days` wall days after `--since`).
- Checks: memory slope, peak footprint, objects slope, CPU, frame rate, gaps, crashes, unclean starts (limits below). Tests cover a pass and a fail for each, plus too short and `--since`.
- `docs/owner-todo.md` holds the 3 day run steps with the exact judge command; `docs/live-farm.md` names the tool.
- Light checks pass (pyflakes, py_compile, the named tests).

## Steps

1. `swap_mb` in stats (`runner/telemetry.py`, `tests/test_telemetry.py`).
   - `swap_mb(path="/proc/self/status")`: read the `VmSwap:` line (kB), return `round(kb / 1024, 2)`; any `OSError`, `ValueError` or a missing line gives 0.0.
   - `build_record` adds `"swap_mb": swap_mb()` right after `rss_mb`.
   - Tests: `swap_mb` on a tmp file with `VmSwap:\t  2048 kB` gives 2.0; a file without the line and a missing path give 0.0; a built record has `swap_mb` as a float.
   - Check: `python3 -m pytest -q tests/test_telemetry.py tests/test_recorder.py tests/test_soak.py`, pyflakes on `runner tests/test_telemetry.py`.

2. Stats checks (`tools/health.py`, `tests/test_health.py`).
   - Standard library only. `sys.path` holds `tools/` when run as a script, so `from soak import load` reads the rotated stats parts in order (tests insert `tools/` like `tests/test_soak.py`).
   - Constants at the top, each with a comment:
     `MIN_DAYS = 3.0`, `WARMUP_H = 1.0` (first hour of each run left out of slopes), `MIN_SEG_H = 12.0` (runs shorter than this get no slope), `MEM_SLOPE_MB_D = 4.0`, `MEM_PEAK_MB = 300.0` (three quarters of `MemoryMax=400M`), `OBJ_SLOPE_D = 1000.0`, `CPU_MEDIAN = 25.0`, `CPU_P95 = 50.0` (percent of one core), `FPS_MEDIAN = 13.0` (target 15), `GAP_S = 300.0` (a step longer than this is a gap), `GAP_MAX_S = 600.0`.
   - `rows(recs, since)`: records with a parseable `wall_time` (`datetime.fromisoformat`), at or after `since`, each given `t` (the datetime). Records without `wall_time` are skipped.
   - `segments(rows)`: split where `sim_time` goes down (a new process). Each segment is one run.
   - `slope_per_day(points)`: least squares over `(hours, value)` points, returned per 24 h; fewer than 2 points or zero spread gives 0.0.
   - `checks(rows)` returns `[(name, ok, detail)]`, in the style of `tools/lifecycle.py`:
     - "memory slope": footprint `rss_mb + swap_mb` (`.get(..., 0)`), per segment at least `MIN_SEG_H` long, points after its first `WARMUP_H`; worst slope at most `MEM_SLOPE_MB_D` MB a day. Detail names each slope, and says "swap_mb missing, rss only" when no row has `swap_mb`. No segment long enough: FAIL "no run of 12 h".
     - "memory peak": largest footprint at most `MEM_PEAK_MB`.
     - "objects slope": same segments and warmup, `objects`, at most `OBJ_SLOPE_D` a day.
     - "cpu": median and 95th percentile (`statistics.quantiles(n=20)[-1]`, or the max when fewer than 20 rows) of `cpu_pct` over rows that have it; FAIL "no cpu_pct" when none.
     - "frame rate": median `fps` over rows with `fps > 0` at least `FPS_MEDIAN`; FAIL "no live rows" when none.
     - "gaps": consecutive rows (across segments) more than `GAP_S` apart are gaps; a negative step (clock change) is not. FAIL if any gap exceeds `GAP_MAX_S`. Detail: count, longest, total minutes, number of runs (segments).
   - `main(argv)`: argparse as in Done when; `--since` parsed with `fromisoformat` (bad value: argparse error); missing stats file prints "no stats at PATH" and returns 2; span (last `t` minus first `t`) under `--min-days` prints "too short: X days (need Y)" and the checks anyway, returns 2. Prints `PASS`/`FAIL name: detail` lines, then a summary line `days D, runs R`.
   - Tests (`tests/test_health.py`, hand-made records 60 s apart written into `tmp_path/antfarm/stats.jsonl`; a helper builds N hours of rows with given `rss_mb`, `swap_mb`, `objects`, `cpu_pct`, `fps` functions): flat 3 days passes every stats check; RSS growing 10 MB a day fails "memory slope"; RSS falling while `swap_mb` rises by the same amount passes (swap is counted); a 400 MB footprint fails "memory peak"; objects growing 3000 a day fails; `cpu_pct` 40 fails; fps 10 fails; a 20 minute hole fails "gaps", a 2 minute hole passes; a `sim_time` drop makes two runs and slopes are per run (a restart that resets RSS to a lower value does not count as a fall or a rise); `main` returns 2 on 1 day with `--min-days 3`, 2 on a missing file, 0 on 3 flat days; `--since` drops the earlier rows (a leaking first day before `--since` passes).
   - Check: `python3 -m pytest -q tests/test_health.py tests/test_soak.py`, pyflakes on `tools/health.py tests/test_health.py`.

3. Log checks (`tools/health.py`, `tests/test_health.py`).
   - `log_events(data_dir, since)`: read `farm.log.2`, `farm.log.1`, `farm.log` (those present, oldest first; Python's `RotatingFileHandler` names them `farm.log.1` and up). A line whose first 19 characters parse with `datetime.fromisoformat` starts an event; keep `(t, kind)` with kind `start` (message starts `start `), `stop` (`stop `), `crash` (`crash`); other lines (traceback text) are skipped. Drop events before `since`.
   - Checks added to the list:
     - "crashes": no `crash` event. Detail: count and the time of the first.
     - "unclean starts": a `start` with an earlier `start` and no `stop` or `crash` between them is unclean (kill, memory cap, power loss). None allowed. Detail: count, times of up to 3, and the count of clean restarts (a `stop` then `start`; the owner's own stops and updates, information only).
     - No `farm.log` at all: both checks FAIL "no farm.log" (the run did not persist, or the log is elsewhere).
   - Tests: a log with start, stop, start passes both (1 clean restart); start, start fails "unclean starts"; a crash line with a traceback below it fails "crashes" and the traceback lines are not events; rotated parts are read oldest first; `--since` drops an earlier crash; missing `farm.log` fails both.
   - Check: `python3 -m pytest -q tests/test_health.py`, pyflakes on `tools/health.py tests/test_health.py`.

4. Docs (`docs/owner-todo.md`, `docs/live-farm.md`, `docs/decisions.md`, `docs/status.md`).
   - `owner-todo.md`, new "Phase 6 block 2: 3 day run" after the block 1 checks: after the service is installed and the block 1 checks are done, note the time (`date -Iseconds`); leave the farm alone 3 days (Claude and VS Code sessions may run; that is the real load); then `cd /home/pi/modules && python3 tools/health.py /home/pi/farm-data --since <the time noted>`; paste the output into the review or status. If a check fails on a healthy looking farm, the limit is the constant at the top of `tools/health.py`.
   - `live-farm.md`: a short "Health" section: what `tools/health.py` checks, the command, and that `swap_mb` plus `rss_mb` is the memory footprint (RSS alone falls when the Pi swaps the farm out).
   - `decisions.md`: one row per Decision below, plus any build choice.
   - `status.md`: block built; saved-data line `swap_mb` in stats.
   - Check: no em dashes in changed docs (grep for U+2014).

## Data model

- Stats records (`stats.jsonl`) gain `swap_mb` (float, MB). Additive; readers use `.get`. Old records without it are judged on `rss_mb` alone.
- No save file change. `farm.log` is read, not changed.

## Effects on other areas

- Runner: one more small `/proc` read per stats record (once a sim minute at speed 1); negligible.
- `tools/soak.py`, `tools/lifecycle.py`, CI: unchanged (the soak still judges `rss_mb`; CI runners do not swap).
- Other modules: `swap_mb` is runner-level, every module's stats get it.
- Autostart, service: unchanged.

## Skills and rules the builder must keep

- No new dependencies; standard library only in `tools/health.py`.
- Light checks only; do not run the full suite or a soak. Do not run the judge against `/home/pi/farm-data` as a check (the live data has no `cpu_pct` or `farm.log` yet); you may run it once to see it handle old data without a traceback, and say so.
- Do not install the service or touch `/home/pi/farm-live`, `/home/pi/farm-data` or the real HOME's config.
- No em dashes in docs or comments. Commits plain, no attribution.

## Out of scope

- The 3 day run itself, the reboot and kill checks (owner, `docs/owner-todo.md`).
- Changing `MemoryMax` or counting swap in the cap (`MemorySwapMax`): wait for the run's numbers.
- A watchdog for a hung loop (block 1 left it out; the gaps check shows a hang as a gap).
- Merging phase 6 into `main` (owner, after CI and the run).

## Left out on purpose

- Reading the journal: volatile on this Pi, lost on reboot; `farm.log` holds starts, stops and crashes.
- System-wide memory (`free`, `/proc/meminfo`): depends on what else runs; the judge is about the farm.
- Temperature and throttling (`vcgencmd`): useful, but a separate sensor read and a system tool; parked in the roadmap if the run shows heat trouble.
- Judging by sim time: restarts reset `sim_time`; wall days are what "3 days" means.

## Decisions

Provisional (overnight); see `docs/owner-review.md`, "Plan phase 6 block 2".
- Health limits: memory slope at most 4 MB a day per run of 12 h or more (first hour left out), peak footprint 300 MB, objects at most 1000 a day, CPU median 25 and 95th percentile 50 percent of one core, median fps at least 13, no gap over 10 minutes, no crash, no unclean start. Provisional (overnight).
- Memory footprint is `rss_mb + swap_mb` (new `swap_mb` stat). Provisional (overnight).
- A new `tools/health.py`, not an extension of `tools/soak.py`. Provisional (overnight).

## Next steps

Phase 6 is done on `dev` (last block). Phases 3 to 6 wait on the owner: push `dev`, CI green, lifecycle run, device checks and the 3 day run (`docs/owner-todo.md`), then merge.

```
git push origin dev
```
```
gh run list --branch dev --limit 3
```
```
git checkout main && git merge --no-ff dev -m "Merge dev into main" && git checkout dev
```
