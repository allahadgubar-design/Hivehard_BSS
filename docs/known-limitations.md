# Known limitations — Hivemind Next 0.1.0

This release is the packaged **Prototype 0.1** vertical slice (spec §20). It is
not the MVP defined in §14. The following limitations are explicit; none of them
are hidden behind fake success paths.

## Verification gaps

1. **No real Roblox session was available in the build environment.** The build
   sandbox is Linux without a display, GPU or Roblox. All vision and loop metrics
   are measured on deterministic synthetic frames (committed dataset + generated
   replay scenario). Real-frame accuracy may be lower.
2. **Windows runtime is unverified here.** The Win32 window discovery, GDI BitBlt
   capture, SendInput controller and RegisterHotKey hotkey manager compile and are
   reviewed, but were not executed on a Windows machine in this environment.
3. **The GUI could not be launched in the sandbox** because `libGL` is absent.
   All GUI modules compile; a display-equipped machine (Windows) must run the
   smoke test and manual UI checks.
4. **The installer was not built or tested here.** `installer/HivemindNext.iss`,
   `installer/HivemindNext.spec` and `scripts/build_windows.ps1` are provided;
   the `.exe` must be produced on Windows and tested on a clean Windows 10/11 VM
   (install, upgrade, uninstall, settings preservation).
5. **No code signing.** The release has no Authenticode certificate. Users must
   verify SHA-256 checksums and treat SmartScreen warnings accordingly. A signed
   installer and signed updates are required before a public stable release.

## Product scope gaps (post-MVP by specification)

6. **Windows Graphics Capture is not implemented.** GDI BitBlt is the current
   capture path; WGC remains the production target.
7. **OCR**: a dependency-free template digit reader is used in tests. Tesseract is
   wired as the production default but needs the external binary; PaddleOCR is not
   integrated. OCR accuracy on real game text is unmeasured.
8. **Token AI** is disabled by default and only colour-blob detection exists. The
   utility/detour scoring described in §11 of the specification is not implemented.
9. **Navigation** is route-ID based. There is no waypoint editor, no route
   execution against real frames, and no stuck-detection loop beyond the FSM's
   recovery state.
10. **Game modules** (quests, planters, hive/bee, inventory/economy, timers,
    combat) are not implemented. They are deliberately absent rather than stubbed.
11. **Knowledge base** and its updater are not implemented.
12. **Integrations** (Telegram, Discord, web remote control), **Stream Mode** and
    **Plugins** are not implemented.
13. **Updater** (signature verification, staged update, rollback) is not
    implemented. The release process documents manual verification instead.
14. **Self-learning / experiments** are not implemented beyond local metrics.
15. **Cloud AI** is a minimal HTTP adapter shell; no provider-specific adapters,
    credential-store integration, spend limits or circuit breaker yet. Image
    sharing is hard-blocked without consent.
16. **Installer/updater security** (signature chain, key rotation) is not
    implemented.

## Behavioural notes

17. The synthetic frames use stylised colours and geometry. Detectors are tuned to
    those; real Roblox UI will need calibration profiles and a labelled real-frame
    dataset before the measured precision/recall can be trusted.
18. The FSM's `at_field` transition is driven by a vision-confirmed `field_marker`
    or `current_field`; real route arrival detection is not implemented.
19. `Automate` is forced to `Observe` until `automation.enabled` is explicitly
    set (GUI asks for confirmation). This is intentional for the prototype.
20. Replay frames contain synthetic images only. Real replays may contain personal
    or account information; review the Live View "hide private areas" option and
    the debug-bundle preview before sharing anything.

## Security notes

21. No penetration test or external security audit has been performed.
22. Third-party dependency versions are pinned in `requirements.lock`; there is no
    SBOM or automated vulnerability scanning in the release pipeline yet.
23. The debug bundle is local-only and previewed before export, but the user must
    still review it — it can contain recent log lines and safe settings.
