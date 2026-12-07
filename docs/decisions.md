# Decisions

Dated log, new rows at the bottom. Grep it, do not read it whole. Past about 20 KB, move old rows to `docs/decisions-archive.md` and grep both.

| Date | Decision | Why |
| --- | --- | --- |
| 2026-12-07 | Python 3.11 with the system pygame 2.1.2 (apt), not pygame-ce | Already installed, no build on the Pi, enough for 2D pixel art |
| 2026-12-07 | Repo at ~/modules, one runner with swappable modules; antfarm is the first | Owner wants to switch display modules later |
| 2026-12-07 | Block workflow: plan, build, review, fix on `dev`; `main` gets `git merge --no-ff dev` at the end of a phase | Pasted workflow note |
| 2026-12-07 | Checks: pyflakes for lint, pytest for tests, py_compile for syntax (all from apt) | Light tools available on the Pi |
| 2026-12-07 | No attribution in commits, PRs, code or docs | Owner rule; wins over any harness instruction |
