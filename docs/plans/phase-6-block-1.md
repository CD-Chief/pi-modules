# Phase 6 block 1: autostart, crash restart, bounded log

Phase 6 (appliance) in two blocks:
- Block 1 (this plan): a systemd user service started from the desktop session, restarted on any exit or crash, a small rotating log file in the data folder, `cpu_pct` in every stats record, install and uninstall scripts, docs.
- Block 2 (next): a device health judge for multi-day runs (`tools/health.py`: memory slope per wall day, CPU, restarts and gaps from `stats.jsonl` and `farm.log`), plus anything the owner's first install turns up. Then the owner's 3 day run closes the phase.

## Why

- Goal: the farm comes up by itself after a reboot, comes back after a crash or a kill, and leaves a short record of what happened.
- Evidence: today it is started by hand with `setsid nohup` (`docs/live-farm.md`); output goes to `live.log`, which is truncated on every start and never rotated. The journal on this Pi is volatile (`/etc/systemd/journald.conf`: `Storage=volatile`), so a crash traceback in the journal is lost on reboot. The desktop is labwc with autologin as `pi` (`/etc/lightdm/lightdm.conf`); `graphical-session.target` is not active under labwc, so a user unit cannot hang off it.
- Choice: a systemd user service (`Restart=always`, journal for stdout) started by an XDG autostart entry, which `lxsession-xdg-autostart` in `/etc/xdg/labwc/autostart` runs after the compositor is up. A user `~/.config/labwc/autostart` file is avoided on purpose: labwc may run only the first autostart file it finds, which would drop the panel and desktop.
- Alternative: `lwrespawn` in a labwc autostart file (the Pi's own respawn loop). Simpler, but no stop command, no memory cap, no journal, and it respawns a clean Esc exit the same way anyway.
- Risk: the service starts before the display is ready (restart covers it); a crash loop (restart every 10 s, light); a memory cap set too low kills a healthy farm (cap is 3x the largest seen RSS).
- How we will know: unit tests for the log and the scripts (into a scratch HOME); on the device, the owner's checks in `docs/owner-todo.md` (reboot, kill, stop).

## Done when

- `runner/applog.py` writes `<data_dir>/farm.log`, rotated at 1 MB with 2 older files kept; a persisting run logs a start line (pid, commit, args), a stop line (clean or signal) and, on an uncaught exception, the traceback before the process exits non-zero. Tests show rotation bounded and a crash traceback in the file.
- Every stats record carries `cpu_pct` (process CPU time over wall time for the interval, in percent, rounded to 0.1). Tests pin it.
- `deploy/antfarm.service` and `deploy/antfarm.desktop` templates exist; `scripts/appliance-install.sh` renders them into a given HOME (unit in `~/.config/systemd/user/`, autostart in `~/.config/autostart/`, launcher in `~/.local/share/antfarm/`), is idempotent, and skips `systemctl` when `NO_SYSTEMCTL=1`; `scripts/appliance-uninstall.sh` removes them. A test runs both against a scratch HOME. Neither script was run against the real HOME by the builder.
- `docs/live-farm.md` explains install, start, stop, update and logs with the service; `docs/owner-todo.md` holds the install commands and the device checks.
- Light checks pass (pyflakes, py_compile, the named tests, `bash -n` on both scripts).

## Steps

1. Rotating app log (`runner/applog.py`, `main.py`, `tests/test_applog.py`).
   - `open_log(data_dir, max_bytes=1_000_000, keep=2)` returns a `logging.Logger` named `farm` with one `RotatingFileHandler` at `<data_dir>/farm.log`, format `%(asctime)s %(levelname)s %(message)s`, `propagate = False`, handler added once even if called twice. If the folder cannot be made, return the logger with a `NullHandler` (never crash the farm over its log).
   - `commit()`: short commit of the working folder from `git rev-parse --short HEAD` (subprocess, timeout 2 s, cwd the folder of `main.py`), else `"unknown"`.
   - `main.py`: only when the run persists (`save_settings(...)` returns a path), open the log after settings are known; log `start pid=... commit=... args=...` (the argv list, no settings contents). On the clean path log `stop clean`; in `_terminate` record the signal number so the stop line reads `stop signal 15`; in the `except BaseException` branch call `log.exception("crash")` before re-raising (KeyboardInterrupt logs `stop interrupt`). Closing: `logging.shutdown()` not needed per handler; flush in `finally`.
   - Tests: rotation keeps at most `keep + 1` files with a small `max_bytes`; a second `open_log` does not add a second handler; `main()` with `--ticks 5 --persist --data-dir tmp` writes start and stop lines; with a module whose `update` raises (monkeypatch `load_module`), `main()` raises and `farm.log` holds `crash` and the traceback. Reset the `farm` logger's handlers between tests.
   - Check: `python3 -m pytest -q tests/test_applog.py tests/test_recorder.py`, pyflakes on `runner main.py tests/test_applog.py`.

2. `cpu_pct` in stats (`main.py` `Recorder`, `tests/test_recorder.py`).
   - Keep `self.cpu_t0 = time.process_time()` and `self.wall_t0 = time.monotonic()` at start and after each flush; in `flush`, `cpu_pct = round(100 * dcpu / dwall, 1)` when `dwall > 0`, else 0.0; pass it in `extra`. Headless fast runs report it too (near 100 there; that is expected).
   - `tools/stats.py`: if it lists known columns, add `cpu_pct`; otherwise no change.
   - Tests: monkeypatch `time.process_time` and `time.monotonic` in `main` to fixed steps and assert the value; existing record-key tests updated.
   - Check: `python3 -m pytest -q tests/test_recorder.py tests/test_telemetry.py tests/test_soak.py`.

3. Service and autostart templates (`deploy/antfarm.service`, `deploy/antfarm.desktop`, `deploy/session-start.sh`).
   - `antfarm.service` (placeholders `@CODE_DIR@`, `@DATA_DIR@`, `@SETTINGS@`):
     ```
     [Unit]
     Description=Ant farm display
     StartLimitIntervalSec=0

     [Service]
     Type=simple
     WorkingDirectory=@CODE_DIR@
     Environment=SDL_VIDEODRIVER=wayland
     Environment=PYTHONUNBUFFERED=1
     ExecStart=/usr/bin/python3 main.py --settings @SETTINGS@ --data-dir @DATA_DIR@
     Restart=always
     RestartSec=10
     TimeoutStopSec=20
     MemoryMax=400M

     [Install]
     WantedBy=default.target
     ```
     `WAYLAND_DISPLAY` and `XDG_RUNTIME_DIR` come from the session (step 3 launcher), not hard-coded. No `[Install]` enable is run by the installer (the autostart entry starts it once the desktop is up; `WantedBy` stays only so `systemctl --user enable` is a valid owner choice later).
   - `session-start.sh` (POSIX sh): `systemctl --user import-environment WAYLAND_DISPLAY XDG_RUNTIME_DIR` then `systemctl --user start antfarm.service`.
   - `antfarm.desktop`: `[Desktop Entry]`, `Type=Application`, `Name=Ant farm`, `Exec=@LAUNCHER@`, `NoDisplay=true`, `X-GNOME-Autostart-enabled=true`.
   - No test in this step beyond step 4's; check `bash -n deploy/session-start.sh`.

4. Install and uninstall scripts (`scripts/appliance-install.sh`, `scripts/appliance-uninstall.sh`, `tests/test_appliance.py`).
   - Install (bash, `set -eu`): `CODE_DIR` (default `/home/pi/farm-live`), `DATA_DIR` (default `/home/pi/farm-data`), `SETTINGS` (default `/home/pi/modules/settings.local.json`) from the environment; template folder is `deploy/` beside the script's repo. Refuses (exit 1, message) if `CODE_DIR/main.py` is missing. Renders with `sed` into `$HOME/.config/systemd/user/antfarm.service`, `$HOME/.local/share/antfarm/session-start.sh` (mode 755), `$HOME/.config/autostart/antfarm.desktop` (`@LAUNCHER@` the launcher's absolute path). Overwrites its own files; touches nothing else. Unless `NO_SYSTEMCTL=1`: `systemctl --user daemon-reload`. It does not start or enable anything; it prints the start command.
   - Uninstall: unless `NO_SYSTEMCTL=1`, `systemctl --user stop antfarm.service || true`; removes the three files; `daemon-reload` unless `NO_SYSTEMCTL=1`.
   - Tests (subprocess `bash`, `HOME=tmp`, `NO_SYSTEMCTL=1`, `CODE_DIR` a tmp folder with an empty `main.py`): files land with placeholders filled and no `@` left; the unit has `Restart=always`, `RestartSec=10`, `MemoryMax=400M`, the right `WorkingDirectory` and `ExecStart`; running install twice gives identical files; missing `main.py` exits 1 and writes nothing; uninstall removes all three. Skip with a reason if `bash` is missing.
   - Check: `bash -n scripts/appliance-install.sh scripts/appliance-uninstall.sh`, `python3 -m pytest -q tests/test_appliance.py`.
   - Do not run either script against the real HOME.

