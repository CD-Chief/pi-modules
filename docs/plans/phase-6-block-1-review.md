# Review: phase 6 block 1

## Round 1, 2026-12-09, against main...HEAD (403d813)
1. [blocking] tests/test_applog.py:10, the `farm` logger keeps its first handler for the whole process (`open_log` returns early when handlers exist) and the autouse fixture only clears it after each applog test, not before; `tests/test_recorder.py:76` (`test_main_persist`, `--persist`) opens the log and never closes it. Failure: `python3 -m pytest -q tests/test_recorder.py tests/test_applog.py` gives `test_rotation_bounded` failing (farm.log written into the earlier test's folder, `[] == ['farm.log', ...]`); any order where a persisting `main()` runs first breaks the applog tests. Fix expected: clear and close the `farm` logger's handlers before and after every test that can open it (an autouse fixture in `tests/conftest.py`, or clear before the yield in `test_applog.py` and close after `test_main_persist`), then rerun that order.
2. [minor] main.py:256, `import pygame`, `from modules import load_module` and `pygame.init()` run after the start line but outside the `try`, so a failure there (or a SIGTERM during them) exits with no crash or stop line in `farm.log`. Rare; can wait, or move them inside the `try`.

Verdict: fix the findings above

### Fixes
1. Fixed in b2e0e16: autouse fixture in `tests/conftest.py` clears and closes the `farm` logger's handlers before and after every test; `pytest tests/test_recorder.py tests/test_applog.py` passes (14).
2. Fixed in 73fe7b8: pygame import, `load_module` import and `pygame.init()` moved inside the logged `try`; `pygame.quit()` only when imported.

## Round 2, 2026-12-09, against main...HEAD (2c78d43)
Round 1 fixes checked: 1. `tests/conftest.py` clears and closes the `farm` logger's handlers before and after every test; `pytest -q tests/test_recorder.py tests/test_applog.py` passes in that order (14), and with the appliance tests (32). 2. pygame import, `load_module` import and `pygame.init()` now run inside the logged `try`; `pygame = None` guards `pygame.quit()` in `finally`; pyflakes clean.

No new findings.

Verdict: No blocking findings
