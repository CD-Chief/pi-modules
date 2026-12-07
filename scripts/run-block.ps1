# Runs blocks unattended: plan, build, review and fix, each step in a fresh Claude Code session.
# Questions come to this terminal: the script beeps, you type the answer, the same session continues.
#
# Normal use, from the repo root in PowerShell, with a menu (arrow keys, Enter, Esc):
#   .\scripts\run-block.ps1
# Without the menu:
#   .\scripts\run-block.ps1 docs/plans/phase-2-block-1.md                (one block that is already planned)
#   .\scripts\run-block.ps1 docs/plans/phase-2-block-1.md -From review   (or -From fix: pick up mid-block)
#   .\scripts\run-block.ps1 -Phase "phase 2" -MaxBlocks 1                (plan the next block, build, review, fix)
# Options: -Rounds 1, -SonnetEffort medium, -OpusEffort xhigh, -NoQuestions (stop instead of asking),
#          -MaxBudgetUsd 5 (per step, API-key billing only)
param(
    [Parameter(Position = 0)][string]$Plan,
    [string]$Phase,
    [int]$MaxBlocks = 5,
    [ValidateSet(1, 2)][int]$Rounds = 2,
    [ValidateSet('low', 'medium', 'high', 'xhigh', 'max')][string]$SonnetEffort = 'low',
    [ValidateSet('low', 'medium', 'high', 'xhigh', 'max')][string]$OpusEffort = 'high',
    [ValidateSet('build', 'review', 'fix')][string]$From = 'build',   # with a plan file: the step to start at
    [switch]$NoQuestions,
    [double]$MaxBudgetUsd = 0,          # per step; only has an effect when billed through an API key
    [string]$WorkBranch = 'dev',        # the branch all work happens on
    [string]$PlansDir = 'docs/plans',   # plan files and their -review.md files
    [string]$StatusFile = 'docs/status.md'
)

[Console]::OutputEncoding = [Text.UTF8Encoding]::new()

if ($Plan -and $Phase) { throw "Give a plan file or -Phase, not both." }
if ($Plan -and -not (Test-Path $Plan)) { throw "Plan file not found: $Plan" }

# claude on PATH, else the newest binary inside the VS Code (or Cursor) extension.
$ClaudeExe = (Get-Command claude -ErrorAction SilentlyContinue).Source
if (-not $ClaudeExe) {
    $extRoots = @("$HOME/.vscode/extensions", "$HOME/.vscode-server/extensions", "$HOME/.cursor/extensions")
    $ClaudeExe = $extRoots | ForEach-Object {
        Get-ChildItem "$_/anthropic.claude-code-*/resources/native-binary/*" -ErrorAction SilentlyContinue | Where-Object { $_.Name -in 'claude', 'claude.exe' }
    } | Sort-Object { [version](($_.FullName -split 'anthropic\.claude-code-')[1] -split '-')[0] } -Descending |
        Select-Object -First 1 -ExpandProperty FullName
}
if (-not $ClaudeExe) { throw "Claude Code not found: not on PATH and not in the VS Code or Cursor extension folder." }

# Start only from a clean work branch, so every change after this point belongs to the run.
$branch = (git branch --show-current).Trim()
if ($branch -ne $WorkBranch) { throw "Run this on $WorkBranch (now on '$branch')." }
if (git status --porcelain --untracked-files=no) { throw "Commit or stash your changes first." }

function Invoke-Beep([int[]]$Tones) {
    try { foreach ($t in $Tones) { [Console]::Beep($t, 220) } } catch { Write-Host "`a" -NoNewline }
}

# ---------- Menu (only when no plan or phase was given) ----------