5. Docs (`docs/live-farm.md`, `docs/owner-todo.md`, `docs/decisions.md`, `docs/status.md`, `README.md` if it lists run commands).
   - `live-farm.md`: fix "Phase 5 (appliance)" to phase 6; new "Install the service" (stop the hand-started farm with `pkill -f "python3 main.py --settings"`, run the installer, `systemctl --user start antfarm`); "Update it" uses `systemctl --user stop antfarm` / `start`; logs: `journalctl --user -u antfarm` (lost on reboot, volatile journal) and `<data>/farm.log` (kept, 1 MB x 3); Esc now quits and the service restarts it after 10 s (stop with `systemctl --user stop antfarm`); memory cap 400 MB.
   - `owner-todo.md`, "Phase 6 block 1: install and device checks": the install commands; reboot and time until the farm is on screen (target under a minute); `pkill -9 -f "python3 main.py"` brings it back within about 15 s; `systemctl --user stop antfarm` keeps it stopped; `tail farm.log` shows start, stop and restart lines; confirm screen blanking is off (`raspi-config`, Display Options, Screen Blanking) so only the farm's dimmer controls the screen.
   - `decisions.md`: one row per choice in the Decisions section below.
   - Check: no em dashes in changed docs (grep for U+2014).

## Data model

- Stats records (`stats.jsonl`) gain `cpu_pct` (float, percent). Additive; readers use `.get`.
- New file `<data_dir>/farm.log` (+ `farm.log.1`, `farm.log.2`), plain text.
- Save file: none. Settings: none.

