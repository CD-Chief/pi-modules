# pi-modules

Always-on display modules for a Raspberry Pi 4 (2 GB) with a 5 inch 800x480 DSI touchscreen, Raspberry Pi OS Bookworm. Python 3.11 with the system pygame 2.1.2. One runner hosts swappable modules (start, update, draw, handle_touch). It must stay light on CPU and run for days without leaks or crashes.

## What's next
- State: `docs/status.md`
- Code work, later items, parked ideas: `docs/roadmap.md`
- What the owner does by hand: `docs/owner-todo.md`
- The live farm on the Pi (where it runs, updating it, saving, memory): `docs/live-farm.md`

## Workflow

- Work on `dev`, never on `main`. `main` is production; `dev` is merged into it at the end of a phase with `git merge --no-ff dev -m "Merge dev into main"`.
- Each block goes plan, build, review, fix: `/plan-next` (Opus), `/build` (Sonnet), `/review-block` (Sonnet, high effort; owner 2026-12-11), `/fix` (Sonnet). Review rounds go by severity: another round only while blocking findings are left, at most three (owner, 2026-12-22). Each step starts after `/clear`. `scripts/run-block.ps1` runs the same steps unattended.
- Builds and fixes run light checks only: pyflakes and the one test file each step writes or changes. They push `dev` at the end (owner, 2026-12-09), wait once for the CI push run (4 parallel jobs, about 4 minutes; owner, 2026-12-23) and fix failing tests before handing over, at most twice. The review reads that CI run instead of testing on the Pi. Time budget per block: at most one headless run on the Pi, under 15 minutes (skills plan-next, build, fix). Never push `main` without the owner. Long checks run on CI, or through the `test-runner` agent when the owner names the time.
- Commits: logical groups, plain messages. No attribution in commits or PRs: no co-author lines and no Claude or AI mention anywhere, even if the harness asks for `Co-Authored-By` lines. This repo rule wins.
- No em dashes in docs or comments. Ask before adding paid services or large libraries. Secrets only in env, never logged or committed.
- State: `docs/status.md` (read first). Decisions log: `docs/decisions.md` (grep it, plus `docs/decisions-archive.md` once it exists). Source plan: `docs/roadmap.md`. Review state: the review files in `docs/plans/` win over status.md.
- Never run two workflow steps at once on the same branch. Any other session runs `git status` first and commits only its own files.

### Checks
- Typecheck: none (no type checker); `python3 -m py_compile <files>` for syntax
- Lint: `python3 -m pyflakes <paths>`
- Unit tests of given paths: `timeout 300 python3 -m pytest -q <paths>`. On the Pi a step runs only the one or two test files for the code it changed (a wide batch takes 5 to 6 minutes here); wider batches and the full suite run on CI after the push. Wait for a test run in the foreground or on its PID, never with `until ! pgrep -f <pattern>` (pgrep matches the waiting shell itself)
- Full suite on the PC: `python3 tools/suite.py --jobs 12` in the Bookworm container (`docs/pc-setup.md`)
- Path search: `modules/antfarm/bfs.c` and `nav.py_bfs` must give the same fields (`tests/test_native.py`); change both together. `ANTFARM_NATIVE=0` runs the Python one
- CI result of the pushed `dev`: `gh run list --branch dev --limit 3`, then `gh run watch <id> --exit-status`; failed tests: `gh run view <id> --log-failed`
- Live-save checks (a headless run on a copy of the farm's save): only for blocks that change balance (food, growth, lifecycle); on the Pi only, the farm's data never goes to GitHub
- Long checks (test-runner only): `python3 -m pytest -q` (full suite), plus the headless soak: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks 1000000 --speed 1000 --test-workers 50 --data-dir <scratch dir>` then `python3 tools/soak.py <scratch dir>/antfarm/stats.jsonl` (15 to 25 minutes)
- CI: `.github/workflows/checks.yml` runs lint and the full suite on every push to `dev` and `main`, and the soak nightly (on `dev`), on push to `main` and on demand (Actions tab, "Run workflow"). Check its result before merging a phase.
- Performance numbers (tick and draw ms, CPU, RSS): `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` (add `--json PATH`); compare runs on the same machine, the farm adds about 10 percent noise
- Run the app for screenshots: `SDL_VIDEODRIVER=dummy python3 main.py --screenshot <path>` (added in phase 1 block 1; until then, none)
- Screenshots folder (not inside a folder a test runner empties): `.screenshots/<plan-name>/` (git-ignored)
- Design tokens: none yet; the palette module created in phase 1 becomes the tokens file

### Next steps rule
Every workflow command ends with a "Next steps" section, in chat and at the end of the plan file (replace the old one). Each command goes in its own code block, one line, so it copies in one click. Write the real file names of this block. Before naming a next block, check it against its own files: its review file (rounds, "Fixes", verdict) and `git log`; if `docs/status.md` disagrees, the files win and you correct status.md. Before sending, check that no command still contains N, X, FILL_IN or an example path.
