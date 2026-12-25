#Requires -Version 5.1
<#
.SYNOPSIS
    Packages the RAASTA project into RAASTA_COMPLETE_PROJECT.zip next to the RAASTA folder.
.DESCRIPTION
    Excludes node_modules, Python virtual environments, __pycache__, build caches,
    local uploads, local SQLite databases and .env files with credentials.
    No real secrets are included.
.EXAMPLE
    cd RAASTA
    powershell -ExecutionPolicy Bypass -File .\scripts\package.ps1
    powershell -ExecutionPolicy Bypass -File .\scripts\package.ps1 -OutputPath "C:\Temp\RAASTA_COMPLETE_PROJECT.zip"
#>
param(
    [string]$OutputPath = ""
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$ProjectDir = Join-Path $Root "RAASTA"
if (-not (Test-Path $ProjectDir)) { $ProjectDir = $Root }
if (-not (Test-Path (Join-Path $ProjectDir "README.md"))) {
    throw "README.md not found in project root ($ProjectDir). Run this script from the RAASTA project."
}
if (-not $OutputPath) {
    $OutputPath = Join-Path (Split-Path -Parent $ProjectDir) "RAASTA_COMPLETE_PROJECT.zip"
}
$OutputPath = [System.IO.Path]::GetFullPath($OutputPath)

$Required = @(
    "README.md",
    "docs\PROJECT_OVERVIEW.md",
    "docs\sarvam-agent\agent-instructions.md",
    ".env.example",
    "backend\requirements.txt",
    "backend\app\main.py",
    "frontend\package.json",
    "frontend\src\App.tsx"
)
foreach ($rel in $Required) {
    if (-not (Test-Path (Join-Path $ProjectDir $rel))) {
        throw "Required file missing before packaging: $rel"
    }
}

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

if (Test-Path $OutputPath) { Remove-Item -LiteralPath $OutputPath -Force }
$OutputDir = Split-Path -Parent $OutputPath
if (-not (Test-Path $OutputDir)) { New-Item -ItemType Directory -Path $OutputDir | Out-Null }

# Paths are relative to the RAASTA folder and always use forward slashes.
$ExcludePatterns = @(
    '(^|/)node_modules/',
    '(^|/)\.venv/',
    '(^|/)venv/',
    '(^|/)__pycache__/',
    '(^|/)\.pytest_cache/',
    '(^|/)\.mypy_cache/',
    '(^|/)\.ruff_cache/',
    '(^|/)dist/',
    '(^|/)\.vite/',
    '(^|/)coverage/',
    '(^|/)data/uploads/',
    '(^|/)\.git/',
    '(^|/)\.env$',
    '(^|/)\.env\.(?!example$)',
    '(^|/)data/.*\.db(-.*)?$',
    '(^|/)data/.*\.sqlite',
    '(^|/)_schema_dump\.json$',
    '(^|/)_dump_schema\.py$',
    '(^|/)_make_seed\.py$',
    '\.log$',
    '\.tsbuildinfo$',
    '(^|/)\.DS_Store$'
)

$Zip = [System.IO.Compression.ZipFile]::Open($OutputPath, [System.IO.Compression.ZipArchiveMode]::Create)
$Count = 0
try {
    $Files = Get-ChildItem -LiteralPath $ProjectDir -Recurse -File -ErrorAction SilentlyContinue
    foreach ($File in $Files) {
        $Relative = $File.FullName.Substring($ProjectDir.Length + 1).Replace('\', '/')
        $Skip = $false
        foreach ($Pattern in $ExcludePatterns) {
            if ($Relative -match $Pattern) { $Skip = $true; break }
        }
        if ($Skip) { continue }
        if ($File.Name -eq "RAASTA_COMPLETE_PROJECT.zip") { continue }
        $EntryName = "RAASTA/" + $Relative
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $Zip, $File.FullName, $EntryName, [System.IO.Compression.CompressionLevel]::Optimal
        ) | Out-Null
        $Count++
    }
} finally {
    $Zip.Dispose()
}

$Info = Get-Item -LiteralPath $OutputPath
if (-not $Info -or $Info.Length -le 0) {
    throw "ZIP packaging failed or the archive is empty."
}
Write-Host ""
Write-Host "ZIP created successfully." -ForegroundColor Green
Write-Host ("  Path:  " + $Info.FullName)
Write-Host ("  Files: " + $Count)
Write-Host ("  Size:  " + [math]::Round($Info.Length / 1MB, 2) + " MB")