# Arrow-key list. Returns the index of the chosen option; Esc cancels the whole run.
function Select-Option([string]$Title, [string[]]$Options, [int]$Default = 0) {
    $i = [math]::Max(0, [math]::Min($Default, $Options.Count - 1))
    $width = [math]::Max(20, [Console]::WindowWidth - 1)
    Write-Host "`n$Title" -ForegroundColor Cyan
    Write-Host "  Up/Down to move, Enter to choose, Esc to cancel" -ForegroundColor DarkGray
    $draw = {
        for ($n = 0; $n -lt $Options.Count; $n++) {
            $text = if ($n -eq $i) { "  * $($Options[$n])" } else { "    $($Options[$n])" }
            if ($text.Length -gt $width) { $text = $text.Substring(0, $width) }
            if ($n -eq $i) { Write-Host $text.PadRight($width) -ForegroundColor Green }
            else { Write-Host $text.PadRight($width) }
        }
    }
    & $draw
    $top = [Console]::CursorTop - $Options.Count   # measured after drawing, so scrolling cannot shift it
    [Console]::CursorVisible = $false
    try {
        while ($true) {
            $key = [Console]::ReadKey($true)
            switch ($key.Key) {
                'UpArrow' { $i = ($i - 1 + $Options.Count) % $Options.Count }
                'DownArrow' { $i = ($i + 1) % $Options.Count }
                'Home' { $i = 0 }
                'End' { $i = $Options.Count - 1 }
                'Enter' { return $i }
                'Escape' { [Console]::CursorVisible = $true; Write-Host "`nCancelled." -ForegroundColor Yellow; exit 0 }
                default {
                    $d = [int]$key.KeyChar - [int][char]'1'
                    if ($d -ge 0 -and $d -lt $Options.Count) { $i = $d }
                }
            }
            [Console]::SetCursorPosition(0, $top)
            & $draw
        }
    }
    finally { [Console]::CursorVisible = $true }
}

# Reads the review file next to a plan: how many rounds, and whether the last one is fixed or clean.
function Get-ReviewState([string]$PlanPath) {
    $rf = $PlanPath -replace '\.md$', '-review.md'
    $state = [pscustomobject]@{ Rounds = 0; LastFixed = $false; LastClean = $false; Next = 'build'; Label = 'no review yet' }
    if (-not (Test-Path $rf)) { return $state }
    $parts = [regex]::Split((Get-Content $rf -Raw), '(?m)^## Round ')
    $state.Rounds = $parts.Count - 1
    if ($state.Rounds -lt 1) { return $state }
    $lastRound = $parts[$parts.Count - 1]
    $state.LastFixed = $lastRound -match '(?m)^### Fixes'
    $state.LastClean = $lastRound -match '(?i)no blocking findings'
    $r = $state.Rounds
    if ($state.LastClean) { $state.Next = 'done'; $state.Label = "round $r clean: done" }
    elseif (-not $state.LastFixed) { $state.Next = 'fix'; $state.Label = "round $r has findings: fix next" }
    elseif ($r -lt 2) { $state.Next = 'review'; $state.Label = "round $r fixed: review next" }
    else { $state.Next = 'done'; $state.Label = "round $r fixed: done (no round 3)" }
    return $state
}

function Read-WithDefault([string]$Prompt, [string]$Default) {
    $a = Read-Host "$Prompt [$Default]"
    if ($a.Trim()) { return $a.Trim() } else { return $Default }
}

