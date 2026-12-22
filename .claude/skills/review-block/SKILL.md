---
name: review-block
description: Review a built block against its plan (Sonnet, high effort). Writes ranked findings to the review file next to the plan.
disable-model-invocation: true
argument-hint: "plan file, for example: docs/plans/phase-2-block-1.md"
---

# Review a block

Plan file: $ARGUMENTS

Do not edit code. The only files you write are the review file, this block's lines in `docs/status.md`, and Next steps in the plan.

1. Review file: the plan's name with `-review` added (for example `phase-2-block-1-review.md`). No file: this is round 1; each "## Round N" section already there adds one. Rounds go by severity (owner, 2026-12-22): a new round follows only while the last round had a [blocking] finding, at most three rounds. A "## Round 3" section already, or a last round with no blocking findings: do not review; say "Review limit reached (three rounds)" or "Block done" and stop. A [blocking] finding that repeats a finding of the round before unchanged (same cause, fix tried and failed) is marked "(repeat)"; in round 3 a repeat stays for the owner.
2. Read the plan and `docs/status.md`, and load the skills the plan names.
3. Read `git diff main...HEAD` for the files this block touched (`git log` since the plan commit). Read whole files where the diff does not show the behaviour. From round 2, also check how each finding of the round before was fixed or why it was skipped. Only real defects are [blocking] (wrong behaviour, failing CI, a broken plan rule or owner decision); style, tuning short of the plan and nice-to-haves are [minor], so a block does not take another round for them.
4. If the plan has screens, compare the screenshots with the demo. Missing screenshots are a finding.
5. Report only: correctness bugs, plan or demo mismatches, broken rules from CLAUDE.md or the skills, module boundary breaks, missing required tests. No style nits, refactors or "consider".
6. Verify each finding in the code; drop what you cannot confirm. Do not run wide test batches on the Pi; read the CI run instead.
   - CI: `gh run list --branch dev --limit 5` and pick the run whose commit is the block's last build or fix commit (`git log -1 --format=%H`). Wait with `timeout 1200 gh run watch <id> --exit-status`. A failure is a [blocking] finding with the test names from `gh run view <id> --log-failed`. If no run exists for that commit (not pushed), push `dev` once and wait; if CI still cannot be read, write "CI: not run" under the round and do not count it as a finding.
   - Write the CI result in the round's "Checked and fine" text: run id and passed or failed.
7. Append the round to the review file in exactly this format (the run-block script reads these headings):

```
## Round 1, DATE, against main...HEAD (SHORT_SHA)
1. [blocking] path/to/file.py:42, what is wrong, failure scenario, fix expected
2. [minor] ...

Verdict: No blocking findings
```

   The verdict line is "Verdict: No blocking findings" when nothing is blocking, else "Verdict: fix the findings above".
8. Update this block's lines in `docs/status.md`: the round, its verdict, what is left. Change nothing else there. Replace Next steps in the plan. Commit the review file, status and plan on `dev`.
9. Finish with Next steps (CLAUDE.md "Next steps rule"; check the next block against its files).
   - With blocking findings:

```
/clear
```
```
/model sonnet
```
```
/fix docs/plans/phase-2-block-1-review.md
```

   - Without: say "No blocking findings" (one line if minor ones can wait), then the next block (`/clear`, `/model opus`, `/plan-next` with the real phase), or the merge commands if the phase is done.

The paths above are examples. Use this block's real files.
