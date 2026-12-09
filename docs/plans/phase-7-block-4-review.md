# Phase 7 block 4 review

## Round 1, 2026-12-09, against main...HEAD (75ded43)
1. [minor] modules/antfarm/__init__.py:197, no `farm` log line when the first fetch at boot fails (the source goes from none to sim silently); the plan's Done when only asks for a line on a change, and the decisions row records this on purpose, so the device check sees `weather offline` only after live was reached once. No fix needed unless the owner wants a boot line.

Checked: rounded URL and no coordinates in logs or tests; every fetch error caught in the thread, the frame loop only reads an immutable sample; `stop()` joins for 1 s and the runner calls `module.stop()` in its `finally`; live gated on no `--weather`, no `--ticks`, no `--screenshot`, no `--at`, speed 1, `weather.live` true, a real location and a live sky clock; stale fallback at 40 min and skew window; easing unchanged across a source switch; formulas shared in one `_look` helper; stats keys; settings default and bad values. Light checks: 73 passed (settings, modules, weather, openmeteo, telemetry, live weather, sky), pyflakes clean. No screenshots needed (no new look).

Verdict: No blocking findings
