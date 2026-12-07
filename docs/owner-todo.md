# Owner to-do

Things the owner does by hand.

- Open VS Code (and Claude Code) in `~/modules`, not `~`, so the repo commands load. Accept the workspace trust prompt once; until then the read-only allowlist in `.claude/settings.json` is ignored.
- Run blocks unattended from a terminal in `~/modules`: `pwsh scripts/run-block.ps1` (PowerShell 7.7 is installed in `/opt/microsoft/powershell/7`). Close the browser demo first to save memory.
- Overnight, with no questions: `setsid nohup pwsh scripts/run-block.ps1 -Autonomous -EndPhase 2 > .run-block/overnight.log 2>&1 &` (drop `-EndPhase 2` to run every phase), then `tail -f .run-block/overnight.log` to watch (Ctrl+C stops only the watching). Stop it with `pkill -f run-block.ps1`. In the morning read `docs/owner-review.md`: every choice Claude made for you, with the demos to look at. Long checks are not run overnight.

## Phase 1 block 2: device checks (not run overnight)

- Close the browser (`pkill -x chromium`), run `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 main.py` and watch `top` for 30 seconds (target under 10 percent CPU).
- Dimming: run with `--at` set to 30 minutes after today's local sunset and `--sky-speed 60` for 2 minutes; `cat /sys/class/backlight/10-0045/brightness` should read 40, and the starting value after Escape. Tap while dimmed: full brightness for 60 s.
- `--sky-speed 720`: watch a day pass in 2 minutes.

## Phase 2 block 1: device checks (not run overnight)

- Fullscreen with `--test-workers 20` (same command as above) and watch `top` for 30 s with the browser closed (target under 10 percent CPU); write the number here.
- Look at the ants on the real screen at arm's length. Confirm shape A, or pick B or C from `docs/design/phase-2-block-1.html`.

## Phase 2 block 2: device checks (not run overnight)

- Watch the founding at `--speed 10` on the real screen for 5 minutes (about 50 sim minutes). Confirm shape A and the spoil colours, or pick another from `docs/design/phase-2-block-2.html`.
- Watch `top` while she digs (target under 10 percent CPU).
