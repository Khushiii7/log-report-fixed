# Run Harbor-style validation locally (Docker Desktop must be running)

$ErrorActionPreference = "Stop"
$TaskRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$EnvDir = Join-Path $TaskRoot "environment"
$SolutionDir = Join-Path $TaskRoot "solution"
$TestsDir = Join-Path $TaskRoot "tests"
$LogsDir = Join-Path $TaskRoot "_verifier_run_logs"

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null

Write-Host "Building Docker image..."
Push-Location $EnvDir
docker build -t log-report-task .
Pop-Location

function Invoke-TaskRun {
    param(
        [string]$Name,
        [string]$PreTestCommand
    )

    Write-Host "`n=== $Name ==="

    $inner = @"
set -uo pipefail
mkdir -p /logs/verifier
rm -f /app/report.json
$PreTestCommand
bash /tests/test.sh
echo REWARD:$(cat /logs/verifier/reward.txt)
python3 - <<'PY'
import json
from pathlib import Path
summary = json.loads(Path('/logs/verifier/ctrf.json').read_text())['results']['summary']
print('CTRF:' + json.dumps(summary))
PY
"@

    $output = docker run --rm `
        -v "${SolutionDir}:/solution:ro" `
        -v "${TestsDir}:/tests:ro" `
        log-report-task `
        bash -lc $inner 2>&1

    $output | Set-Content (Join-Path $LogsDir "${Name}_run_pytest_output.log")

    $reward = ($output | Select-String -Pattern '^REWARD:(.+)$' | ForEach-Object { $_.Matches[0].Groups[1].Value.Trim() })
    $ctrfLine = ($output | Select-String -Pattern '^CTRF:(.+)$' | ForEach-Object { $_.Matches[0].Groups[1].Value.Trim() })

    if (-not $reward) { throw "Could not parse reward for $Name" }
    if (-not $ctrfLine) { throw "Could not parse ctrf summary for $Name" }

    $reward | Set-Content (Join-Path $LogsDir "${Name}_reward.txt") -NoNewline
    $ctrfLine | ConvertFrom-Json | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $LogsDir "${Name}_ctrf.json")

    Write-Host "reward.txt = $reward"
    Write-Host "ctrf summary = $ctrfLine"
}

Invoke-TaskRun -Name "oracle" -PreTestCommand "bash /solution/solve.sh"
Invoke-TaskRun -Name "nop" -PreTestCommand "true"

Write-Host "`nDone. Paste from _verifier_run_logs/:"
Write-Host "  oracle_reward.txt + oracle_ctrf.json"
Write-Host "  nop_reward.txt + nop_ctrf.json"
