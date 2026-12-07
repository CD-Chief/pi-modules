# Review: phase 3 block 1

## Round 1, 2026-12-07, against main...HEAD (5e64512)
1. [minor] tests/test_state.py:90, the "restored colony continues to the same counts" check the plan put in `tests/test_resume.py` lives in `test_state.py` (`test_roundtrip_mid_brood`); it covers the same behaviour, nothing to fix unless the file split matters.
2. [minor] modules/antfarm/config.py:117, `FEED_COST_D = 0.005` instead of the plan's 0.02 (0.02 starves the first brood); logged in decisions.md as provisional, the owner confirms.

Checked: lifecycle transitions and feeding (`brood.py`), the sealed routine (rest, lay, eat, tend) and hatching (`colony.py`), additive save fields and phase 2 save loading (`state.py`), brood and nanitic sprites per light and callow level, `facing` and the pellet at the drawn head, pile layout and blit order (queen over the pile), `--brood-speed`. Pyflakes clean; `tests/test_brood.py tests/test_claustral.py tests/test_state.py tests/test_resume.py tests/test_sprites.py tests/test_render.py tests/test_modules.py` 66 passed. Screenshots in `.screenshots/phase-3-block-1/` (eggs, larvae, cocoons, nanitics, night, zoom) match the approved `all-stages.png` layout A. Draw time measured in status (at most 1.07 times). Full suite and soak not run (test-runner, owner names the time).

Verdict: No blocking findings
