#Requires -Version 5.1
<#
.SYNOPSIS
    One-time setup for RAASTA on Windows 11 (backend venv, Python deps, .env, frontend deps).
.EXAMPLE
    cd RAASTA
    powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
#>
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

Write-Host "== RAASTA setup ==" -ForegroundColor Cyan
Write-Host "Project root: $Root"

$PythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCmd) {
    throw "Python was not found. Install Python 3.11 or newer (64-bit) and tick 'Add python.exe to PATH'."
}
Write-Host ("Python: " + (& python --version 2>&1))

$Venv = Join-Path $Backend ".venv"
$PythonExe = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Host "Creating backend virtual environment..."
    & python -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Python virtual environment." }
}

Write-Host "Installing backend dependencies..."
& $PythonExe -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $PythonExe -m pip install -r (Join-Path $Backend "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed. See the pip output above." }

$EnvExample = Join-Path $Root ".env.example"
$EnvTarget = Join-Path $Backend ".env"
if (-not (Test-Path $EnvTarget)) {
    Copy-Item -LiteralPath $EnvExample -Destination $EnvTarget
    Write-Host "Created backend\.env from .env.example. Add Sarvam credentials only if you need live voice."
} else {
    Write-Host "backend\.env already exists - left unchanged."
}

$NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $NpmCmd) {
    throw "npm was not found. Install Node.js 20 or newer (LTS, 64-bit) and reopen PowerShell."
}
Write-Host ("Node: " + (& node --version 2>&1))
Write-Host "Installing frontend dependencies..."
Push-Location -LiteralPath $Frontend
try {
    & $NpmCmd.Source install --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed. See the npm output above." }
} finally {
    Pop-Location
}

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Next: powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1"
Write-Host "Then open http://127.0.0.1:5173 and press 'Start with Voice' (opens the synthetic VoltForge demo)."
