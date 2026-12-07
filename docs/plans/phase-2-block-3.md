# Phase 2, block 3: save and resume, object counts, soak

## Goal

The colony survives a restart or a power cut. The ant farm saves its whole state (world cells, shades and surface, colony, queen, workers, nest, grains, items, random state, sim time) to one JSON file every 5 sim minutes and when the runner exits cleanly, and a live start resumes from it. A new world starts when there is no usable save or when asked with `--new-world`. Headless and screenshot runs leave the owner's save alone unless `--persist` is given. Stats records gain object counts so a long headless soak can show memory and objects staying flat, and `tools/soak.py` judges a soak's stats file. The 1,000,000 tick soak itself is a long check for the test-runner.

## Done when

- `snapshot` then `restore` then `snapshot` gives an identical dict (compared with `==` after a JSON round trip) for seeds 1 to 4, taken at 4 moments each: in flight, while digging with grains falling and the queen carrying, while sealing, and sealed.
- A module started with a `save_path` whose save file exists resumes: same seed, `sim_time`, queen phase, position and task, `nest.dug`, `world.cells`, `world.shade`, `world.surface`, and its `world.walk` equals that of a world built straight from the same cells.
- A resumed colony still finishes its founding: a seed 3 colony saved mid-`digging`, restored and run on reaches `sealed` within the 4800 s limit, with the founding test's end-state checks.
- A corrupt, truncated, wrong-format or wrong-size save never crashes start: it falls back to `save.prev.json`, then to a new world, and the bad file is renamed `save.bad.json`.
- `--new-world` starts a fresh world even when a save exists (and the next save replaces it); `--seed` alone does not replace an existing save.
- Headless `--ticks` and `--screenshot` runs read and write no save file unless `--persist` is given.
- Headless restart check (step 5): run A `--persist --new-world --seed 42 --ticks 20000 --screenshot a.png`, then run B `--persist --ticks 0 --screenshot b.png` with the same `--data-dir` and `--at`: the screen rows from y 144 down (the ground) are identical in `a.png` and `b.png`, and after B the save's `sim_time` is still 2000.0.
- Stats records carry `objects` (runner) and `m_grains`, `m_nav_cache`, `m_saves`, `m_save_ms`, `m_save_kb` (module).
- `python3 tools/soak.py PATH` prints the rss and object numbers and exits 0 for a flat synthetic file, 1 for a growing one.
- `python3 -m pytest -q` on the touched test files passes; `python3 -m pyflakes main.py runner modules tests tools` is clean.
- Long check, test-runner only, not in the build: the 1,000,000 tick soak in step 5 passes `tools/soak.py`.

## Design reference

None: no screen changes. The restart check in step 5 compares screenshots before and after a restart.

## Steps

Each step is one commit on `dev`. After each step run pyflakes and pytest for the files it touched.

