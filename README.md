# Hivemind Next

> Intelligent automation for **Bee Swarm Simulator** — computer vision + local/cloud AI,
> built around a strict *observe → verified state → plan → safety gate → bounded action →
> measured result* loop. No memory reading, no injection, no anti-cheat bypass.

This repository contains **Hivemind Next 0.1.0**, the packaged **Prototype 0.1**
vertical slice (see [`docs/prototype-0.1.md`](docs/prototype-0.1.md)). It proves
the architecture end-to-end before the full feature set is layered on top.

> **Release status:** [v0.1.0](https://github.com/allahadgubar-design/Hivehard_BSS/releases/tag/v0.1.0)
> is published with the Python package, the Windows installer and checksum files;
> the release workflow builds both on their native runners and verifies the
> published assets against the checksums. The installer is unsigned and still
> needs a clean Windows 10/11 VM pass. See
> [`docs/known-limitations.md`](docs/known-limitations.md).

## Status

| Area | 0.1.0 |
| ---- | ------------- |
| Project skeleton, event bus, config, logging, SQLite | ✅ |
| Platform abstraction (Windows + headless for dev/test) | ✅ |
| Vision pipeline (6 anchors, OCR plug-in, token detection) + GameState estimator | ✅ |
| Safety core (permissions, action gate, emergency stop) | ✅ |
| Planning FSM (11-state gather loop) | ✅ |
| Replay recorder / player / simulator + committed scenario | ✅ |
| PySide6 GUI (Dashboard, Live View, Settings, Logs, Diagnostics) | ✅ (Windows; needs display) |
| Committed synthetic vision dataset + regression test | ✅ |
| Privacy controls (cloud off, redaction, delete local history) | ✅ |
| Cross-platform unit / security / replay / safety / integration tests | ✅ 107 passed, 1 skipped |
| Windows installer build (PyInstaller + Inno Setup, CI on `windows-latest`) | ✅ built and attached |
| Real Roblox validation, installer VM tests, code signing | ⛔ pending |

## Measured results (0.1.0)

Measured on the deterministic synthetic frame set (reproduce with
`python scripts/measure_prototype.py`); see
[`docs/prototype-0.1.md`](docs/prototype-0.1.md) for the full report.

| Metric | Result | Target |
| --- | --- | --- |
| Test-suite | 107 passed, 1 skipped | all green |
| F12 panic-stop latency (p50 / p95 / max) | 0.002 / 0.003 / 0.062 ms | ≤ 250 ms |
| Anchor precision / recall (6 anchors) | 1.000 / 0.990–1.000 | ≥ 0.95 |
| Backpack-fill absolute error (mean / max) | 0.0021 / 0.0045 | — |
| Simulated gather cycles reaching CONVERT + VERIFY | 10/10 | ≥ 9/10 |
| Replay determinism | identical states/actions | required |

## Install

### Windows

Download `HivemindNext-0.1.0-setup.exe` from the
[Releases](https://github.com/allahadgubar-design/Hivehard_BSS/releases) page,
verify its SHA-256 against `SHA256SUMS-windows.txt`, and run it. The installer is
per-user and does not require administrator rights. The app starts in
**Observe** mode; **Automate** requires an explicit confirmation and `F12` is
always the emergency stop.

### From source

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e ".[gui,ocr,ml,local-ai,dev]"
python -m hivemind_next.app.bootstrap
```

For a headless demo: `HMN_HEADLESS=1 python -m hivemind_next.app.bootstrap`.

## Documentation

- [User guide](docs/user-guide.md) — install, modes, F12, settings, troubleshooting.
- [Developer guide](docs/developer-guide.md) — architecture, tests, adding modules, release build.
- [Module map and API contracts](docs/module-map.md).
- [Security report](docs/security-report.md) and [security policy](SECURITY.md).
- [Privacy](PRIVACY.md).
- [Release notes](docs/release-notes-v0.1.0.md), [changelog](CHANGELOG.md),
  [release checklist](docs/release-checklist.md).
- [Known limitations](docs/known-limitations.md).

## Architecture

```
Roblox Window
    │
    ▼
Capture Service ──► Frame Queue ──► Vision Pipeline
                                      │
                                      ▼
                                Game State Model
                                      │
Knowledge DB ────────────────────────┤
                                      ▼
                                Task Planner
                                      │
                                      ▼
                                Decision Engine
                                      │
                                      ▼
                                  Safety Gate
                                      │
                                      ▼
                                Input Controller
                                      │
                                      ▼
                              Keyboard / Mouse
```

The AI gateway (local Ollama / cloud adapters) is an *advisor only* — it can propose
actions, but nothing reaches the keyboard or mouse without passing through the
Safety Gate, which checks permissions, window focus, time limits and the panic signal.

## Quick start (development / Linux CI)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.lock
pytest                      # runs the cross-platform test-suite (headless backend)
```

The headless backend lets the entire automation + vision + planning + safety stack be
exercised without Windows, a display, or Roblox. On Windows the same code paths run
against the real `platform/windows` backend (Win32 window discovery, GDI BitBlt
capture, SendInput, RegisterHotKey). Windows Graphics Capture is the documented
production target but is not implemented yet.

## Quick start (Windows desktop)

```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install ".[gui,ocr,ml,local-ai,dev]"
python -m hivemind_next.app.bootstrap
```

The app starts in **Observe** mode: it watches the game and records a Replay, but never
sends input to Roblox until you explicitly switch to Assist/Automate and confirm.

## Release build

```bash
python scripts/build_release.py        # sdist + wheel + SHA256SUMS
```

```powershell
# Windows 10/11 x64 with Python 3.12+ and Inno Setup 6:
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

The Windows script builds the PyInstaller bundle, compiles the per-user installer
and writes checksums. Code signing is intentionally manual; see
[`installer/README.md`](installer/README.md).

## Safety model

* `F12` is a hard panic key: it cancels all tasks, releases every held key/button, and
  moves the program to `STOPPED` — with higher priority than the AI, planner and plugins.
* No input is sent to a window that is not the confirmed target (focus-loss guard).
* Cloud image sharing is **off by default**; frames leave the machine only after
  explicit, revocable consent.
* Secrets are never written to logs, URLs, argv or diagnostic bundles.

## Legal

Automation may violate Roblox / Bee Swarm Simulator rules; account sanctions cannot be
guaranteed against. This is an independent implementation written from the functional
specification; it does not copy Project Hivemind or Natro Macro source code.

## License

GPL-3.0-or-later.
