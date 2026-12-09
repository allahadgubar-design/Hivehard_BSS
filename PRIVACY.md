# Privacy

Hivemind Next is designed to run locally. This document describes what the
application stores, what it never stores, and how to delete local data.

## What is processed

- **Game frames** captured from the Roblox window. Frames are processed in memory
  to detect UI anchors and estimate game state.
- **Replays**: if recording is enabled, frames and structured events are written
  to the local `replays/` directory (or `HMN_REPLAY_DIR` if configured).
- **Logs**: structured JSON logs written to the configured log directory.
- **Sessions and metrics**: SQLite rows describing observations, actions, cycles
  and model-run metadata.

## What is never collected

- Roblox password, cookies, session tokens or account credentials.
- Clipboard contents, browser data, files outside the configured data/log/replay
  directories.
- Telemetry, usage analytics or crash reports. There is no automatic upload.
- Diagnostic bundles are only created when the user requests one, are previewed
  first, and are exported to a path the user chooses.

## Cloud AI

Cloud processing is **disabled by default**. Image sharing requires a separate,
explicit consent flag and is hard-blocked without it (`PermissionError`). When
enabled, the minimum necessary context is sent; the provider adapter must be
configured by the user and API keys are supplied at runtime, never written into
source or logs.

## Local storage locations

| Data | Default location |
| --- | --- |
| Config | `%APPDATA%\HivemindNext\config.yaml` (Windows) or `~/.config/hivemind_next/config.yaml` |
| Database | `data/hivemind_next.db` (or `HMN_DATA_DIR`) |
| Logs | `logs/` (or `HMN_LOG_DIR`) |
| Replays | `replays/` (or `HMN_REPLAY_DIR`) |

## Deleting local history

In the desktop app: **Settings → Delete local history**. This stops automation,
clears sessions/observations/actions/metrics/model runs, deletes replay runs and
removes log files. Settings, routes and calibration profiles are preserved.

Programmatically: `Application.delete_local_history()` returns counts of removed
replay runs and log files. The operation is tested in
`tests/security/test_privacy.py`.

## Uninstalling

The per-user installer removes program files only. Configuration, replays and
logs under the user profile are intentionally preserved so an upgrade does not
lose settings. If you want a complete removal, use **Delete local history** and
then delete the config directory shown above.

## Children and account safety

The application does not request or store Roblox credentials. Automation may
violate Roblox or Bee Swarm Simulator rules; account sanctions cannot be ruled
out. Use it only where permitted and at your own risk.
