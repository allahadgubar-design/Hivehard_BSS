# Security Policy

## Supported versions

| Version | Supported | Notes |
| --- | --- | --- |
| 0.1.0 | ✅ | Prototype release; security fixes only where practical |
| earlier | ❌ | Not supported |

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability.

1. Use GitHub's **private vulnerability reporting** (Security → Report a
   vulnerability) if it is enabled for this repository.
2. Otherwise open a minimal issue asking for a private security contact and a
   maintainer will provide one.

Include the affected version, a reproduction or proof of concept, the impact you
believe is possible, and whether the issue is publicly known. Please avoid
including real Roblox credentials, API keys or personal screenshots.

## Scope

Security-relevant areas include:

- Input isolation: actions must never reach a window other than the confirmed
  Roblox target, and F12 must always release held inputs.
- Secret handling: credentials, API keys and tokens must not appear in logs,
  argv, URLs, replay files or diagnostic bundles.
- Cloud privacy: game frames must never leave the machine without explicit,
  revocable consent.
- Update/installer integrity: release artifacts must be verifiable; unsigned or
  hash-mismatched packages must not install.
- Plugin/extension isolation (not implemented yet; see known limitations).

## Out of scope

- Roblox account bans or game-rule enforcement. Automation may violate Roblox or
  Bee Swarm Simulator rules; the project cannot guarantee account safety.
- Vulnerabilities in third-party dependencies with no project-specific impact.
  Report those upstream; pinned versions are listed in `requirements.lock`.

## Response

A maintainer will acknowledge a report within a few business days where possible.
There is no formal SLA for this prototype release. If a fix is warranted, it will
land in a new patch release and the reporter will be credited in the changelog
unless they prefer otherwise.
