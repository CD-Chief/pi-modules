# Phase 8 fix 5 review

## Round 1, 2026-12-09, against main...HEAD (aa769db)
1. [blocking] modules/antfarm/colony.py:1055 and modules/antfarm/state.py:170, the new stats break the save round trip: `scouts`, `reach_now`, `reach_last` and `reach_t` are reset to 0 on load, so a restored colony's `stats()` differs from the original's. CI run 48432382111 fails `tests/test_state.py::test_roundtrip_after_opening` (`scouts` 2 != 0), `test_roundtrip_hunger_and_midden` (`scouts` 3 != 1) and `test_roundtrip_mid_dig` (`reach_max` 88 != 63). Fix expected: save `scouts` (additive, default 0) and the reach minute (`reach_now`, `reach_last`, `reach_t`, defaults 0), or, if they stay unsaved on purpose, drop them from the round-trip comparison in those tests as is done for `nav_ms`, with the reason in a comment and the decisions row. `scouts` is described as cumulative in the plan, so saving it is the expected choice.
2. [blocking] tests/test_colony.py:52, `test_stats` lists the exact stat keys and was not updated for `scouts`, `reach_max` and `forage_far`; it fails on CI run 48432382111. Fix expected: add the three keys to the expected set.
3. [blocking] modules/antfarm/state.py:281, `NOT_COORD["ant"]` still lacks `prev_n` (added to `Ant` in fix 4), so `tests/test_migrate.py::test_every_field_is_classified` fails (`Ant.prev_n`) on CI run 48432382111, as it has on every `dev` run since fix 4 (noted in `docs/live-farm.md`). This fix edits that tuple and its Done when requires the full suite to pass on CI. Fix expected: add `prev_n` to `NOT_COORD["ant"]` (it is a neighbour count, not a coordinate).
4. [minor] modules/antfarm/config.py:72 and modules/antfarm/workers.py:359, beyond the plan (which said no new nav fields): out fields per side (3 per range step) and `NAV_MAX_DIST` 240 to 720 raise nav time on the live-save copy from 625 to 4006 ms over 2592 sim s (72 to 317 builds). Recorded in the decisions row with reasons; perf ticks unchanged. Watch nav ms on the live farm after deploying.

Checked and fine: reach draw, scout share and search timer as planned; soft turn-back with chance `TURN_BACK_P * dt` and the backstop at `reach + REACH_SLACK`; trail followers no longer cut off, `_lost` sets the reach; side alternating at hatch and on load, kept with `SIDE_KEEP`; the shaft rule keeps timer and reach (`_start_forage` sets `timer = 0`, `out` draws only when no trip runs); rain wash in `Trails.step` with `colony.py` passing the eased rain; `reach` and `side` in `ANT_DEFAULTS` and `NOT_COORD`, loaded searchers get the range; stats passed through `__init__.py`; fix 4 minors: busy columns wait in `relax_busy` and come back once a sim s, the pass is skipped while all marked columns are busy, `relax_all` marks only columns above `nest.ground`; live-save check and perf numbers recorded (intake 0.536 to 0.774 a day, 77 loads past the range, 0 searchers underground, right share 59 percent). CI run 48432382111 on aa769db: failed, 5 failed, 832 passed (findings 1 to 3).

Verdict: fix the findings above

### Fixes
1. Fixed in ffb557d: `scouts`, `reach_now`, `reach_last`, `reach_t` saved (additive, default 0).
2. Fixed in ffb557d: `test_stats` gains `scouts`, `reach_max`, `forage_far`.
3. Fixed in ffb557d: `prev_n` added to `NOT_COORD["ant"]`.
4. Skipped: minor, recorded in decisions; watch nav ms on the live farm after deploying.

## Round 2, 2026-12-09, against main...HEAD (07272fe)

Verdict: No blocking findings

Checked and fine: finding 1, `colony_to_dict` writes `scouts`, `reach_now`, `reach_last`, `reach_t` and `colony_from_dict` reads them with defaults 0 (additive, old saves load), decisions row replaces build choice (3), status.md "Saved data" lists them; finding 2, `test_stats` expects `scouts`, `reach_max`, `forage_far`; finding 3, `prev_n` in `NOT_COORD["ant"]`; minor 4 skipped with reason (watch nav ms on the live farm). CI run 48434226919 on 07272fe: passed, 837 passed, lint green.
