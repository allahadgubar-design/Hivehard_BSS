# Prototype 0.1 — Vertical Slice Report

**Version:** 0.1.0
**Date:** 2026-12-09
**Scope:** Specification §20 "First developer task: vertical prototype"
**Status:** Functional on the headless/backend-agnostic path; Windows GUI compiled but not runtime-verified in this Linux sandbox.

---

## 1. What was built

A complete vertical slice proving the architecture:

```
capture → vision → GameState → planner/FSM → Safety Gate → input → metrics
                                  │
                                  └→ replay recorder → deterministic replay/simulation
```

| Requirement (§20) | Implementation | Evidence |
| --- | --- | --- |
| PySide6 main window | `gui/app.py`, `gui/windows/main_window.py`, 5 pages, bridge | compiled; runtime requires a display (see limitations) |
| Find Roblox window, show title/size/focus | `platform/windows/window.py`, headless mock, Dashboard/Runtime panel | `MockWindowProvider`, GUI wiring |
| Capture target-window frame → Live View | `platform/windows/capture.py`, `gui/widgets/frame_view.py` | headless frames pushed through the same pipeline |
| Detect 2–3 UI elements | anchors: backpack bar, honey panel, hive marker, field marker, warning banner, dialog box | vision tests + measured metrics below |
| GameState with confidence + timestamp | `vision/game_state.py`, `core/types.py` | unit + integration tests |
| Observe Mode + Replay recording | `AutomationEngine` (observe never executes), `replay/recorder.py` | integration + replay tests |
| F12 emergency stop → release_all | `safety/emergency_stop.py`, engine panic callback, hotkey wiring | latency test ≤ 250 ms |
| No input until explicit confirmation | `automation.enabled` gate + GUI confirmation dialog | `test_automate_requires_explicit_user_confirmation` |
| Tests: focus loss / stale frame / low confidence / panic stop | `tests/integration/test_engine_safety.py` | all passing |

Additionally implemented: event bus, validated YAML config, redacting JSON logger,
SQLite storage (WAL, FK, migrations), settings store, metrics collector, task manager,
state manager, service registry, diagnostics collector + previewable debug bundle,
AI gateway with local/cloud advisors (advisor-only), synthetic frame generator.

## 2. How to run