if (-not $Plan -and -not $Phase) {
    # Last choices become the defaults next time.
    $LastFile = '.run-block/last-choices.json'
    $last = $null
    try { $last = Get-Content $LastFile -Raw -ErrorAction Stop | ConvertFrom-Json } catch { }

    Write-Host "`nrun-block: plan, build, review and fix without typing commands" -ForegroundColor Cyan

    $modes = @(
        'Next block of a phase    (plan it, build, review, fix, then stop)',
        'Whole phase              (repeat block after block until the phase is done)',
        'A block already planned  (pick the plan file, then build, review, fix)'
    )
    $mode = Select-Option 'What do you want to run?' $modes ([int]$(if ($last) { $last.mode } else { 0 }))

    if ($mode -eq 2) {
        # Open blocks first (newest first), finished ones below them.
        $plans = @(Get-ChildItem "$PlansDir/*.md" -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -notlike '*-review.md' -and $_.Name -ne 'README.md' } |
            ForEach-Object { [pscustomobject]@{ File = $_; State = Get-ReviewState $_.FullName } } |
            Sort-Object @{ Expression = { $_.State.Next -eq 'done' } }, @{ Expression = { $_.File.LastWriteTime }; Descending = $true } |
            Select-Object -First 15)
        if (-not $plans.Count) { throw "No plan files in $PlansDir/." }
        $labels = $plans | ForEach-Object {
            '{0,-34} {1:dd-MM HH:mm}  {2}' -f $_.File.Name, $_.File.LastWriteTime, $_.State.Label
        }

        while ($true) {
            $p = Select-Option 'Which plan? (open blocks first, finished ones below)' $labels 0
            $Plan = "$PlansDir/" + $plans[$p].File.Name
            $st = $plans[$p].State
            if ($st.Next -ne 'done') { break }
            $name = $plans[$p].File.Name
            if ($st.Rounds -ge 2) {
                # Two rounds used: nothing left for the script to do.
                $c = Select-Option "$name is finished ($($st.Label)). There is no round 3." @('Pick another plan', 'Cancel') 0
                if ($c -eq 1) { Write-Host 'Cancelled.' -ForegroundColor Yellow; exit 0 }
            }
            else {
                $c = Select-Option "$name is finished ($($st.Label))." @('Pick another plan', 'Run round 2 anyway', 'Cancel') 0
                if ($c -eq 2) { Write-Host 'Cancelled.' -ForegroundColor Yellow; exit 0 }
                if ($c -eq 1) { break }
            }
        }

        $steps = @('build', 'review', 'fix')
        $stepLabels = @(
            'Build   (then review and fix)',
            'Review  (then fix, and review again if a round is left)',
            'Fix     the latest review round (then review again if a round is left)'
        )
        $suggest = if ($st.Next -eq 'done') { 1 } else { [array]::IndexOf($steps, $st.Next) }
        $stepLabels[$suggest] += '   (suggested)'
        $From = $steps[(Select-Option "Start at which step? ($($st.Label))" $stepLabels $suggest)]
    }
    else {
        $guess = if ($last -and $last.phase) { $last.phase } else {
            $m = [regex]::Match((Get-Content $StatusFile -Raw -ErrorAction SilentlyContinue), '(?i)phase\s+\d+')
            if ($m.Success) { $m.Value.ToLower() } else { 'phase 1' }
        }
        Write-Host ''
        $Phase = Read-WithDefault 'Phase or topic (Enter keeps the suggestion)' $guess
        $MaxBlocks = if ($mode -eq 0) { 1 } else { 5 }
    }

    # Rounds counts the whole block, including rounds already in its review file.
    $usedRounds = if ($Plan) { (Get-ReviewState $Plan).Rounds } else { 0 }
    if ($usedRounds -ge 1) {
        $Rounds = 2
        Write-Host "`nRound $usedRounds is already in the review file, so at most round 2 will run." -ForegroundColor DarkGray
    }
    else {
        $roundOpts = @('2 review rounds  (review, fix, review, fix)', '1 review round   (review, fix)')
        $Rounds = if ((Select-Option 'How many review rounds?' $roundOpts $(if ($last -and $last.rounds -eq 1) { 1 } else { 0 })) -eq 1) { 1 } else { 2 }
    }

    $levels = @('low', 'medium', 'high', 'xhigh', 'max')
    $SonnetEffort = $levels[(Select-Option 'Sonnet effort (build and fix)' $levels ([array]::IndexOf($levels, $(if ($last) { $last.sonnet } else { 'low' }))))]
    $OpusEffort = $levels[(Select-Option 'Opus effort (plan and review)' $levels ([array]::IndexOf($levels, $(if ($last) { $last.opus } else { 'high' }))))]

    $askOpts = @('Ask me here and wait for my answer', 'Stop the run at the first question')
    $NoQuestions = [bool](Select-Option 'When Claude has a question' $askOpts $(if ($last -and $last.noQuestions) { 1 } else { 0 }))

    $what = if ($Plan) { "$Plan from $From" } elseif ($MaxBlocks -eq 1) { "next block of $Phase" } else { "all of $Phase (at most $MaxBlocks blocks)" }
    $summary = "Run $what | $Rounds round(s) | Sonnet $SonnetEffort | Opus $OpusEffort | " + $(if ($NoQuestions) { 'stop at questions' } else { 'ask me' })
    if ((Select-Option $summary @('Start', 'Cancel') 0) -ne 0) { Write-Host 'Cancelled.' -ForegroundColor Yellow; exit 0 }

    try {
        New-Item -ItemType Directory -Force (Split-Path $LastFile) | Out-Null
        @{ mode = $mode; phase = $Phase; rounds = $Rounds; sonnet = $SonnetEffort; opus = $OpusEffort; noQuestions = [bool]$NoQuestions } |
            ConvertTo-Json | Set-Content $LastFile -Encoding UTF8
    }
    catch { }
}

