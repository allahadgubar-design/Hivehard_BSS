# Module map and API contracts

| Module | Responsibility | Key API | Must not |
| --- | --- | --- | --- |
| `core/types.py` | Typed, serialisable value contracts | `Frame`, `Detection`, `Observation`, `GameState`, `Action`, `ActionDecision` | Coerce unknown values to zero/false |
| `core/config.py` | Validated YAML configuration, secret-safe export | `AppConfig`, `load_config`, `save_config`, `to_safe_dict` | Persist secrets in plaintext |
| `core/event_bus.py` | Decoupled pub/sub with sync/async handlers | `EventBus.subscribe`, `emit`, `emit_async` | Block the caller on async handlers |
| `core/engine.py` | Authoritative control loop and replay recording | `AutomationEngine.start`, `step`, `stop`, `emergency_stop` | Execute an action that bypassed the gate |
| `core/task_manager.py` | Periodic background tasks | `TaskManager.schedule`, `cancel`, `cancel_all` | Keep running after panic |
| `core/state_manager.py` | Observable runtime snapshot | `StateManager.get`, `update` | Store secrets in `extra` |
| `core/service_registry.py` | Shared service lookup | `ServiceRegistry.register`, `get`, `get_typed` | Hide construction cycles |
| `platform/base.py` | Platform contracts | `WindowProvider`, `FrameCapture`, `InputController`, `HotkeyManager` | Contain game strategy |
| `platform/windows/*` | Win32 discovery, BitBlt capture, SendInput, hotkeys | `create_windows_bundle` | Run on non-Windows without guards |
| `platform/headless/*` | Scriptable test backend | `create_headless_bundle`, `push_frame`, `simulate_f12` | Be mistaken for a production backend |
| `vision/calibration.py` | Resolution-independent anchors | `CalibrationProfile.absolute`, `roi_of`, `default_profile` | Hard-code absolute pixels |
| `vision/anchors.py` | UI anchor detection and backpack measurement | `detect_anchors`, `measure_backpack_fill` | Guess when a detector disagrees |
| `vision/ocr.py` | OCR backends | `make_ocr`, `OcrBackend.read` | Send frames to a cloud OCR without consent |
| `vision/objects.py` | Colour-blob token detection | `detect_tokens`, `detect_objects` | Claim utility/route scoring (not implemented) |
| `vision/game_state.py` | Temporal state estimator | `StateEstimator.update`, `reset` | Confirm state on a single conflicting frame |
| `vision/pipeline.py` | Frame → Observation + GameState | `VisionPipeline.analyze`, `reset` | Perform input |
| `planning/state_machine.py` | Pure gather FSM | `GatherStateMachine.start`, `step`, `force_stop` | Access platform/input |
| `planning/planner.py` | FSM + session context | `Planner.start_session`, `plan`, `force_stop` | Bypass the Safety Gate |
| `safety/permissions.py` | User-authorised kinds/routes | `PermissionSet.from_config`, `allows_action_kind`, `allows_route` | Escalate beyond config |
| `safety/gate.py` | Single approval choke point | `SafetyGate.validate` | Approve unpermitted/unsafe actions |
| `safety/emergency_stop.py` | Process-wide panic flag | `EmergencyStop.trigger`, `register_release_callback`, `clear` | Allow a failing callback to block release |
| `safety/redaction.py` | Secret scrubbing | `redact_text`, `redact_mapping`, `redact_structured` | Log raw secrets |
| `ai/gateway.py` | Advisor-only model access | `AIGateway.propose_plan`, `explain`, `analyze_frame` | Hold an input controller or execute actions |
| `ai/providers/*` | Provider adapters | `Provider.generate_text`, `health_check`, `validate_plan_json` | Return unvalidated commands |
| `storage/database.py` | SQLite persistence | `insert_*`, `list_*`, `clear_history`, `close` | Store credentials |
| `storage/settings.py` | Typed key/value preferences | `SettingsStore.set`, `get`, `get_int`, `get_bool` | Store secrets |
| `analytics/metrics.py` | Session metrics | `MetricsCollector.record_*`, `summary` | Invent honey-per-hour values |
| `replay/recorder.py` | Ordered replay event log | `ReplayRecorder.add_*`, `save`, `load` | Record secrets or raw unrelated screens |
| `replay/player.py` | Typed replay reader | `ReplayPlayer.iter_states`, `iter_plans`, `open` | Re-execute input |
| `replay/simulator.py` | Deterministic planner replay | `ReplaySimulator.replay`, `compare` | Depend on wall-clock time |
| `diagnostics/logger.py` | Redacting JSON logs + ring buffer | `setup_logging`, `get_ring`, `clear_ring` | Write unredacted records |
| `diagnostics/collector.py` | Safe diagnostics gathering | `collect_system_info`, `collect_recent_errors`, `render_bundle` | Collect unrelated personal data |
| `diagnostics/debug_bundle.py` | Preview-then-export bundle | `DebugBundle.prepare`, `export`, `cleanup` | Export without user confirmation |
| `gui/*` | PySide6 interface | `run_gui`, `MainWindow`, pages, `GuiBridge` | Block the Qt event loop with CV/AI |
| `app/lifecycle.py` | Composition root | `Application.start`, `stop`, `close`, `delete_local_history` | Hide unsafe defaults |
| `app/bootstrap.py` | Entry point | `main`, `_headless_demo` | Start automation without user action |
