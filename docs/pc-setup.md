# Working on the owner's PC

For the Claude session on the PC (Windows, 16 GB, WSL2). Building, tests and simulations move there. The Pi keeps the live farm (`docs/live-farm.md`), the touchscreen and the final speed and look checks. The two meet only through GitHub (`dev`, `main`).

## Rules

- One machine builds at a time. Before the first step on either: `git fetch`, `git status -sb`, and `gh run list --branch dev --limit 3`. Behind `origin/dev`: pull first.
- The live farm is changed only from the Pi, on the owner's word.
- The farm's save never goes to GitHub. It comes straight from the Pi over the home network.
- Speed numbers in the docs are Pi numbers. Never compare a PC number with them. Speed work: before and after on the same machine, then once on the Pi.
- Limits in CLAUDE.md that exist for the Pi's 2 GB (one or two test files a step, no long checks) do not hold on the PC: run the full suite there, split over the cores. CI still judges, in Debian Bookworm.

## First session

1. Check that the project folder is in the Linux home, not under `/mnt/c` (slow).
2. Match the Pi: Debian Bookworm, Python 3.11, pygame 2.1.2, numpy 1.24, pytest, pyflakes, plus gcc. If the WSL Debian is newer, use a Bookworm chroot (`debootstrap`) or container, not newer packages. Ask the owner before anything that needs their password.
3. The owner copied `~/pc-transfer` from the Pi:
   - `memory/`: the notes of the Pi's sessions. Copy the files to this project's memory folder; drop what only holds on the Pi (browser and memory limits).
   - `farm-copy/`: a save of the live farm, for live-save checks. Work on copies of it.
   - `phase-19-food/`: the approved food sheets. Copy to `.screenshots/phase-19-food/`; the scripts there hold Pi paths.
4. Git: the owner logs in with `gh auth login`; name and email as in the last commits. No attribution lines in commits (CLAUDE.md).
5. Install PowerShell in WSL for `scripts/run-block.ps1` when unattended runs are wanted.
6. Prove it: the full suite passes on `dev`, and `tools/perf.py` runs. Write the PC's times here.
7. Next work: "Faster simulation" in `docs/roadmap.md`, then phase 19 blocks 2 and 3. Ask the owner what method their engineering friend had in mind.
