# Hivemind Next - Windows release build
#
# Run from an elevated-or-normal PowerShell on Windows 10/11 x64:
#   powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
#
# Produces:
#   dist\HivemindNext\                 PyInstaller onedir build
#   dist\installer\HivemindNext-0.1.0-setup.exe   (if Inno Setup is installed)
#   dist\SHA256SUMS.txt
#
# Optional environment:
#   HMN_SKIP_TESTS=1        skip the test-suite
#   HMN_SKIP_INSTALLER=1    skip the Inno Setup step
#   ISCC_PATH=C:\...\ISCC.exe
#
# Code signing is intentionally NOT automated here. Sign the installer manually
# with your release certificate (signtool) after reviewing the build.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$python = Get-Command python -ErrorAction Stop
$version = & $python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ([version]$version -lt [version]"3.12") {
    throw "Python 3.12+ is required for the Windows build; found $version"
}

Write-Host "==> Creating build virtualenv"
if (-not (Test-Path ".venv-build")) {
    & $python -m venv .venv-build
}
$py = Join-Path $Root ".venv-build\Scripts\python.exe"

Write-Host "==> Installing pinned dependencies"
& $py -m pip install --upgrade pip
& $py -m pip install -r requirements.lock
& $py -m pip install -e ".[gui,ocr,ml,local-ai,dev]"

if ($env:HMN_SKIP_TESTS -ne "1") {
    Write-Host "==> Running test-suite"
    $env:QT_QPA_PLATFORM = "offscreen"
    $env:HMN_HEADLESS = "1"
    & $py -m pytest -q
}

Write-Host "==> Building PyInstaller bundle"
& $py -m PyInstaller --noconfirm --clean installer\HivemindNext.spec

if ($env:HMN_SKIP_INSTALLER -ne "1") {
    $iscc = $env:ISCC_PATH
    if (-not $iscc) {
        $candidates = @(
            "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
            "${env:ProgramFiles}\Inno Setup 6\ISCC.exe"
        )
        $iscc = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    }
    if ($iscc) {
        Write-Host "==> Compiling Inno Setup installer"
        & $iscc installer\HivemindNext.iss
    } else {
        Write-Warning "Inno Setup (ISCC.exe) not found; skipping installer. Install Inno Setup 6 or set ISCC_PATH."
    }
}

Write-Host "==> Writing checksums"
$checksums = Get-ChildItem -Path dist -Recurse -File |
    Where-Object { $_.Extension -in @(".exe", ".whl", ".tar", ".gz") } |
    ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.FullName.Substring($Root.Length + 1) }
$checksums | Set-Content -Encoding UTF8 dist\SHA256SUMS.txt
Write-Host "Build complete. Artifacts in dist\."
