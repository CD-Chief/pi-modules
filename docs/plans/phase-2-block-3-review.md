# Review: phase 2 block 3

## Round 1, 2026-12-07, against main...HEAD (b2adad1)
1. [blocking] modules/antfarm/__init__.py:45, `Sky(self.seed, ...)` is built before `_build_world()`, so a resumed farm makes its stars and clouds from the seed in settings, not the saved world's seed. The plan (step 3) builds the Sky after the resume with `self.seed = world.seed`, and the Data model says the sky is rebuilt on load with "clouds from the seed". A live start without `--seed` gets a random settings seed each time, so every restart shows a different star field and cloud set over the same world. Seen in the build's own restart check: `before.png` and `after.png` match from y 144 down but differ in the sky rows (run B had no `--seed`). Fix: build `Sky` after `_build_world()` (the Renderer already comes after it), and add a line to `tests/test_resume.py` that the resumed module's sky stars equal those of module A.
2. [minor] tools/soak.py:68, the FAIL reason divides by `ob0` even when it is 0. Records written before this block have no `objects`, so on a stats file that mixes old and new records (for example the README's `python3 tools/soak.py data/antfarm/stats.jsonl` on the owner's data dir) the first quarter median is 0, growth is above 2000, and the tool dies with `ZeroDivisionError` instead of printing a verdict. Checked with synthetic records. Fix: guard the percent in the message (or skip records without `objects`).

Verdict: fix the findings above

### Fixes
1. fixed, 2b0aed3 (Sky built after _build_world; test_resume checks the stars match with a different settings seed)
2. fixed, 2b0aed3 (message guards an ob0 of 0)

## Round 2, 2026-12-07, against main...HEAD (c78afa2)
Round 1 findings: 1 fixed in 2b0aed3 (`Sky` is built after `_build_world()`, so a resumed farm uses the saved seed; `tests/test_resume.py` checks the stars match when module B starts with settings seed 99). 2 fixed in 2b0aed3 (the FAIL message only shows a percent when `ob0` is not 0). Checked: pyflakes clean on `main.py runner modules tests tools`; `tests/test_resume.py`, `test_soak.py`, `test_state.py`, `test_savefile.py`, `test_recorder.py` pass (27). No new findings.

Verdict: No blocking findings
