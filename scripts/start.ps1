#Requires -Version 5.1
<#
.SYNOPSIS
    Starts the RAASTA backend (http://127.0.0.1:8000) and frontend (http://127.0.0.1:5173) in two PowerShell windows.
.EXAMPLE
    cd RAASTA
    powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
#>
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$PythonExe = Join-Path $Backend ".venv\Scripts\python.exe"
$NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue

if (-not (Test-Path $PythonExe)) {
    throw "Backend virtual environment not found at $PythonExe. Run .\scripts\setup.ps1 first."
}
if (-not $NpmCmd) {
    throw "npm was not found. Install Node.js 20 or newer and reopen PowerShell."
}
if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    throw "Frontend dependencies are not installed. Run .\scripts\setup.ps1 first."
}

$EnvTarget = Join-Path $Backend ".env"
if (-not (Test-Path $EnvTarget)) {
    Copy-Item -LiteralPath (Join-Path $Root ".env.example") -Destination $EnvTarget
    Write-Host "Created backend\.env from .env.example (Sarvam credentials blank = text-guide demo mode)."
}

Write-Host "Starting RAASTA backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$BackendCommand = "Set-Location -LiteralPath '$Backend'; & '$PythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $BackendCommand)

Start-Sleep -Seconds 2

Write-Host "Starting RAASTA frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
$FrontendCommand = "Set-Location -LiteralPath '$Frontend'; & '$($NpmCmd.Source)' run dev"
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $FrontendCommand)

Start-Sleep -Seconds 4
Write-Host ""
Write-Host "RAASTA is starting." -ForegroundColor Green
Write-Host "  App:      http://127.0.0.1:5173"
Write-Host "  API:      http://127.0.0.1:8000/health"
Write-Host "  API docs: http://127.0.0.1:8000/docs"
Write-Host ""
Write-Host "Two new PowerShell windows were opened (backend and frontend). Press Ctrl+C in each window to stop a server."
Write-Host "If a port is busy, stop the old process (Get-NetTCPConnection -LocalPort 8000,5173) and run this script again."

try {
    Start-Process "http://127.0.0.1:5173"
} catch {
    Write-Host "Open http://127.0.0.1:5173 in your browser manually."
}