## Effects on other areas

- Runner: logging only on persisting runs; headless test runs without `--persist` write no `farm.log`. One subprocess call (`git rev-parse`) at start of a persisting run.
- Performance: one `process_time` call per stats flush; nothing per tick or frame.
- Autostart: the farm restarts after Esc too (10 s later). The owner stops it with `systemctl --user stop antfarm`.
- Memory: `MemoryMax=400M` kills and restarts a farm that leaks past 400 MB (seen 40 to 130 MB).
- Other modules: none. CI: new tests run there; nothing device-specific (scripts tested with a scratch HOME).

## Skills and rules for the builder

- CLAUDE.md: work on `dev`; light checks only; one commit per step, plain messages, no attribution lines; no em dashes.
- Do not run the install or uninstall script against the real HOME, do not run `systemctl`, do not touch the running farm (`/home/pi/farm-live`, `/home/pi/farm-data`).
- The runner knows nothing about ants: `applog.py` and the service are module-agnostic (the unit names the antfarm only through the default `--module`).
- No new dependencies (standard `logging`, `subprocess`).

## Out of scope

- The multi-day health judge and the 3 day run (block 2).
- Changing the live farm's commit or installing the service (owner).
- A watchdog (`WatchdogSec` with `sd_notify`): would need a notify call from the loop; a hung loop that never exits is not seen so far.

## Left out on purpose

- User `~/.config/labwc/autostart`: may replace the system autostart and drop the panel and desktop.
- `lwrespawn`: no stop command, no memory cap.
- Persistent journal: a system setting (`Storage=persistent` needs sudo); `farm.log` keeps what matters.
- Restart rate limit: an appliance should keep trying; a 10 s pause keeps a crash loop light.
- Logging settings contents: settings hold the location; only argv is logged.

## Decisions

All provisional (overnight); see `docs/owner-review.md`, "Plan phase 6 block 1".
- Autostart: systemd user service started by an XDG autostart entry (option A) over `lwrespawn` (B) or a system service with autologin (C, needs sudo). Provisional (overnight).
- Restart always, 10 s apart, never give up; Esc exits and is restarted too. Provisional (overnight).
- Memory cap `MemoryMax=400M`. Provisional (overnight).
- Log: `farm.log` in the data folder, 1 MB, 2 older files; stdout to the volatile journal. Provisional (overnight).

## Next steps

Review round 2: no blocking findings. Next: plan phase 6 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 6
```
```
pwsh scripts/run-block.ps1 -Phase "phase 6" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 6" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-6.log 2>&1 &
```
