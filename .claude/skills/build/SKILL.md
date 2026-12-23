---
name: build
description: Build a planned block step by step (Sonnet). Takes the plan file, one commit per step on dev.
disable-model-invocation: true
argument-hint: "plan file, for example: docs/plans/phase-2-block-1.md"
---

# Build a block

Plan file: $ARGUMENTS

1. `git branch --show-current` must be `dev`. If not, stop and say so.
2. Read `docs/status.md` and the plan, load the skills it names, and read the demo if it names one. If the plan is only an outline (no numbered steps), stop and say it needs `/plan-next` first.
3. For each step, in order:
   - Build exactly what the step says. Never invent UI, fields, rules or wording. If something is missing or contradicts the code, ask with AskUserQuestion.
   - Write the tests the step names.
   - Run the light checks from CLAUDE.md Checks for the changed part only: pyflakes on the changed files and only the test file this step writes or changes (owner, 2026-12-23: the Pi is slower than CI). CI runs the full suite after the push, in about 4 minutes.
   - Commit the step on `dev`, plain message, no attribution. Do not push yet.
   - Time budget (owner, 2026-12-23): run only the headless checks the plan names, at most 15 minutes in all on the Pi, as ONE headless process: no reruns with another seed, setting or length, no second comparison run (compare against the numbers in `docs/decisions.md` or the plan instead). Start it in the background and build the next step meanwhile; wait on it by its PID once (`wait`, or `timeout 900 tail --pid=<pid> -f /dev/null`), never in repeated `sleep` and poll calls. If the run fails or a number is off, record it in status for the review and move on. Skip a check the plan names if it would break the budget and say so in status (a device check for the owner).
4. Saved-data format changes (save files, config): keep them additive and list them in `docs/status.md` until they are on `main`.
5. Screens: run the app, screenshot each changed screen into the screenshots folder from CLAUDE.md Checks plus a folder named after the plan, and compare with the demo. List any difference you could not resolve.
6. At the end: a dated row at the bottom of `docs/decisions.md` for each decision made during the build, rewrite `docs/status.md`, update CLAUDE.md only for a lasting rule, replace Next steps in the plan, commit.
   Then push: `git push origin dev` (never `main`). If the push fails, say so in status and in your reply, and carry on.
   Then wait once for the push run (`gh run watch <id> --exit-status`, about 4 minutes). If tests fail, fix them like a build step (read `gh run view <id> --log-failed`, fix the cause, not by pinning a seed unless the test is about chance), commit, push and wait again, at most twice; a failure left after that goes to the review. A CI failure caught here saves a whole review round. If the plan names a CI lifecycle run, start it after the last push (`gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`), write its run id in status, and do not wait for it: the review judges it.
7. Finish with Next steps (CLAUDE.md "Next steps rule"), using the same plan file you were given:

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-2-block-1.md
```

The path above is an example. Use $ARGUMENTS.
