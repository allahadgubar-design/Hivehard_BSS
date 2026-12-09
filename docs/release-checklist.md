# Release checklist — v0.1.0

Status legend: ✅ done and verified in this environment · ⚠️ done but not
runtime-verified here · ⛔ not done / blocked.

## Source and tests

- ✅ Version bumped to 0.1.0 in `pyproject.toml` and installer metadata.
- ✅ Test-suite green: 107 passed, 1 skipped (GUI smoke test needs a display).
- ✅ Unit / integration / vision / replay / security layers present.
- ✅ Committed synthetic dataset and replay scenario generated and tested.
- ✅ No TODOs in control, safety, update or secret-storage paths.
- ✅ No fake success in critical paths; unimplemented features raise or are absent.
- ✅ Dependency versions pinned in `requirements.lock`.
- ✅ License and legal notices present.

## Security and privacy

- ✅ Safety Gate is the only approval path; AI has no input access.
- ✅ F12 releases all inputs and cancels background tasks; latency measured.
- ✅ Focus-loss, stale-frame, low-confidence and panic tests pass.
- ✅ Cloud image sharing off by default and hard-blocked without consent.
- ✅ Secrets redacted in logs, settings export and debug bundle tests.
- ✅ Delete-local-history control implemented and tested.
- ✅ No Roblox credential handling, no telemetry, no auto-upload.
- ⛔ External security audit / penetration test — not performed.
- ⛔ SBOM and dependency vulnerability scanning — not implemented.

## Windows build and installer

- ✅ PyInstaller bundle built by the release workflow on Windows.
- ✅ Inno Setup installer compiled by the release workflow on Windows.
- ⛔ Clean Windows 10/11 VM install test — pending (artifact built, not installed).
- ⛔ Upgrade/uninstall/settings-preservation test — pending.
- ⛔ Installer code signing — no certificate.
- ⛔ Windows Graphics Capture — not implemented (BitBlt fallback).
- ⛔ Windows runtime GUI/capture/input smoke test — pending.

## Documentation

- ✅ README with status, measured results and limitations.
- ✅ User guide, developer guide, module map.
- ✅ Security report and security policy.
- ✅ Privacy policy and data-deletion instructions.
- ✅ Release notes and changelog.
- ✅ Known-limitations document.
- ✅ Prototype report.

## Release publishing

- ✅ Python sdist/wheel build script.
- ✅ SHA-256 checksum generation.
- ✅ GitHub release notes prepared.
- ✅ GitHub release `v0.1.0` published with all artifacts attached.
- ✅ Windows installer asset attached (built on a `windows-latest` runner).
- ✅ Published assets downloaded back by the workflow and verified against
  `SHA256SUMS.txt` / `SHA256SUMS-windows.txt`.
- ⛔ Signed installer asset attached (no code-signing certificate).

## Post-release

- ⛔ Real Roblox session validation and real-frame dataset.
- ⛔ Token AI, navigation routes, game modules, knowledge base.
- ⛔ Updater with signature verification and rollback.
- ⛔ Plugins, Telegram/Discord, remote control.
- ⛔ External security review.
