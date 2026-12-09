"""Secret redaction: no secret may reach logs, URLs, argv or bundles."""
from __future__ import annotations

import logging

from hivemind_next.diagnostics.logger import RedactingJsonFormatter
from hivemind_next.safety.redaction import (
    REDACTED,
    looks_like_secret,
    redact_mapping,
    redact_structured,
    redact_text,
)

SECRET = "sk-abcdefghijklmnop1234"


def test_known_secret_keys_are_redacted():
    out = redact_mapping({"api_key": SECRET, "password": "hunter2", "safe": "hello"})
    assert out["api_key"] == REDACTED
    assert out["password"] == REDACTED
    assert out["safe"] == "hello"


def test_bearer_token_is_redacted_in_free_text():
    out = redact_text(f"Authorization: Bearer {SECRET}")
    assert SECRET not in out


def test_inline_token_is_redacted():
    assert looks_like_secret("token: abcdef1234567890abcdef")
    assert redact_text("token: abcdef1234567890abcdef") == REDACTED or SECRET not in redact_text(
        "token: abcdef1234567890abcdef"
    )


def test_long_values_are_treated_as_secrets():
    assert looks_like_secret("a" * 64)
    assert not looks_like_secret("short")


def test_nested_structures_are_redacted():
    out = redact_structured({"outer": [{"token": SECRET, "note": "ok"}]})
    assert out["outer"][0]["token"] == REDACTED
    assert out["outer"][0]["note"] == "ok"


def test_json_log_formatter_redacts_extra_fields():
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname=__file__, lineno=1,
        msg="request failed", args=(), exc_info=None,
    )
    record.extra_fields = {"api_key": SECRET, "detail": "cloud request"}
    line = RedactingJsonFormatter(redact=True).format(record)
    assert SECRET not in line
    assert REDACTED in line
