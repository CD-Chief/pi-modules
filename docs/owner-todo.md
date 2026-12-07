# Owner to-do

Things the owner does by hand.

- Open VS Code (and Claude Code) in `~/modules`, not `~`, so the repo commands load. Accept the workspace trust prompt once; until then the read-only allowlist in `.claude/settings.json` is ignored.
- Run blocks unattended from a terminal in `~/modules`: `pwsh scripts/run-block.ps1` (PowerShell 7.7 is installed in `/opt/microsoft/powershell/7`). Close the browser demo first to save memory.
- Overnight, with no questions: `setsid nohup pwsh scripts/run-block.ps1 -Autonomous -EndPhase 2 > .run-block/overnight.log 2>&1 &` (drop `-EndPhase 2` to run every phase), then `tail -f .run-block/overnight.log` to watch (Ctrl+C stops only the watching). Stop it with `pkill -f run-block.ps1`. In the morning read `docs/owner-review.md`: every choice Claude made for you, with the demos to look at. Long checks are not run overnight.