$RunName = if ($Plan) { [IO.Path]::GetFileNameWithoutExtension($Plan) } else { ($Phase -replace '\W+', '-') }
# Not under test-results/: Playwright empties that folder whenever a step runs it.
$LogDir = Join-Path '.run-block/logs' ("{0}-{1}" -f $RunName, (Get-Date -Format 'yyyyMMdd-HHmm'))
New-Item -ItemType Directory -Force $LogDir | Out-Null
$StartHead = (git rev-parse HEAD).Trim()
$RunStarted = Get-Date

# An API key in the environment would be billed instead of the subscription.
Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue

$Rules = @'
You are running from a script. AskUserQuestion is not available. When a step tells you to ask the owner (a decision, a missing fact, approval of a design demo), do not guess: write your questions as a short numbered list, each with the options you see and your recommendation, then end with VERDICT: BLOCKED. The owner's answer arrives as the next message in this same session; then continue the step.
Do not enter plan mode. Where a step needs the owner's approval (a design demo, a plan before it is final), open the file in the owner's browser (Windows: start "" FILE, macOS: open FILE, Linux: xdg-open FILE), then ask for approval the same way, with VERDICT: BLOCKED.
Otherwise the last line of your reply must be exactly one of:
VERDICT: PLANNED PLANFILE (plan-next wrote and committed a plan; PLANFILE is its path, for example docs/plans/phase-2-block-1.md)
VERDICT: PHASE_DONE (plan-next found no open block left in this phase; plan nothing)
VERDICT: DONE (build or fix finished and committed)
VERDICT: CLEAN (review found no blocking findings)
VERDICT: FINDINGS (review found blocking findings)
'@

$step = 0

function Format-Short([string]$Text, [int]$Max = 140) {
    $t = ($Text -replace '\s+', ' ').Trim()
    if ($t.Length -gt $Max) { $t = $t.Substring(0, $Max - 3) + '...' }
    return $t
}

function Format-Tool($c) {
    $i = $c.input
    $detail = switch ($c.name) {
        { $_ -in 'Bash', 'PowerShell' } { $i.command; break }
        { $_ -in 'Read', 'Edit', 'Write' } { $i.file_path; break }
        { $_ -in 'Grep', 'Glob' } { $i.pattern; break }
        'Skill' { $i.skill; break }
        'Agent' { $i.description; break }
        default { '' }
    }
    return Format-Short "$($c.name) $detail"
}