### Linux / CI (headless, no display)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.lock
python -m pytest            # 107 passed, 1 skipped
python -m hivemind_next.app.bootstrap   # scripted observe-mode demo, writes replays/<run-id>/
```

### Windows 10/11 x64

```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install ".[gui,ocr,ml,local-ai,dev]"
python -m hivemind_next.app.bootstrap
```

The app starts in **Observe** mode. Selecting **Automate** prompts for an explicit
confirmation; until then no input is sent to Roblox. `F12` always releases all inputs
and halts the engine.

## 3. Measured results

All numbers below can be reproduced with `python scripts/measure_prototype.py` on the
synthetic 1920×1080 frame set (no Roblox session was available in the build sandbox).

### 3.1 Test-suite

```
107 passed, 1 skipped (GUI smoke test requires a display) in ~5.4 s
```

### 3.2 Emergency-stop latency (200 trials)

| Metric | Value | Requirement |
| --- | --- | --- |
| p50 | 0.002 ms | ≤ 250 ms |
| p95 | 0.003 ms | ≤ 250 ms |
| max | 0.062 ms | ≤ 250 ms |

### 3.3 Anchor detection (200 randomised synthetic frames)

| Anchor | Precision | Recall |
| --- | --- | --- |
| backpack_bar | 1.000 | 1.000 |
| honey_panel | 1.000 | 0.990 |
| hive_marker | 1.000 | 1.000 |
| field_marker | 1.000 | 1.000 |
| warning_banner | 1.000 | 1.000 |
| dialog_box | 1.000 | 1.000 |

Backpack fill measurement: mean absolute error **0.0021**, max **0.0045**.

### 3.4 Gather loop

10/10 simulated sessions reached `GATHER → RETURN → CONVERT → VERIFY` (spec target ≥ 9/10).
Replay of a recorded run through a fresh planner reproduced identical states/actions
(determinism test).

### 3.5 Safety tests

| Scenario | Result |
| --- | --- |
| Focus loss while keys held | keys released, no new press/move, action rejected `target_window_not_focused` |
| Stale frame | input released, no plan produced, no input |
| Persistently low confidence | `WAIT_USER`, no input |
| F12 panic | all held keys released, engine halted, ≤ 250 ms |
| Automate without confirmation | degrades to observe, no input |
| Cloud image sharing | `PermissionError` without consent; off by default |

## 4. Design notes

* **None means unknown.** `backpack_fill=None` is never coerced to `0.0`; the FSM
  recovers instead of guessing.
* **Temporal confirmation.** Backpack full/empty requires `backpack_confirm_frames`
  agreeing observations; a single conflicting frame yields unknown. Monotonic ramps
  (gathering/draining) are accepted without crossing a decision threshold early.
* **Warm-up is bounded.** The FSM stays in `OBSERVE` for a few low-confidence frames
  (estimator warm-up), then falls back to `WAIT_USER`; a transient unknown backpack
  during a fill change is tolerated for two frames before `RECOVER`.
* **Safety Gate order:** panic → STOP → expiry → action-kind allow-list → route
  allow-list → duration bound → focus/target → confidence → irreversible confirmation.
* **AI is advisor-only.** `AIGateway` returns validated plan dictionaries; it has no
  reference to the input controller and cannot execute anything.
* **Replay determinism.** Recorded `GameState` values are replayed through a fresh
  `Planner`; states/actions must match exactly.

## 4.1 Release 0.1.0 additions

The packaged release adds:

- a committed synthetic vision dataset (`assets/dataset`, 24 labelled 960×540
  frames) and a dataset regression test;
- a committed synthetic replay scenario (`assets/replays/prototype-0.1`) used by
  the determinism test;
- a privacy control that deletes local sessions, replays and logs while keeping
  settings/routes, with a GUI button and a security test;
- PyInstaller/Inno Setup build scripts, CI/release workflows, security/privacy
  documentation and a release checklist.

## 5. Known limitations (Prototype 0.1)

1. **No real Roblox validation yet.** The sandbox is Linux without a display or Roblox;
   all vision/loop metrics are measured on deterministic synthetic frames. The Windows
   backends (Win32 window discovery, GDI BitBlt capture, SendInput, RegisterHotKey) are
   implemented behind `sys.platform == "win32"` guards but have not been exercised on a
   real Windows machine. Windows.Graphics.Capture is not implemented yet; BitBlt is the
   documented fallback.
2. **GUI runtime unverified here.** PySide6 imports and all GUI modules compile, but the
   sandbox lacks `libGL`, so `QApplication` could not be instantiated. The GUI must be
   smoke-tested on Windows before release.
3. **OCR** uses a dependency-free template digit reader for tests. Tesseract is wired as
   the production default but requires the external binary; PaddleOCR is not integrated.
4. **Token AI is disabled by default** and only colour-blob detection exists; utility
   scoring/route deviation is post-MVP.
5. **Navigation** is route-ID based; no waypoint editor or real route execution yet.
6. **Not implemented yet:** knowledge base, quests, planters, hive/economy modules,
   Telegram/Discord/remote control, plugins, updater, installer, self-learning engine.
   These are explicitly post-MVP in the specification and were deliberately not stubbed
   with fake success.
7. **Cloud AI** adapter is a minimal HTTP shell; no provider-specific adapters or
   credential-store integration yet. Image sharing is hard-blocked without consent.

## 6. Next steps

1. Run the Windows spike on a real machine: window discovery, WGC capture, SendInput,
   DPI/focus behaviour, and F12 latency (Sprint 0/2 acceptance).
2. Record a small real-frame dataset and re-measure anchor precision/recall.
3. Add waypoint routes and the field→hive→convert scenario against real frames.
4. Harden GUI startup (close DB on exit, thread-safe bridge) and add pytest-qt smoke
   tests on Windows.
5. Then proceed to Sprint 5 (basic automation) with the same Safety Gate contract.
