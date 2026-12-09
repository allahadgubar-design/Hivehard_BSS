# Hivemind Next — Developer Guide

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e ".[dev]"         # add [gui,gui-test,ocr,ml,local-ai] for the full app
python -m pytest
```

The default platform backend is chosen automatically: `windows` on Windows,
`headless` elsewhere. The headless backend is a legitimate test fake, not a
critical-path stub: it lets the entire control/vision/safety stack run without a
display, Roblox or Windows.

## Repository layout

```
src/hivemind_next/
  app/         bootstrap, lifecycle/composition root
  core/        types, config, event bus, engine, task/state/service managers
  platform/    base contracts + windows/ + headless/ backends
  vision/      calibration, anchors, OCR, token detection, state estimator, pipeline
  planning/    gather FSM, planner
  safety/      redaction, permissions, Safety Gate, emergency stop
  ai/          gateway + local/cloud providers (advisor-only)
  storage/     SQLite database, typed settings
  analytics/   metrics collector
  replay/      recorder, player, deterministic simulator
  diagnostics/ logger, collector, debug bundle
  gui/         PySide6 app, main window, pages, widgets, dialogs
tests/         unit, integration, vision, replay, security, gui
assets/        synthetic dataset and committed replay scenario
installer/     PyInstaller spec, Inno Setup script
scripts/       dataset/replay generation, measurement, release build
docs/          user/developer/security/release documentation
```

## Architecture and invariants

```
capture → vision → GameState → planner/FSM → Safety Gate → input → metrics
                                  │
                                  └→ replay → deterministic replay/simulation
```

Non-negotiable invariants:

1. **AI never controls input.** `AIGateway` only returns validated plan
   dictionaries. It has no reference to the input controller. Every action still
   passes through `SafetyGate.validate`.
2. **Every control action passes the gate.** The check order is panic → STOP →
   expiry → action-kind allow-list → route allow-list → duration bound →
   focus/target presence → confidence → irreversible confirmation.
3. **Unknown is not zero.** `GameState.backpack_fill=None` means "not observed".
   Never coerce it to `0.0` or `False`.
4. **F12 is highest priority.** It releases inputs, stops the engine and cancels
   background tasks. No planner, AI or plugin may override it.
5. **Cloud is off by default.** Image sharing requires explicit consent and is
   hard-blocked otherwise.
6. **Secrets are redacted before persistence.** Use the redaction helpers; never
   format a key into a log message, URL, argv or bundle.
7. **No fake success.** Unimplemented functions raise `NotImplementedError` or
   return `Unavailable`; headless fakes are only for tests.

## Core data contracts

- `Frame` — captured image + metadata (`frame_id`, timestamp, size, focus, stale).
- `Detection` — label, bbox, confidence, source, extra.
- `Observation` — per-frame vision output (detections, OCR text, tokens, notes).
- `GameState` — temporally-consistent state with `observed_at`, `confidence`,
  optional `backpack_fill`, `at_hive`, `current_field`, warnings.
- `Action` — typed `MOVE|PRESS|RELEASE|WAIT|STOP`, validated parameters, expiry,
  max duration. It cannot carry shell commands, URLs or arbitrary text to input.
- `ActionDecision` — gate result (`allowed`, approved action, reason).

All value objects implement `to_dict()`/`from_dict()` for replay and storage.

## The gather FSM

`planning/state_machine.py` implements `IDLE`, `OBSERVE`, `SELECT_FIELD`,
`MOVE_TO_FIELD`, `GATHER`, `RETURN`, `CONVERT`, `VERIFY`, `RECOVER`, `WAIT_USER`,
`STOPPED`. Transitions require observable conditions where possible. Bounded
tolerances (`warmup_frames`, `unknown_grace_frames`) prevent a couple of
ambiguous frames from deadlocking the loop while a persistent fault still falls
back to `WAIT_USER`/`RECOVER`.

## Vision

`CalibrationProfile` stores anchors as fractions of the frame, so detectors are
resolution-independent. `detect_anchors` measures the backpack bar and detects
honey panel, hive/field markers, warning banner and dialog border lines.
`StateEstimator` requires `backpack_confirm_frames` agreeing observations within
`backpack_confirm_window_ms`; a conflicting frame yields `backpack_fill=None`.
Monotonic ramps (gathering/draining) are accepted but cannot cross the full/empty
decision early.

Regenerate the committed dataset after changing a detector:

```bash
python scripts/generate_dataset.py
python scripts/generate_replay_scenario.py
python -m pytest tests/vision tests/replay
```

## Tests

```bash
python -m pytest -q
```

Layers:

- `tests/unit` — config, redaction, types, FSM, gate, emergency stop, storage,
  task manager.
- `tests/vision` — anchors, OCR, estimator, pipeline, committed dataset.
- `tests/integration` — engine focus-loss, stale-frame, low-confidence, panic,
  observe/automate confirmation, database recording.
- `tests/replay` — recorder/player/simulator determinism, committed scenario.
- `tests/security` — cloud consent, plan validation, debug-bundle secret scan,
  delete-local-history.
- `tests/gui` — Qt smoke test, skipped automatically when no display/`libGL`.

## Adding a module

1. Define the data contract in `core/types.py` or a module-local dataclass with
   `to_dict`/`from_dict`.
2. Keep platform access behind `platform/base.py` interfaces.
3. Never import the input controller from AI/planning code. Produce `Action`
   objects and let the engine pass them through the gate.
4. Add unit tests and a replay/vision regression where applicable.
5. Document the module in `docs/module-map.md` and update `CHANGELOG.md`.
6. Do not add a dependency without a justification, license check and a pinned
   version in `requirements.lock`.

## Building a release

### Python artifacts (any OS)

```bash
python scripts/build_release.py
```

Produces `dist/*.whl`, `dist/*.tar.gz` and `dist/SHA256SUMS.txt`.

### Windows installer

On Windows 10/11 x64 with Python 3.12+ and Inno Setup 6:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

The script creates a build venv, installs pinned dependencies, runs the tests,
builds the PyInstaller onedir bundle, compiles the installer, and writes
checksums. Code signing is intentionally manual; sign the resulting `.exe` with
your release certificate after review.

## Release process

1. Update `CHANGELOG.md` and the version in `pyproject.toml`,
   `installer/HivemindNext.iss` and `installer/HivemindNext.spec` if needed.
2. Run the full test-suite and `python scripts/measure_prototype.py`.
3. Build Python artifacts and the Windows installer on a clean Windows 10/11 VM.
4. Verify install, launch, F12, focus-loss, upgrade and uninstall on the VM.
5. Generate and publish SHA-256 checksums; sign the installer if a certificate
   is available.
6. Create the GitHub release with notes, artifacts and checksums.
7. Mark the checklist items in `docs/release-checklist.md`.

## Debugging

- `Logs` page shows the redacted live stream.
- `Diagnostics → Build debug bundle` previews the files before export.
- Use `Application.delete_local_history()` to clear sessions/replays/logs.
- Set `HMN_HEADLESS=1` to force the headless demo; `HMN_REPLAY_DIR`,
  `HMN_DATA_DIR`, `HMN_LOG_DIR` and `HMN_CONFIG` override storage paths.