# Runs claude once with stream-json output and prints what it does as it happens.
function Invoke-Claude([string[]]$ClaudeArgs, [string]$Log) {
    $script:LastResult = $null
    $null = & $ClaudeExe @ClaudeArgs | ForEach-Object {
        $line = "$_"
        try { Add-Content -Path $Log -Value $line -Encoding UTF8 -ErrorAction Stop }
        catch { New-Item -ItemType Directory -Force (Split-Path $Log) | Out-Null; Add-Content -Path $Log -Value $line -Encoding UTF8 -ErrorAction SilentlyContinue }
        try { $ev = $line | ConvertFrom-Json -ErrorAction Stop } catch { Write-Host $line -ForegroundColor DarkGray; return }
        $indent = if ($ev.parent_tool_use_id) { '      | ' } else { '' }   # subagent turns
        switch ($ev.type) {
            'assistant' {
                foreach ($c in @($ev.message.content)) {
                    if ($c.type -eq 'text' -and $c.text.Trim()) { Write-Host ($indent + $c.text.Trim()) }
                    elseif ($c.type -eq 'tool_use') { Write-Host ("$indent  - " + (Format-Tool $c)) -ForegroundColor DarkCyan }
                }
            }
            'user' {
                foreach ($c in @($ev.message.content)) {
                    if ($c.type -eq 'tool_result' -and $c.is_error) {
                        $t = if ($c.content -is [string]) { $c.content } else { (@($c.content) | ForEach-Object { $_.text }) -join ' ' }
                        Write-Host ("$indent    ! " + (Format-Short $t 200)) -ForegroundColor Yellow
                    }
                }
            }
            'result' { $script:LastResult = $ev }
        }
    }
    return [pscustomobject]@{ Code = $LASTEXITCODE; Result = $script:LastResult }
}

function Wait-ForOwner {
    $Host.UI.RawUI.WindowTitle = 'run-block: waiting for your answer'
    Invoke-Beep 880, 660
    Write-Host "`nClaude is waiting for you. Type your answer on one line (empty line = stop the run)." -ForegroundColor Magenta
    $answer = Read-Host 'Answer'
    $Host.UI.RawUI.WindowTitle = 'run-block: running'
    return ($answer -replace '"', "'")
}

# One workflow step, with as many question-and-answer turns as it needs. Returns Verdict and Arg.
function Invoke-Step([string]$Prompt, [string]$Model, [string]$Effort, [string[]]$Expected) {
    $script:step++
    $log = Join-Path $LogDir ("{0:D2}-{1}.jsonl" -f $script:step, ($Prompt -split ' ')[0].TrimStart('/'))
    $started = Get-Date
    $sessionName = "run-block {0:D2} {1}" -f $script:step, ($Prompt -replace '^/', '' -replace '\s.*/', ' ')
    $common = @('--output-format', 'stream-json', '--verbose', '--forward-subagent-text',
        '--model', $Model, '--effort', $Effort,
        '--permission-mode', 'auto', '--permission-prompts', 'none',
        '--append-system-prompt', $Rules)
    if ($MaxBudgetUsd -gt 0) { $common += @('--max-budget-usd', "$MaxBudgetUsd") }
    Write-Host "`n=== [$($started.ToString('HH:mm'))] $Prompt ($Model, effort $Effort) ===" -ForegroundColor Cyan
    $Host.UI.RawUI.WindowTitle = "run-block: $Prompt"

    $claudeArgs = @('-p', $Prompt, '-n', $sessionName) + $common
    while ($true) {
        $run = Invoke-Claude $claudeArgs $log
        if ($run.Code -ne 0 -or -not $run.Result -or $run.Result.is_error) {
            Write-Host "Stopped: claude failed (exit code $($run.Code)). Log: $log" -ForegroundColor Red; exit 1
        }
        $found = [regex]::Matches([string]$run.Result.result, 'VERDICT: (PLANNED|PHASE_DONE|DONE|CLEAN|FINDINGS|BLOCKED)(?:[ \t]+(\S+))?')
        $last = if ($found.Count) { $found[$found.Count - 1] } else { $null }
        $verdict = if ($last) { $last.Groups[1].Value } else { 'MISSING' }

        if ($verdict -eq 'BLOCKED' -and -not $NoQuestions) {
            $answer = Wait-ForOwner
            if (-not $answer) { Write-Host "Stopped by you. Resume by hand: claude --resume $($run.Result.session_id)" -ForegroundColor Yellow; exit 1 }
            $claudeArgs = @('-p', $answer, '--resume', $run.Result.session_id) + $common
            continue
        }
        break
    }

    $mins = [math]::Round(((Get-Date) - $started).TotalMinutes, 1)
    Write-Host ("    {0}: {1} min, {2} turns, about `${3:N2} at API prices" -f $verdict, $mins, $run.Result.num_turns, $run.Result.total_cost_usd) -ForegroundColor DarkGray

    if ($Expected -notcontains $verdict) {
        Write-Host "Stopped: verdict was $verdict. Resume by hand: claude --resume $($run.Result.session_id)" -ForegroundColor Yellow; exit 1
    }
    if (git status --porcelain --untracked-files=no) { Write-Host "Stopped: the step left uncommitted changes." -ForegroundColor Yellow; exit 1 }
    if ((git branch --show-current).Trim() -ne $WorkBranch) { Write-Host "Stopped: the step left the $WorkBranch branch." -ForegroundColor Yellow; exit 1 }
    return [pscustomobject]@{ Verdict = $verdict; Arg = $last.Groups[2].Value }
}

