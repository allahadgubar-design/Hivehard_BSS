"""Secret redaction.

A single place that guarantees secrets never reach logs, URLs, argv or
diagnostic bundles. Everything that serialises user-facing text or structured
data must route through here.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Set

REDACTED = "***"

# Keys whose *values* are always treated as secrets regardless of content.
SECRET_KEY_HINTS: Set[str] = {
    "api_key", "apikey", "token", "secret", "password", "passwd", "pwd",
    "authorization", "auth", "bearer", "cookie", "session", "credential",
    "private_key", "access_key", "credential_manager",
}

# Patterns that look like secrets even outside a known key.
_SECRET_PATTERNS: Iterable[re.Pattern[str]] = (
    re.compile(r"\b(?:sk|pk|rk|tk)-[A-Za-z0-9_\-]{12,}\b"),       # provider key ids
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE),    # auth headers
    re.compile(r"\b[tT]oken[\"'\s:=]+[A-Za-z0-9._\-]{16,}"),     # inline tokens
    re.compile(r"\b[A-Za-z0-9]{32,}={0,2}\b"),                    # long base64/hex blobs
    re.compile(r"\b[0-9a-fA-F]{64}\b"),                           # 256-bit hex secrets
    re.compile(r"https?://[^/\s:@]+:[^@\s/]+@"),                  # user:pass@host URLs
)


def looks_like_secret(value: str) -> bool:
    if not isinstance(value, str) or len(value) < 8:
        return False
    return any(p.search(value) for p in _SECRET_PATTERNS)


def redact_text(text: str) -> str:
    if not isinstance(text, str):
        return text
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub(lambda m: f"{m.group(0).split(':')[0] if ':' in m.group(0) and '@' in m.group(0) else ''}:{REDACTED}" if "@" in m.group(0) else REDACTED, out)
    return out


def redact_value(value: Any) -> Any:
    if isinstance(value, str) and (looks_like_secret(value) or len(value) >= 32):
        return REDACTED
    return value


def redact_mapping(data: dict, extra_secret_keys: Iterable[str] = ()) -> dict:
    hints = SECRET_KEY_HINTS | {k.lower() for k in extra_secret_keys}
    out: dict = {}
    for k, v in data.items():
        key_lower = str(k).lower()
        if any(h in key_lower for h in hints):
            out[k] = REDACTED
        else:
            out[k] = redact_structured(v)
    return out


def redact_structured(obj: Any) -> Any:
    if isinstance(obj, dict):
        return redact_mapping(obj)
    if isinstance(obj, (list, tuple)):
        return [redact_structured(x) for x in obj]
    if isinstance(obj, str):
        return redact_text(obj)
    return obj


def redact_kwargs(**kwargs: Any) -> dict:
    """Convenience for logging calls: redact known-secret keys, pass the rest."""
    return redact_mapping(dict(kwargs))
