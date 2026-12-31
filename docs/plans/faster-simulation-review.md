# Review: faster simulation

## Round 1, 2026-12-31, against main...HEAD (91cc7ff)
1. [minor] modules/antfarm/native.py:58, a partly damaged cached .so is not built again: it kills the process instead. `_open` only catches a file the loader rejects. Failure: bad SD card data leaves a truncated or half-zeroed `~/.cache/antfarm/bfs-*.so`, `ctypes.CDLL` dies with SIGBUS or SIGSEGV at import, and the service restarts into the same crash until the file is deleted. A plain power cut should not cause this (`_build` fsyncs before the rename). Confirmed by probe: truncated to 25, 50 and 75 percent gave a bus error, the second half zeroed a segfault. Fix expected: check the file before loading it and test a truncated file.

Checked and fine: CI push run 53023081365 (3d17dbc) passed, 1931 tests, as did 53023646241 (91cc7ff) and soak 53023615985. C against Python search on 30000 random grids: 0 differences. Old code (9cf3bb7) against new: same saved state on the test save (3000 ticks, also with `ANTFARM_NATIVE=0`, and 15000 ticks) and on new worlds (40000 ticks, and 400000 ticks for seeds 1 and 42). `native.py`: 8 processes building at once, no HOME, an unwritable home and a missing gcc all behave; gcc peaked at 29 MB. The move cache is reset at every change of walk and open, and no caller changes the returned tuple. `_mound_top` matches the old scan. The tests fail when the reset radius or the diagonal rule is broken on purpose. `tools/suite.py` gives exit 1 for failing, aborting and non-importing files. The builder's timings were not repeated.

Lifecycle 53023571811 failed "levels off" (mean 27.6) and nests 53023591724 failed (workers 0, 3 and 0, need 60). Not judged in this round: the same runs on the code before the block (9cf3bb7) decide whether the block caused it, lifecycle 53026741495 and nests 53026760674.

Verdict: No blocking findings

## Fixes, round 1

1. Fixed: the built file ends in a hash of itself, checked before loading; a damaged one is built again. Tests: empty, cut to a quarter, cut to half, one byte short, second half zeroed.

Long runs, judged after the round: 9cf3bb7 fails in the same way with the same colonies, so neither fail comes from this block (`docs/decisions.md`).
