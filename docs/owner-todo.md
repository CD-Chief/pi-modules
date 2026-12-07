# Owner to-do

Things the owner does by hand.

- Open VS Code (and Claude Code) in `~/modules`, not `~`, so the repo commands load. Accept the workspace trust prompt once; until then the read-only allowlist in `.claude/settings.json` is ignored.
- Run blocks unattended from a terminal in `~/modules`: `pwsh scripts/run-block.ps1` (PowerShell 7.7 is installed in `/opt/microsoft/powershell/7`). Close the browser demo first to save memory.
