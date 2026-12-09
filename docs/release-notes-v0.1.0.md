# Hivemind Next v0.1.0 — Prototype Release

**Released:** 2026-12-09
**Build:** `0.1.0`
**License:** GPL-3.0-or-later

This is the first packaged release of Hivemind Next. It delivers the vertical
slice required by specification §20: window discovery, capture, vision, game
state, planning, safety gating, bounded input, observe mode, replay and the F12
emergency stop — plus the tests, documentation and build scripts needed to verify
and reproduce it.

It is **not** the full MVP of §14. Real-Roblox validation, installer testing and
the remaining game/integration modules are still outstanding. See
[`known-limitations.md`](known-limitations.md).

## Highlights

- **Safety-first control loop.** No action reaches the keyboard/mouse without
  passing the Safety Gate; AI is advisor-only and has no input access.
- **F12 panic stop** releases all inputs, stops the engine and cancels background
  tasks; measured callback latency is far below the 250 ms requirement.
- **Observe Mode by default.** The app records and analyses without sending input.
  `Automate` requires an explicit confirmation and otherwise degrades to
  `Observe`.
- **Replay and deterministic simulation.** Recorded runs reload and reproduce
  identical planner decisions; a committed synthetic scenario guards against
  regressions.
- **Committed synthetic vision dataset** with labelled anchors and a regression
  test.
- **Privacy controls.** No Roblox credentials, no telemetry, cloud image sharing
  off by default, and a one-click local-history deletion.

## Artifacts

| Artifact | Purpose |
| --- | --- |
| `hivemind_next-0.1.0-py3-none-any.whl` | Python package (install with pip) |
| `hivemind_next-0.1.0.tar.gz` | Source distribution |
| `SHA256SUMS.txt` | SHA-256 checksums for the Python artifacts |
| `HivemindNext-0.1.0-setup.exe` | Windows per-user installer (built by the release workflow on a Windows runner) |
| `SHA256SUMS-windows.txt` | SHA-256 checksum for the Windows installer |

All artifacts are built by the release workflow (Python package on
`ubuntu-latest`, installer on `windows-latest` from `installer/HivemindNext.iss`)
and attached to the GitHub release. The workflow downloads the published assets
back and verifies them against both checksum files before it reports success.

The Windows installer has **not** been installed on a clean Windows 10/11 VM for
this release; verify its checksum and test it before production use.

## Install

### Windows

1. Download the installer and `SHA256SUMS-windows.txt`.
2. Verify: `Get-FileHash .\HivemindNext-0.1.0-setup.exe -Algorithm SHA256` and
   compare it with the value in `SHA256SUMS-windows.txt`.
3. Run the installer (per-user, no administrator rights).
4. Launch **Hivemind Next**, start Roblox, and confirm the window appears on the
   Dashboard.

### From source

```powershell
pip install -r requirements.lock
pip install -e ".[gui,ocr,ml,local-ai,dev]"
python -m hivemind_next.app.bootstrap
```

### Python package

```bash
pip install hivemind_next-0.1.0-py3-none-any.whl
python -m hivemind_next.app.bootstrap
```

## Verification summary

| Check | Result |
| --- | --- |
| Test-suite | 107 passed, 1 skipped (GUI requires a display) |
| F12 panic latency p50 / p95 / max | 0.002 / 0.003 / 0.062 ms |
| Anchor precision / recall (synthetic) | 1.000 / 0.990–1.000 |
| Backpack fill error (mean / max) | 0.0021 / 0.0045 |
| Simulated gather cycles reaching CONVERT + VERIFY | 10/10 |
| Replay determinism | identical states/actions |
| Cloud image sharing without consent | blocked (`PermissionError`) |
| Secrets in debug bundle / settings export | none detected |

Reproduce with `python scripts/measure_prototype.py`.

## Known issues

- Windows capture/input/GUI/installer were not runtime-tested in the release
  build environment (Linux, no display). They require a clean Windows 10/11 VM
  pass before a stable release.
- The installer is unsigned; SmartScreen may warn.
- OCR in tests uses a template digit reader; Tesseract needs its external binary.
- Token AI, navigation routes, knowledge base, quests, planters, hive/economy,
  integrations, plugins, updater and installer tests are post-MVP and not
  implemented.

## Upgrade / uninstall

- Settings live in `%APPDATA%\HivemindNext\config.yaml` and are preserved across
  upgrades and uninstall.
- Use **Settings → Delete local history** to remove sessions, replays and logs.
- Uninstall from Windows Settings; program files are removed, user data is kept.

## Legal

Automation may violate Roblox or Bee Swarm Simulator rules; account sanctions
cannot be guaranteed against. This is an independent implementation and does not
copy Project Hivemind or Natro Macro source code.
