# Hivemind Next 0.1.0 — User Guide

Hivemind Next observes the Roblox window, estimates the Bee Swarm Simulator state
from the image, and can perform a limited gather loop. **It starts in Observe
mode and never sends input until you explicitly enable automation.**

## Requirements

- Windows 10 or Windows 11 x64.
- Roblox with Bee Swarm Simulator.
- No administrator rights required for the per-user installer.
- Running from source requires Python 3.12+.

## Install

### Option A — Windows installer

1. Download `HivemindNext-0.1.0-setup.exe` from the repository's Releases page.
2. Verify its SHA-256 against `SHA256SUMS.txt` (PowerShell:
   `Get-FileHash .\HivemindNext-0.1.0-setup.exe -Algorithm SHA256`).
3. Run the installer. It installs per-user under
   `%LOCALAPPDATA%\HivemindNext` and creates a Start Menu shortcut.
4. Launch **Hivemind Next**.

> The installer is not code-signed. Windows SmartScreen may show a warning.
> Verify the checksum before running.

### Option B — From source (Python 3.12+)

```powershell
git clone https://github.com/allahadgubar-design/Hivehard_BSS.git
cd HivemindNext
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e ".[gui,ocr,ml,local-ai,dev]"
python -m hivemind_next.app.bootstrap
```

For a headless demo (no GUI, scripted synthetic session):

```powershell
$env:HMN_HEADLESS = "1"
python -m hivemind_next.app.bootstrap
```

## First run

1. **Start Roblox** and open Bee Swarm Simulator.
2. In Hivemind Next, open **Dashboard**. The app looks for a window whose title
   matches `*Roblox*` (configurable in Settings).
3. Check **Window**, **Focus**, **Backpack** and **Honey**. If the window is not
   found, adjust **Target window glob** in Settings and save.
4. Open **Live View**. You should see the captured frame. Use **Hide private
   areas** if you plan to share a screenshot.
5. **Settings → OCR backend**: the test suite uses `template`; for real game
   text choose `tesseract` after installing the Tesseract binary.
6. Select a mode:
   - **Observe** — captures, analyses, records replay, sends no input.
   - **Assist** — records proposed actions, still sends no input in this release.
   - **Automate** — sends approved keyboard/mouse input. The GUI asks for an
     explicit confirmation before enabling it.
7. Press **Start**. The FSM runs the gather loop; the Dashboard shows the state.

## Emergency stop

**F12** is a global panic key. It:

- releases every held key and mouse button,
- stops the automation engine,
- cancels background tasks,
- moves the app to `STOPPED`.

F12 has higher priority than the AI, the planner and any plugin. There is also a
**Stop (F12)** button on the Dashboard.

## Settings

| Setting | Meaning |
| --- | --- |
| Mode | Observe / Assist / Automate |
| Min state confidence | Actions are blocked below this confidence (default 92%) |
| Stop hotkey | Panic key (default F12) |
| Capture FPS | Frame capture rate (default 8) |
| Target window glob | Window title pattern used to find Roblox |
| OCR backend | `tesseract`, `paddle`, `dummy` or `template` |
| Enable cloud AI | Off by default; requires an endpoint and key at runtime |
| Allow cloud image sharing | Off by default; hard-blocked without consent |
| Delete local history | Clears sessions, replays and logs; keeps settings/routes |

Settings are stored in `%APPDATA%\HivemindNext\config.yaml` (Windows) or
`~/.config/hivemind_next/config.yaml` (Linux/macOS).

## Replays and diagnostics

- Replays are written to `replays/<run-id>/` and contain `events.jsonl`,
  `run.json` and captured frames. They can be replayed without Roblox.
- **Diagnostics → Build debug bundle** previews the exact files that would be
  exported. Nothing is written or sent until you confirm. The bundle contains
  system info, safe settings, recent errors and redacted logs — never API keys.

## Privacy

The app does not request or store your Roblox password, cookies or session
tokens. It does not send telemetry. Cloud image sharing is off by default. See
[`PRIVACY.md`](../PRIVACY.md).

## Troubleshooting

| Problem | What to do |
| --- | --- |
| `Window: -` / no frame | Make sure Roblox is running; adjust **Target window glob**; restart the app. |
| Blank Live View | The capture backend may be blocked by the game's anti-cheat or GPU settings. Try borderless/windowed mode; check Logs for capture errors. |
| Low confidence / WAIT_USER | Improve lighting/UI scale, recalibrate, or lower the confidence threshold only if you accept the risk. |
| No input in Automate | Confirm the mode and the confirmation dialog; check that `automation.enabled` is true; the Safety Gate may be rejecting actions — see Logs. |
| GUI does not start | Install PySide6: `pip install ".[gui]"`. On Linux, install the Qt platform plugin and run with `QT_QPA_PLATFORM=offscreen` for tests. |
| Tesseract missing | Install the Tesseract binary and ensure it is on `PATH`, or use `template` for synthetic frames. |
| F12 does nothing | Check that another application has not reserved the key; use the Dashboard Stop button; inspect Logs. |

## Uninstall

Use **Windows Settings → Apps → Installed apps → Hivemind Next → Uninstall**.
Program files are removed. Settings, replays and logs under your user profile are
preserved by design. To remove them too, use **Delete local history** first, then
delete `%APPDATA%\HivemindNext`.

## Legal

Automation may violate Roblox or Bee Swarm Simulator rules. Account sanctions
cannot be guaranteed against. This is an independent implementation; it does not
copy Project Hivemind or Natro Macro source code. See `LICENSE` (GPL-3.0-or-later).
