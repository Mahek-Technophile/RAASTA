#Requires -Version 5.1
<#
.SYNOPSIS
    Runs RAASTA backend tests, frontend typecheck, frontend tests and production build.
.EXAMPLE
    cd RAASTA
    powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
#>
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$PythonExe = Join-Path $Backend ".venv\Scripts\python.exe"
$NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
$Failed = $false

function Write-StepResult {
    param([string]$Name, [bool]$Ok)
    if ($Ok) {
        Write-Host ("PASSED  " + $Name) -ForegroundColor Green
    } else {
        Write-Host ("FAILED  " + $Name) -ForegroundColor Red
        $script:Failed = $true
    }
}

if (-not (Test-Path $PythonExe)) { throw "Backend .venv not found. Run .\scripts\setup.ps1 first." }
if (-not $NpmCmd) { throw "npm not found. Install Node.js 20 or newer." }

Write-Host "== Backend tests (pytest) ==" -ForegroundColor Cyan
Push-Location -LiteralPath $Backend
try {
    & $PythonExe -m pytest -q
    Write-StepResult "Backend pytest" ($LASTEXITCODE -eq 0)
} finally {
    Pop-Location
}

if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Write-Host "Frontend dependencies missing. Run .\scripts\setup.ps1 first." -ForegroundColor Red
    exit 1
}

Push-Location -LiteralPath $Frontend
try {
    Write-Host "== Frontend typecheck ==" -ForegroundColor Cyan
    & $NpmCmd.Source run typecheck
    Write-StepResult "Frontend typecheck" ($LASTEXITCODE -eq 0)

    Write-Host "== Frontend tests (Vitest) ==" -ForegroundColor Cyan
    & $NpmCmd.Source test
    Write-StepResult "Frontend Vitest" ($LASTEXITCODE -eq 0)

    Write-Host "== Frontend production build ==" -ForegroundColor Cyan
    & $NpmCmd.Source run build
    Write-StepResult "Frontend build" ($LASTEXITCODE -eq 0)
} finally {
    Pop-Location
}

Write-Host ""
if ($Failed) {
    Write-Host "One or more checks failed. Read the output above." -ForegroundColor Red
    exit 1
}
Write-Host "All RAASTA checks passed." -ForegroundColor Green
