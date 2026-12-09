# Security Report — Hivemind Next 0.1.0

**Date:** 2026-12-09
**Scope:** Prototype 0.1 release (vertical slice, specification §20)
**Verdict:** No known critical or high-severity vulnerabilities in the implemented
scope. Several security-relevant areas are **not implemented or not verified**
and are listed as gaps rather than claimed as controls.

## 1. Threat model and controls

| Threat | Impact | Control | Evidence |
| --- | --- | --- | --- |
| Input sent to the wrong window | Keys/mouse affect another application | `SafetyGate` rejects game-affecting actions when focus/target is absent; engine calls `release_all()` on focus loss | `test_focus_loss_releases_input_and_never_presses`, `test_focus_loss_releases_held_keys` |
| Held keys after stop/panic/error | Stuck movement, unintended input | `EmergencyStop.trigger` runs release callbacks synchronously; engine and `Application` register release/cancel callbacks | `test_panic_stop_releases_all_and_halts_within_250ms`, `test_panic_cancels_background_tasks` |
| Panic key latency | Unsafe input continues | F12 is handled by the platform hotkey manager and the engine checks the flag before every step | p95 0.003 ms, max 0.062 ms over 200 trials (headless callback path) |
| Acting on stale pixels | Wrong decision from an old frame | Engine refuses to plan on frames older than `max_frame_age_ms` (default 2000 ms), releases input and records a `stale_frame` event | `test_stale_frame_releases_input_and_does_not_plan` |
| Low-confidence state | Random input on ambiguous screens | FSM warms up briefly, then enters `WAIT_USER`; engine releases inputs in `WAIT_USER`/`RECOVER`/`STOPPED`; gate blocks actions below `min_state_confidence` | `test_persistently_low_confidence_waits_for_user_without_input`, `test_low_confidence_blocks_game_affecting_actions` |
| AI directly controlling input | Model output reaches keyboard/mouse | `AIGateway` is advisor-only and has no input-controller reference; planner actions still pass the gate; model plan JSON is schema-validated | `test_ai_never_receives_input_controller`, `test_invalid_model_plan_is_rejected` |
| Cloud image leakage | Private game frames leave the machine | `cloud_enabled` and `image_sharing_consent` default to false; `analyze_frame`/`CloudProvider.analyze_image` raise `PermissionError` without consent | `test_cloud_defaults_to_off`, `test_gateway_refuses_images_without_consent` |
| Secrets in logs/bundles | Credential disclosure | Redaction patterns and key hints applied before formatting; `to_safe_dict` redacts cloud keys; bundle preview lists exact files | `test_json_log_formatter_redacts_extra_fields`, `test_debug_bundle_contains_no_secrets` |
| Unauthorized automation | Input without user intent | `automation.enabled` defaults false; requesting `automate` degrades to `observe`; GUI asks for confirmation | `test_automate_requires_explicit_user_confirmation`, `test_automate_executes_only_after_confirmation` |
| Irreversible action without confirmation | Unintended purchase/conversion | Gate requires explicit confirmation for actions marked irreversible | `test_irreversible_action_needs_confirmation` |
| Diagnostic archive leaks screen/identity | Privacy exposure | Bundle is local-only, previewed before export, contains redacted logs and safe settings; no auto-upload | `test_debug_bundle_contains_no_secrets`, user guide |
| Malicious replay/config | Arbitrary code execution | Replay stores typed JSON only; config is Pydantic `extra=forbid`; no code is deserialized | Config validation tests; `GameState`/`Action` `from_dict` only |
| Unsigned update | Malicious binary | Not implemented in 0.1.0 | **Gap** — see §4 |

## 2. Implemented security controls

1. **Safety Gate as a single choke point.** Every action goes through
   `SafetyGate.validate`; there is no alternate input path in the engine.
2. **Fixed check order** (panic, STOP, expiry, kind, route, duration, focus,
   target, confidence, irreversible) so a later check cannot weaken an earlier
   one.
3. **Panic priority.** `EmergencyStop` is a process-wide event; the engine checks
   it before every step and the `Application` cancels background tasks on panic.
4. **No credential handling.** No Roblox password, cookie or session-token code
   paths exist. Cloud keys are runtime-only and redacted.
5. **Cloud consent.** Image sharing is hard-blocked without explicit consent.
6. **Secret redaction.** Keys matching secret hints, bearer tokens, long blobs and
   `user:pass@host` URLs are scrubbed before logs/bundles.
7. **Typed actions.** `Action` carries only enumerated kinds and validated
   parameters; no shell, URL or arbitrary text reaches the input controller.
8. **Delete local history.** Sessions, observations, actions, metrics, model runs,
   replays and logs can be erased from the UI; settings/routes are preserved.
9. **No telemetry.** The application performs no automatic network calls. Cloud
   calls occur only when explicitly configured and consented.
10. **Per-user install.** The installer script uses `PrivilegesRequired=lowest`
    and `%LOCALAPPDATA%`, avoiding administrator rights.

## 3. Verification evidence

- Test-suite: **107 passed, 1 skipped** (GUI smoke test requires a display).
- Panic latency: p50 0.002 ms, p95 0.003 ms, max 0.062 ms over 200 trials
  (headless callback path; Windows hotkey path not measured here).
- Anchor precision/recall on 200 randomised synthetic frames: 1.000 precision,
  0.990–1.000 recall across 6 anchors.
- Committed dataset (24 frames at 960×540): all anchors ≥ 0.95 precision/recall;
  backpack fill error ≤ 0.03.
- Replay: committed synthetic scenario replays through a fresh planner with
  identical states/actions.
- Secret scan: debug bundle and settings export tests assert the fake API key is
  absent.

## 4. Known gaps and unverified areas

1. **Windows runtime not verified in this build environment.** The Win32
   capture/input/hotkey code compiles but was not executed on Windows here. A
   real-machine spike must verify focus semantics, SendInput, hotkey delivery and
   capture compatibility.
2. **Installer built by CI but not install-tested.** The release workflow
   compiles the installer on a Windows runner. Install, upgrade, uninstall and
   settings-preservation tests remain pending on a clean VM.
3. **No code signing.** The installer is unsigned; checksum verification is the
   only integrity control in this release. A signed installer and signed updates
   are required for a stable public release.
4. **No updater.** Signature verification, staged update, rollback and key
   rotation are not implemented.
5. **No plugin sandbox or remote-control authentication.** Those subsystems are
   not implemented; their security requirements remain design-only.
6. **Cloud adapter is a shell.** No provider-specific adapter, credential-store
   integration, spend limit or circuit breaker.
7. **No external audit/penetration test.** The report reflects internal review
   and automated tests only.
8. **No SBOM or dependency vulnerability scanning.** `requirements.lock` pins
   versions but is not a formal SBOM.
9. **Synthetic-only vision metrics.** Real Roblox frames, anti-cheat interactions
   and varied UI scales are unmeasured.
10. **Debug bundle content.** The bundle is previewed, but the user must still
    review it; it can contain recent log lines and safe settings.

## 5. Recommendations before a stable release

1. Run the Windows spike and installer tests on clean Windows 10/11 VMs.
2. Obtain a code-signing certificate; sign the installer and publish a
   signature-verified update mechanism.
3. Replace BitBlt with Windows Graphics Capture and re-measure capture latency.
4. Add a real labelled frame dataset and re-measure vision metrics.
5. Add an SBOM and dependency scanning to CI.
6. Implement plugin isolation and authenticated remote control before exposing
   those features.
7. Commission an external security review of the input path and updater.
