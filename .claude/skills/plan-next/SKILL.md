---
name: plan-next
description: Plan the next block of work (Opus). Takes a phase or topic, writes the plan file and commits it.
disable-model-invocation: true
argument-hint: "phase or topic, for example: phase 2"
---

# Plan the next block

You plan; you do not build. Input: $ARGUMENTS

1. `git branch --show-current` must be `dev`. If not, stop and say so.
2. Read `docs/status.md`, then only the section of `docs/roadmap.md` for this block. Grep `docs/decisions.md` (and `docs/decisions-archive.md` if it exists) for the topic and read only the matching rows.
3. Find the first open block of the phase or topic: check `docs/plans/` and the review files, not only status.md. If every block of the phase is planned, built and reviewed, plan nothing and say "Phase done".
4. Load the topic skills the block touches (read them in full) and read the code it will change. Use the Explore agent for broad searches.
5. Size the block for one Sonnet session: 3 to 8 steps. Split a large phase, plan only the first open block, and name the next blocks in the plan.
   - Light plan: if the block has 3 steps or fewer and touches no copy, prices, tracking, consent or schema, keep the Why to about 8 lines (goal, evidence, alternative, risk, how we will know) and skip the doc reads beyond the decisions grep. Write "Light plan" under the title.
6. Screen work: write an HTML demo in `docs/design/` named like the plan (for example `phase-2-block-1.html`), using the design tokens from CLAUDE.md Checks and the existing components. Open it in the owner's browser (Linux: `xdg-open FILE`, macOS: `open FILE`, Windows: `start "" FILE`) and get approval before the plan is final. On the Pi (2 GB), a fresh Chromium next to VS Code and Claude Code can use up memory and freeze it: first run `free -m`, and if less than 800 MB is available, show headless screenshots instead (`chromium --headless=new --screenshot=...` into the screenshots folder) and ask the owner before opening the browser. Open one demo at a time and close Chromium (`pkill -x chromium`) before opening the next. Demo animations cap at about 15 fps.
7. Ask the owner now, with AskUserQuestion, everything only they can decide.
8. Write `docs/plans/phase-N-block-X.md` (N the phase, X the block number) with:
   - Goal, and "Done when" (testable)
   - Steps, numbered, one commit each: files, what to add, tests, the check to run (pyflakes plus only the one or two test files for the code the step changes; wider batches run on CI after the build pushes)
   - A live-save check (headless run on a copy of the farm's save) only when the block changes balance: food, growth, lifecycle
   - Time budget (owner, 2026-12-23: a block should take about 30 minutes, not an hour): at most one headless run on the Pi, under 15 minutes; `tools/perf.py` only when the block changes drawing or tick cost; no new-world grow runs or extra seeds on the Pi (name them as a device check for the owner instead); a CI lifecycle run only when the block changes balance, started by the build and judged by the review, never waited on by the build; never plan "fix by pinning another seed" for a failing test (fix the cause)
   - Data model (exact structures, fields, keys; additive changes), or "none"
   - Effects on other areas (runner, other modules, autostart, performance), or "none"
   - Skills and rules the builder must load and keep
   - Out of scope
   - Left out on purpose (one line each, with the reason)
   - Decisions, with the owner's answers
   - Next steps (last section)
9. Add the block to `docs/status.md`. Commit the plan, the demo and status on `dev`, plain message.
10. Finish with Next steps (CLAUDE.md "Next steps rule"):

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-2-block-1.md
```

The path above is an example. Use the file you just wrote.
