---
name: fix
description: Fix the findings of the latest review round (Sonnet). Takes the review file.
disable-model-invocation: true
argument-hint: "review file, for example: docs/plans/phase-2-block-1-review.md"
---

# Fix review findings

Review file: $ARGUMENTS

1. `git branch --show-current` must be `dev`. Read `docs/status.md`, the review file and the plan next to it, and load the skills the plan names.
2. Work only on the latest round.
3. Fix each finding, with a test where it is a bug, or skip it with a one or two sentence reason. Owner decisions (scope, wording, rules, money) go to AskUserQuestion, never guessed.
4. Light checks only, from CLAUDE.md Checks: pyflakes and the one test file each fix changes or adds; CI runs the rest. A CI failure named in the review is fixed like any finding; rerun that test file locally.
5. Commit each fix or small group on `dev`, plain message, no attribution.
6. Add "### Fixes" under the round (exactly this heading; the run-block script reads it): finding number, fixed or skipped, commit or reason.
7. A dated row at the bottom of `docs/decisions.md` for any decision made, rewrite `docs/status.md`, replace Next steps in the plan, commit, then `git push origin dev` (never `main`); if the push fails, say so. Then wait once for the push run (about 4 minutes) and fix any failing test the same way, at most twice, so the next review does not spend a round on it; start a CI lifecycle run only when a fix changes balance and the review asks for one. Long headless runs only when the review asks, at most 15 minutes, waited on once by PID.
8. Finish with Next steps (CLAUDE.md "Next steps rule"):
   - After round 1 or 2, the next review round with the plan file (the review file name without `-review`):

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-2-block-1.md
```

   - After round 3: say "Block done (review limit, three rounds)" and give the next block's commands, checked against its files as `/review-block` does.

The paths above are examples. Use this block's real files.