function Show-Summary([string]$Message) {
    $Host.UI.RawUI.WindowTitle = 'run-block: finished'
    Invoke-Beep 660, 880
    $mins = [math]::Round(((Get-Date) - $RunStarted).TotalMinutes)
    Write-Host "`n$Message ($mins min in total)" -ForegroundColor Green
    Write-Host "Commits made by this run (nothing pushed, long tests not run):" -ForegroundColor DarkGray
    git log --oneline "$StartHead..HEAD"
    Write-Host "Logs: $LogDir" -ForegroundColor DarkGray
}

function Invoke-Block([string]$BlockPlan, [string]$From = 'build') {
    $review = $BlockPlan -replace '\.md$', '-review.md'
    if ($From -eq 'build') { $null = Invoke-Step "/build $BlockPlan" 'sonnet' $SonnetEffort @('DONE') }
    if ($From -eq 'fix') { $null = Invoke-Step "/fix $review" 'sonnet' $SonnetEffort @('DONE') }
    # Rounds already in the review file count, so a block never gets a third round.
    $already = (Get-ReviewState $BlockPlan).Rounds
    if ($From -eq 'review' -and $already -ge $Rounds) {
        Write-Host "`nNothing to run: $BlockPlan already has $already review round(s), and there is no round 3." -ForegroundColor Yellow
        exit 0
    }
    for ($round = $already + 1; $round -le $Rounds; $round++) {
        $r = Invoke-Step "/review-block $BlockPlan" 'opus' $OpusEffort @('CLEAN', 'FINDINGS')
        if ($r.Verdict -eq 'CLEAN') { return "review round $round clean" }
        $null = Invoke-Step "/fix $review" 'sonnet' $SonnetEffort @('DONE')
    }
    return "$Rounds review round(s) used; the last fixes were not reviewed"
}

if ($Plan) {
    $how = Invoke-Block $Plan $From
    Show-Summary "Block done: $how."
    exit 0
}

$done = @()
for ($i = 1; $i -le $MaxBlocks; $i++) {
    $p = Invoke-Step "/plan-next $Phase" 'opus' $OpusEffort @('PLANNED', 'PHASE_DONE')
    if ($p.Verdict -eq 'PHASE_DONE') {
        Show-Summary "Phase done. Blocks this run: $($done -join '; '). Run the long tests, then merge $WorkBranch into main."
        exit 0
    }
    if (-not $p.Arg -or -not (Test-Path $p.Arg)) { Write-Host "Stopped: plan-next did not name an existing plan file ('$($p.Arg)')." -ForegroundColor Yellow; exit 1 }
    $how = Invoke-Block $p.Arg
    $done += "$($p.Arg) ($how)"
}
if ($MaxBlocks -eq 1) { Show-Summary "Next block done: $($done -join '; ')." }
else { Show-Summary "Stopped after $MaxBlocks blocks (the limit for one run). Blocks: $($done -join '; ')." }