1. **State to plain data and back.**
   - `world.py`: move the building of `open` and `walk` out of `__init__` into `_derive()` (sets `open` from `cells`, calls `_build_walk`, sets `dirty = set()`). `__init__` calls it as before. New `World.to_state() -> dict`: `{"w": GRID_W, "h": GRID_H, "seed", "surface": list, "cells": b64(zlib(cells bytes)), "shade": same, "version"}` (zlib level 6, base64 ascii). New classmethod `World.from_state(d)`: `object.__new__`, check `w` and `h` equal the grid and each decoded array is `GRID_W * GRID_H` bytes and `surface` has `GRID_W` ints (else `ValueError`), arrays as `np.frombuffer(...).reshape(GRID_H, GRID_W).copy()` of `uint8`, then `_derive()`.
   - New `modules/antfarm/state.py` (no pygame, standard library plus the module's own files):
     - `FORMAT = 1`.
     - `TUPLE_FIELDS = {"normal", "site", "shed_at", "target"}`: ant fields stored as JSON lists and turned back into tuples (None stays None).
     - `ant_to_dict(a)`: `{"cls": "queen" or "ant"}` plus every slot of the class and its bases (walk `type(a).__mro__` for `__slots__`), values as they are; `hist` as a list. `ant_from_dict(d)`: `object.__new__(Queen or Ant)`, set every saved slot, tuples back via `TUPLE_FIELDS`. A slot missing from the dict is a `KeyError` (corrupt save), except names listed in `ANT_DEFAULTS = {}` (empty now; later blocks add new slots there with a default, so old saves still load).
     - `nest_to_dict(n)` and `nest_from_dict(d)`: every `Nest` field; `shaft`, `chamber`, `plug`, `floor`, `todo` back to lists of `(x, y)` tuples, `keep` to a tuple, `ground` a list of ints.
     - `colony_to_dict(c)`: `queen`, `workers` (list), `items` (list of dicts as they are), `nest` (dict or None), `grains`, `spoil`, `lost`, `settle_acc`, `version`, `rng` (`c.rng.getstate()`). `colony_from_dict(d, world)`: build with `Colony.__new__`, set the fields, `rng = random.Random()` then `setstate((s[0], tuple(s[1]), s[2]))`, `nav = Nav(world)` (fields are rebuilt as needed, not saved), `world = world`.
     - `snapshot(world, colony, sim_time) -> dict`: `{"format": FORMAT, "module": "antfarm", "sim_time", "world": world.to_state(), "colony": colony_to_dict(colony)}`. `restore(d) -> (world, colony, sim_time)`: `ValueError` unless `format == FORMAT` and `module == "antfarm"`.
   - Tests `tests/test_state.py`: for seeds 1 to 4 (`World(seed)`, `Colony(world, random.Random(seed ^ 0x5A17), 3)`, `dt = 0.5`), take a snapshot at the 4 moments of Done when (first tick; first tick in `digging` with a grain moving and `carrying` not None; first tick in `sealing`; 60 ticks after `sealed`); each `json.loads(json.dumps(snap))` restored and snapshotted again equals the first (also `==` on the JSON text); after restore the queen's `normal` and `target` are tuples, `nest.todo` holds tuples, `rng.random()` gives the same next number in the original and the restored colony; `World.from_state` refuses a truncated `cells` and a `w` of 399; `walk` after `from_state` equals the original's.

2. **Save file on disk.**
   - New `runner/savefile.py` (standard library; generic, knows nothing about ants):
     - `write(path, obj) -> int` (bytes written): compact JSON to `path + ".tmp"`, `flush`, `os.fsync`; if `path` exists, `os.replace(path, prev_path(path))`; `os.replace(tmp, path)`; fsync the folder (`os.open(dir, os.O_RDONLY)`, `os.fsync`, close; ignore `OSError` there). Creates the folder. `prev_path("x/save.json") == "x/save.prev.json"`, `bad_path` gives `save.bad.json`.
     - `read(path, check) -> (obj, source)`: try `path`, then `prev_path(path)`. Each: missing file, `OSError`, invalid JSON, or any exception from `check(obj)` (the caller's restore) makes it the next one; a failed `path` that exists is renamed to `bad_path` (replacing an older one) and the failure printed in one line to stderr (file name and exception class only). Returns `(check's result, "save")`, `(..., "prev")`, or `(None, None)` when neither works.
   - Tests `tests/test_savefile.py` (tmp_path): write then read gives the object back and `source == "save"`; a second write keeps the first as `.prev`; a truncated main file makes `read` return the prev object, `source == "prev"`, and leaves `save.bad.json`; both bad gives `(None, None)`; `check` raising `ValueError` counts as bad; no `.tmp` left after a write.

3. **The ant farm saves and resumes.**
   - `config.py`, new section `# Save`: `SAVE_INTERVAL = 300.0` (sim seconds).
   - `modules/base.py`: `Module.save_interval = None` (sim seconds between saves; None never) and `Module.save(self)` (no-op). Document both in the docstrings; the runner calls `save()` only.
   - `modules/antfarm/__init__.py`:
     - `save_interval = C.SAVE_INTERVAL`. `__init__` adds `self.save_path = settings.get("save_path")`, `self.saves = 0`, `self.save_ms = 0.0`, `self.save_kb = 0.0`, `self.resumed = False`.
     - `start()`: build the location and `SkyClock` as now. If `save_path` is set and `settings.get("new_world")` is not true: `got, src = savefile.read(save_path, state.restore)`; on success set `world`, `colony`, `sim_time` from it, `seed = world.seed`, `resumed = True`, print one line (`resumed from save` or `resumed from save.prev`, with sim time). Otherwise `new_world(settings seed)` as now: `World(seed)`, `random.Random(seed ^ 0x5A17)`, `Colony(...)`, `sim_time = 0.0`. Then `self.rng = colony.rng`, `Sky(self.seed, ...)` and `Renderer` as now.
     - `save()`: nothing when `save_path` is None or the colony is not built; else time `savefile.write(save_path, state.snapshot(world, colony, sim_time))` with `time.perf_counter`; set `save_ms` (last save, rounded to 0.1) and `save_kb` (bytes / 1024, rounded to 0.1), `saves += 1`. An `OSError` is printed in one line and the run goes on (a full disk must not stop the display).
     - `stats()` adds `grains` (`colony.stats()["grains"]`), `nav_cache` (`len(colony.nav.cache)`), `saves`, `save_ms`, `save_kb`.
     - The `seed` passed in settings is used only for a new world; with a usable save it is ignored.
   - Tests `tests/test_resume.py` (tmp_path; `start()` builds the `Renderer`, so use `SDL_VIDEODRIVER=dummy` and the `screen` fixture pattern of `tests/test_render.py`): module A `{"seed": 3, "save_path": p}` runs 4000 ticks of 0.5 s, `save()`; module B with `{"seed": 99, "save_path": p}` starts resumed: the fields of Done when match A's, `B.seed == 3`; module C with `"new_world": True` starts fresh at `sim_time == 0` with seed 99; garbage written to `p` and no prev: start gives a new world and `save.bad.json` exists; a module with no `save_path` never writes a file; module stats has the five new keys.
   - Resumed founding, in `tests/test_founding.py`: move the end-state checks after the loop into a helper `check_end_state(w, col)`, used by `test_founding` and by a new `test_founding_resumed`: `World(3)`, `Colony(w, random.Random(3))` as in `test_founding`, run at `dt = 0.5` to the first tick in `digging` plus 200 ticks, `state.restore(json.loads(json.dumps(state.snapshot(w, col, t))))`, then run the restored colony to `sealed` and `rest` within the remaining ticks of the 9600 limit, never on a solid cell, then the 40 extra ticks and `check_end_state`.

4. **Runner: when to load and save, clean exit, object counts.**
   - `main.py` CLI: `--new-world` (start a fresh world, replacing the saved one at the next save) and `--persist` (headless `--ticks` or `--screenshot` runs load and write the save like a live run).
   - Settings set by `main`: `persist = args.persist or (args.ticks is None and not args.screenshot)`; `settings["save_path"] = os.path.join(data_dir, module, "save.json") if persist else None`; `settings["new_world"] = args.new_world`. (Compute the data dir before `load_module`.)
   - `Recorder`: `save_ticks = round(module.save_interval * tps)` when the module has a `save_interval` and persisting, else None; in `run_ticks`, when `total_ticks % save_ticks == 0`, call `module.save()` after the stats flush.
   - Clean exit saves: in `main`, after `module.start()` succeeded, a flag `clean`; the normal end of the run, `KeyboardInterrupt` and `SystemExit` count as clean; in `finally`, when persisting and clean, `module.save()` before `module.stop()`. Any other exception does not save (the last periodic save stands, so a state that crashed is not written over a good one).
   - SIGTERM: `signal.signal(signal.SIGTERM, handler)` where the handler raises `SystemExit(0)`, installed in `main` before the run, so a service stop saves (autostart in phase 5 sends SIGTERM).
   - `runner/telemetry.py` `build_record`: `objects` (`len(gc.get_objects())`, about 4 ms at 23,000 objects on the Pi, once per stats interval).
   - Tests: `tests/test_recorder.py` stub with `save_interval = 30.0` and a counting `save()`: 1800 ticks at tps 10 call it 6 times, and none when the Recorder is told not to persist; records have an integer `objects`; `parse_args(["--new-world", "--persist"])`; a test of the settings rule (pull it into a small function `save_settings(args, data_dir, module)` so it is testable): live run gets a path, `--ticks 5` gets None, `--ticks 5 --persist` gets a path. A `main()` run in a test with `SDL_VIDEODRIVER=dummy`, `--persist --new-world --ticks 50 --data-dir tmp` leaves `antfarm/save.json`; the same without `--persist` leaves none.

5. **Soak tool and headless checks.**
   - New `tools/soak.py PATH [--warmup F]` (standard library): reads the stats records (all rotated files `stats.N.jsonl` in order oldest first, then `stats.jsonl`), drops the first `F` of them (default 0.2) as warm-up, splits the rest in quarters and compares the median of the first and last quarter: `rss_mb` growth at most 2.0 MB and `objects` growth at most 2 percent (and at most 2000). Prints records, sim time covered, first and last quarter medians, `tick_ms_avg` median and max, `m_saves`, then `PASS` or `FAIL` with the reason; exit 0 or 1; under 8 records after warm-up: print `too short` and exit 2.
   - Tests `tests/test_soak.py`: synthetic records (flat with noise: exit 0; rss rising 0.01 MB per record over 1000 records: 1; objects rising 5 percent: 1; 5 records: 2); rotated files are read in order.
   - Light headless checks (in the build, each a few minutes at most), into a scratchpad data dir, all with `SDL_VIDEODRIVER=dummy`:
     - Restart check from Done when: run A `python3 main.py --persist --new-world --seed 42 --ticks 20000 --at 2026-12-07T12:00 --data-dir D --screenshot .screenshots/phase-2-block-3/before.png`, run B `python3 main.py --persist --ticks 0 --at 2026-12-07T12:00 --data-dir D --screenshot .screenshots/phase-2-block-3/after.png`; compare rows y >= 144 with a short pygame or numpy script; record the result and `m_save_ms`, `m_save_kb` in the build notes.
     - `python3 main.py --seed 42 --new-world --persist --ticks 48000 --speed 1000 --test-workers 50 --data-dir D2`, then `python3 tools/soak.py D2/antfarm/stats.jsonl` (48000 ticks is short; note its verdict but do not tune to it). Write `tick_ms_avg`, `rss_mb`, `objects`, `m_save_ms` in status.md.
   - The long soak (test-runner only, when the owner names the time; not in this build): `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks 1000000 --speed 1000 --test-workers 50 --data-dir <scratch dir>` then `python3 tools/soak.py <scratch dir>/antfarm/stats.jsonl`. About 15 to 25 minutes on the Pi. Write the command in `docs/owner-todo.md` and in CLAUDE.md Checks (replace "plus the headless soak run once the runner has one").

6. **Docs.**
   - README: the colony is saved to `data/antfarm/save.json` every 5 sim minutes and on exit and resumes on start; `python3 main.py --new-world` starts a new world; deleting the file does the same; headless runs need `--persist` to touch the save; new stats keys.
   - `docs/owner-todo.md`, "Phase 2 block 3: device checks": start the farm, wait for the queen to land, stop it with Esc, start again and see the same world and queen; pull the power once while she digs and check it resumes (loses at most 5 minutes); `--new-world` gives a fresh world; the long soak command for the test-runner.
   - `docs/status.md`, `docs/decisions.md` rows for build decisions, the Saved-data section: the save file format 1 is new (not on main).

## Data model

Save file `data/antfarm/save.json` (git-ignored folder), previous one `save.prev.json`, a failed one renamed `save.bad.json`. Format 1, compact JSON, about 35 KB:

```
{
  "format": 1,
  "module": "antfarm",
  "sim_time": 2000.0,
  "world": {"w": 400, "h": 240, "seed": 42, "version": 1234,
            "surface": [400 ints],
            "cells": "<base64 of zlib of 96000 uint8, row-major (y, x)>",
            "shade": "<same>"},
  "colony": {
    "queen": {"cls": "queen", "kind": "queen", "x": 0, "y": 0, "heading": 0, "dir": 0,
              "frame": 0, "normal": [0, -1], "speed": 3.1, "acc": 0.0, "pause": 0.0,
              "bout": 0.0, "hist": [], "phase": "digging", ... every Queen slot},
    "workers": [{"cls": "ant", ... every Ant slot}],
    "items": [{"kind": "wings", "x": 0, "y": 0}],
    "nest": null or {"x0", "x1", "side", "back", "base", "ctop", "shift", "dug",
                     "plug_below", "shaft", "chamber", "plug", "floor", "todo": [[x, y]],
                     "ground": [ints], "keep": [a, b]},
    "grains": [[x, y, shade]], "spoil": 0, "lost": 0, "settle_acc": 0.0, "version": 0,
    "rng": [3, [625 ints], null]
  }
}
```

- Not saved, rebuilt on load: `World.open`, `World.walk`, `World.dirty`, `Colony.nav` (fields rebuilt on demand), the sky (follows real time; clouds from the seed), the renderer.
- Later blocks add fields additively: new ant slots go in `state.ANT_DEFAULTS` with a default, other new keys are read with `.get(key, default)`; a change that old saves cannot follow raises `FORMAT`, and an old format then starts a new world.
- Settings, run time only: `save_path` (str or None), `new_world` (bool). CLI: `--new-world`, `--persist`.
- Module interface, additive: `save_interval` (sim seconds or None), `save()`.
- Stats records, additive: `objects` (runner), `m_grains`, `m_nav_cache`, `m_saves` (ints), `m_save_ms`, `m_save_kb` (floats).

## Effects on other areas

- Runner: generic `save()` hook and `save_interval`, two CLI options, a SIGTERM handler, `objects` in every record. The runner still knows nothing about ants.
- Existing tests and screenshot commands: unchanged behaviour, because `--ticks` and `--screenshot` runs do not persist without `--persist`, and a module loaded with no `save_path` never touches a file.
- Live run: a save every 5 sim minutes takes about 15 to 30 ms (JSON and zlib about 16 ms measured, plus the fsync on the SD card), one late frame every 5 minutes at speed 1. Writes about 35 KB each time, about 10 MB a day: no concern for the SD card.
- Memory: no new long-lived objects; the snapshot dict is dropped after each save.
- Autostart (phase 5): a service stop (SIGTERM) saves; a power cut loses at most 5 sim minutes.
- Test workers are part of the colony and are saved: a persisted run with `--test-workers 50` resumes with them (only with `--persist` or a live run with that option).

## Skills and rules for the builder

- CLAUDE.md rules: work on `dev`, one commit per step, plain messages, no attribution, no em dashes in docs or comments.
- No new dependencies: standard library (`json`, `zlib`, `base64`, `gc`, `signal`), pygame 2.1.2, numpy 1.24.
- No pickle: the save must stay readable and additive.
- Sim and state code (`state.py`, `world.py` apart from numpy, `colony.py`) does not import pygame; `runner/savefile.py` knows nothing about ants.
- Never write to `data/` in tests: always `tmp_path` or a scratchpad dir. Never put `settings.local.json` values or the location in output, tests, saves or commits.
- Do not run the 1,000,000 tick soak or the full suite (test-runner only); note them as not run.

## Out of scope

- The colony dying and the new world that follows (phase 3 adds death; `new_world` is the one place it will call).
- A touch gesture for a new world: touch does nothing in the farm (decision 2026-12-07).
- Saving the sky's cloud positions or the nav field cache.
- Bit-exact continuation after a restart: the nav cache is rebuilt, so the resumed run may take different steps from an uninterrupted one; the state itself round-trips exactly.
- Autostart service (phase 5).

## Left out on purpose

- Pickle: smaller code, but unreadable and fragile across code changes.
- numpy `.npz` next to a JSON file: two files to keep in step; one JSON with zlib and base64 is about 35 KB.
- Save on a wall-clock timer: sim time keeps the runner's existing tick counting and lets headless soaks exercise the save path (about 330 saves in 1,000,000 ticks).
- Saving after an unexpected exception: it could write a broken state over the last good one and start a crash loop.
- A separate save per stats record: wasteful, 5 minutes is enough.

## Decisions

- Save every 5 sim minutes and on a clean exit, keeping the previous save: provisional (overnight). A power cut loses at most 5 minutes at normal speed. Constant `SAVE_INTERVAL`. See `docs/owner-review.md`.
- New world on request with `python3 main.py --new-world` (or by deleting `data/antfarm/save.json`), no touch gesture: provisional (overnight). Touch does nothing in the farm by the owner's decision; a gesture can be added later in `handle_touch`.
- An existing save wins over `--seed`; `--ticks` and `--screenshot` runs leave the save alone unless `--persist`: provisional (overnight). Protects the owner's colony from test and screenshot runs.
- Save format: one JSON file, world arrays as base64 of zlib, format number 1, additive changes only.
- Unusable save: try the previous one, then a new world; rename the failed file to `save.bad.json`, never crash at start.

## Next blocks

- Phase 2 is done after this block once its review passes. Then phase 2 is merged into `main` (CLAUDE.md workflow) and phase 3 (brood and lifecycle) is planned. The 1,000,000 tick soak and the device checks stay with the test-runner and the owner.

## Next steps

Review round 2: no blocking findings. Phase 2 is done: merge `dev` into `main`, then plan phase 3. The 1,000,000 tick soak (test-runner) and the device checks in `docs/owner-todo.md` are still open.

```
git checkout main
```
```
git merge --no-ff dev -m "Merge dev into main"
```
```
git checkout dev
```
```
/clear
```
```
/model opus
```
```
/plan-next phase 3
```
