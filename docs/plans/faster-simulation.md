# Faster simulation

Light plan

## Why

- Goal (owner, 2026-12-31): test runs up to 10 times faster, with the same results for the same seed. The owner's friend did not say which method they meant; the owner asked Claude to find it by measuring.
- Evidence (PC, Bookworm container, 4000 ticks of `tests/data/save-400x240.json.gz`, clear weather, 39 workers, other work running): 9.36 ms a tick, 80 percent of it `nav.bfs` (3495 builds). In rain with few digs 2.12 ms, about half of it `colony._mound_top`, which reads the sky one cell at a time.
- Evidence, prototype of steps 1 to 3: 2.33 ms (4.0 times) and 1.07 ms (2.0 times), with the same hash of the saved state after each run.
- Alternative: repairing a field round a dug cell instead of building it again. Left out for now: more code and more ways to be wrong, and a build in C already costs about 1 ms.
- Risk: the compiled function is missing on a machine and nobody notices. So `tools/perf.py` prints whether it is in use, and a test fails when gcc is there but the function is not.

## Done when

- A seeded run gives the same saved state with the C function, with the Python one, and with the code before this block.
- The full suite passes, and CI passes on `dev`.
- Times before and after are in `docs/decisions.md`; the CI lifecycle and nests runs are started and their ids are in `docs/status.md`.

## Steps

One commit each.

1. **Path fields in C.** New `modules/antfarm/bfs.c` and `modules/antfarm/native.py`, `nav.py`, `tests/test_native.py`, `tools/perf.py` (key `native`), gcc in `.github/workflows/checks.yml`.
   - `native.py` compiles `bfs.c` with gcc on first use into `~/.cache/antfarm/` (the name holds a hash of the source and the processor type), then loads it with `ctypes`. No gcc, a failed build or `ANTFARM_NATIVE=0`: the Python search runs as before.
   - Tests: equal fields from both on dug worlds with several sources and limits; the fallback; a broken cached file is built again.
2. **Mound tops.** `colony._mound_top` looks at the whole column at once. Test: equal to the cell by cell scan for every column.
3. **Moves kept per cell.** `ants.moves` keeps its answer per cell in `world.move_mask` (one number a cell, so no growing objects); `set_cell` forgets the cells within 2. Test: equal to a fresh answer after random digs and fills.
4. **Tests side by side.** New `tools/suite.py [--jobs N] [files]`: the test files spread over the cores, the biggest first. Docs, full suite, push.

## Data model

None. Nothing new is saved.

## Effects on other areas

- The Pi: gcc is there. The first start after an update builds the function once (under a second on the PC, not measured on the Pi). The live farm changes only when the owner updates it.
- The game itself: none, the results are the same.

## Out of scope

- Repairing fields, and the many small ant functions (`workers.update`, `seek`), which are most of what is left.

## Next steps

Reviewed, no blocking findings; the one minor is fixed. Next is phase 19 block 2 (real food in the nest).

```
/clear
```
```
/model opus
```
```
/plan-next phase 19
```

Or unattended, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 19" -MaxBlocks 1 -OpusEffort medium
```
