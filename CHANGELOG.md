# Changelog

All notable changes to Hivemind Next are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-09 — Prototype Release

First packaged release. It contains the vertical slice required by specification
§20 and the release engineering needed to build and verify it. It is **not** the
MVP described in §14: real-Roblox validation, installer tests and the remaining
game modules are still outstanding (see `docs/known-limitations.md`).

### Added

- Core automation loop: capture → vision → `GameState` → planner/FSM → Safety Gate
  → input controller → metrics, with replay recording at every step.
- Platform abstraction with a Windows backend (Win32 window discovery, GDI
  BitBlt capture, SendInput, RegisterHotKey) and a scriptable headless backend
  for CI/Linux.
- Vision pipeline: 6 UI anchors (backpack bar, honey panel, hive marker, field
  marker, warning banner, dialog box), dependency-free template digit OCR,
  colour-blob token detection, temporal state estimator with confidence.
- 11-state gather FSM with bounded warm-up, transient-unknown tolerance and
  recovery to a safe state.
- Safety Gate with a fixed check order: panic → STOP → expiry → action-kind
  allow-list → route allow-list → duration bound → focus/target → confidence →
  irreversible confirmation.
- F12 emergency stop that releases all inputs, stops the engine and cancels
  background tasks; verified to run in well under 250 ms.
- SQLite storage (WAL, foreign keys, migrations), typed settings store, metrics
  collector, task manager, state manager and service registry.
- Replay recorder/player/simulator and a committed synthetic replay scenario.
- PySide6 GUI: Dashboard, Live View, Settings, Logs, Diagnostics; explicit
  confirmation before Automate; previewable debug bundle.
- Privacy control to delete local sessions, replays and logs while preserving
  settings, routes and calibration profiles.
- Committed synthetic vision dataset (24 labelled 960×540 frames) and a
  dataset regression test.
- Release engineering: PyInstaller spec, Inno Setup script, Windows build
  script, Python sdist/wheel build script, CI/release workflows, security and
  privacy documentation.

### Security

- No Roblox credential, cookie or session-token handling.
- Cloud image sharing is off by default and hard-blocked without consent.
- Secrets are redacted before logging and before diagnostic bundles are written.
- AI providers are advisor-only and have no reference to the input controller.
- Model plan JSON is schema-validated before it can influence anything.

### Fixed / hardened during release preparation

- Normalised `ActionKind` permission checks across enum/string representations.
- Added a stale-frame guard that releases input and refuses to plan on old pixels.
- Made `Automate` degrade to `Observe` until the operator explicitly enables it.
- Replaced the variance-based dialog detector with a border-line detector so
  bright in-world tokens no longer look like dialogs.
- Registered all services at construction time (registry was previously only
  populated by the panic callback).
- Added a delete-local-history control and its test.

### Known limitations

See `docs/known-limitations.md`. The most important: no real Roblox session was
available in the build sandbox, the Windows GUI/installer were not runtime-tested
here, and the updater/plugin/remote-control/game-module layers are not implemented.
