# Windows installer build

## Prerequisites

- Windows 10/11 x64
- Python 3.12+ on `PATH`
- Inno Setup 6 (`ISCC.exe`) — optional if you only need the PyInstaller folder
- ~2 GB free disk space for the build venv and PyInstaller output

## Build everything

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

The script:

1. creates `.venv-build`,
2. installs pinned dependencies and the GUI/OCR/ML extras,
3. runs the test-suite with the offscreen Qt platform,
4. builds `dist\HivemindNext\` with `installer\HivemindNext.spec`,
5. compiles `dist\installer\HivemindNext-0.1.0-setup.exe` if Inno Setup is found,
6. writes `dist\SHA256SUMS.txt`.

Skip tests or installer with `HMN_SKIP_TESTS=1` / `HMN_SKIP_INSTALLER=1`.
Point to a non-default Inno Setup with `ISCC_PATH`.

## Manual PyInstaller build

```powershell
python -m venv .venv-build
. .venv-build\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e ".[gui,ocr,ml,local-ai,dev]"
python -m PyInstaller --noconfirm --clean installer\HivemindNext.spec
```

## Manual Inno Setup compile

```powershell
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" installer\HivemindNext.iss
```

## Installer behaviour

- Per-user install to `%LOCALAPPDATA%\HivemindNext`; no administrator prompt.
- Windows 10/11 x64 only.
- Start Menu and optional desktop shortcut.
- Uninstall entry in Windows Settings.
- User settings in `%APPDATA%\HivemindNext` are **not** removed on uninstall, so
  upgrades preserve configuration. Users can delete local history from the app
  first if they want a complete removal.
- `SetupLogging=yes` writes an install log for troubleshooting.

## Code signing

The build script intentionally does not sign. After reviewing the artifact:

```powershell
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 `
  /a dist\installer\HivemindNext-0.1.0-setup.exe
signtool verify /pa /v dist\installer\HivemindNext-0.1.0-setup.exe
```

Publish the SHA-256 of the signed installer. Do not publish an unsigned build as
a stable release.

## Verification on a clean VM

1. Install on a clean Windows 10 and Windows 11 x64 VM.
2. Launch with Roblox running; confirm window title/size/focus and Live View.
3. Press F12 while keys are held; confirm all inputs are released.
4. Uninstall; confirm program files are removed and settings are preserved.
5. Reinstall/upgrade over the previous version; confirm settings survive.
