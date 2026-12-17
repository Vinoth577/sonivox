<#
.SYNOPSIS
    Sonivox Windows installer: uv + Python 3.12, both repos side by side in
    ~/Projects, voice/Word/PowerPoint/PDF extras, Vosk model, tests.

.DESCRIPTION
    Idempotent: existing clones are fast-forward pulled, an existing model
    is kept, and re-running is safe. Requires git (winget is used for uv
    when available). Does not install Word/PowerPoint/SumatraPDF themselves.

.PARAMETER InstallDir
    Parent folder for the two clones. Default: ~/Projects

.PARAMETER DryRun
    Print the steps without changing anything.

.PARAMETER SkipModel
    Do not download the Vosk model (voice mode needs it later).

.PARAMETER SkipTests
    Do not run the core test suite at the end.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -DryRun
#>
param(
    [string]$InstallDir = (Join-Path $HOME "Projects"),
    [switch]$DryRun,
    [switch]$SkipModel,
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$CoreRepo = "https://github.com/Vinoth577/sonivox.git"
$PluginsRepo = "https://github.com/Vinoth577/sonivox-plugins.git"
$ModelUrl = "https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip"
$ModelDirName = "vosk-model-small-en-in-0.4"

function Step([string]$Message) { Write-Host "`n==> $Message" -ForegroundColor Cyan }

function Run-Step([string]$What, [scriptblock]$Action) {
    if ($DryRun) { Write-Host "[dry-run] $What" } else { & $Action }
}

function Refresh-Path {
    $machine = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}

function Clone-Or-Pull([string]$Name, [string]$Url, [string]$Path) {
    if (Test-Path (Join-Path $Path ".git")) {
        Run-Step "git pull $Name" { git -C $Path pull --ff-only origin main }
    }
    elseif (Test-Path $Path) {
        if ((Get-ChildItem $Path -Force | Measure-Object).Count -gt 0) {
            throw "$Path exists, is not empty, and is not a git clone. Move it aside and re-run."
        }
        Run-Step "git clone $Name" { git clone $Url $Path }
    }
    else {
        Run-Step "git clone $Name" { git clone $Url $Path }
    }
}

# --- uv ---------------------------------------------------------------------
Step "Checking uv"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Run-Step "install uv" {
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            winget install --id astral-sh.uv --exact --silent --accept-package-agreements --accept-source-agreements
        }
        else {
            powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
        }
        Refresh-Path
    }
    if (-not $DryRun -and -not (Get-Command uv -ErrorAction SilentlyContinue)) {
        throw "uv is still not on PATH. Open a new PowerShell window and re-run this script."
    }
}
Run-Step "uv python install 3.12" { uv python install 3.12 }

Step "Checking git"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Run-Step "install git" {
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            winget install --id Git.Git --exact --silent --accept-package-agreements --accept-source-agreements
            Refresh-Path
        }
    }
    if (-not $DryRun -and -not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw "git is required but was not found on PATH. Install Git for Windows and re-run."
    }
}

# --- Repos side by side ------------------------------------------------------
Step "Cloning/pulling repos into $InstallDir"
$corePath = Join-Path $InstallDir "sonivox"
$pluginsPath = Join-Path $InstallDir "sonivox-plugins"
Clone-Or-Pull "sonivox" $CoreRepo $corePath
Clone-Or-Pull "sonivox-plugins" $PluginsRepo $pluginsPath

# --- Python environment ------------------------------------------------------
Step "Installing core environment (voice + word + powerpoint + pdf extras)"
Run-Step "uv sync in $corePath" {
    Push-Location $corePath
    try { uv sync --extra voice --extra word --extra powerpoint --extra pdf }
    finally { Pop-Location }
}

# --- System-wide `sonivox` command -------------------------------------------
Step "Installing 'sonivox' command (user PATH)"
$binDir = Join-Path $env:LOCALAPPDATA "Programs\Sonivox"
$shimPath = Join-Path $binDir "sonivox.cmd"
Run-Step "write $shimPath and add $binDir to user PATH" {
    New-Item -ItemType Directory -Force $binDir | Out-Null
    $shim = "@echo off`r`nuv run --extra voice --extra word --extra powerpoint --extra pdf --project `"$corePath`" sonivox %*`r`n"
    Set-Content -Path $shimPath -Value $shim -Encoding Ascii
    $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -split ";" -notcontains $binDir) {
        [System.Environment]::SetEnvironmentVariable("Path", "$userPath;$binDir", "User")
    }
    Refresh-Path
}

# --- Vosk model --------------------------------------------------------------
Step "Vosk model"
$modelFinal = Join-Path $corePath "models\$ModelDirName\am\final.mdl"
if ($SkipModel) {
    Write-Host "Skipped (-SkipModel). Voice mode needs the model at models\$ModelDirName"
}
elseif (Test-Path $modelFinal) {
    Write-Host "Model already present: $modelFinal"
}
else {
    Run-Step "download Vosk model" {
        $zip = Join-Path $env:TEMP "vosk-model-small-en-in-0.4.zip"
        $modelsDir = Join-Path $corePath "models"
        New-Item -ItemType Directory -Force $modelsDir | Out-Null
        Invoke-WebRequest -Uri $ModelUrl -OutFile $zip
        Expand-Archive -Force $zip $modelsDir
        if (-not (Test-Path $modelFinal)) { throw "Model extraction did not produce $modelFinal" }
    }
}

# --- Tests -------------------------------------------------------------------
if (-not $SkipTests) {
    Step "Running core tests"
    Run-Step "uv run python -m unittest discover -s test" {
        Push-Location $corePath
        try { uv run python -m unittest discover -s test }
        finally { Pop-Location }
    }
}

# --- Apps are user-installed --------------------------------------------------
$sumatra = @(
    (Join-Path $env:LOCALAPPDATA "SumatraPDF\SumatraPDF.exe"),
    "C:\Program Files\SumatraPDF\SumatraPDF.exe"
) | Where-Object { Test-Path $_ }
if (-not $sumatra) {
    Write-Host "`nNote: SumatraPDF was not found. Install it with: winget install --id SumatraPDF.SumatraPDF" -ForegroundColor Yellow
}

Step "Done"
Write-Host "Open Word/PowerPoint/SumatraPDF, then open a NEW PowerShell window and run:  sonivox --listen"
Write-Host "(works from any folder; equivalent inside the repo: uv run sonivox --listen)"
