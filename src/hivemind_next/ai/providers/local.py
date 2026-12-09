"""Local AI providers: Ollama (real) and a deterministic mock for tests."""
from __future__ import annotations

import json
import logging
import urllib.request
from typing import Any

from .base import Provider

logger = logging.getLogger("hivemind_next.ai.providers.local")


class OllamaProvider(Provider):
    name = "ollama"
    kind = "local"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    @property
    def available(self) -> bool:
        return self.health_check()

    def health_check(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=2.0) as r:
                return r.status == 200
        except Exception:
            return False

    def generate_text(self, prompt: str, *, timeout_ms: int = 30000, max_tokens: int = 1024) -> str:
        payload = json.dumps(
            {"model": self.model, "prompt": prompt, "stream": False, "options": {"num_predict": max_tokens}}
        ).encode()
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout_ms / 1000.0) as r:
            body = json.loads(r.read().decode())
        return body.get("response", "")


class MockProvider(Provider):
    """Deterministic advisor used by the test-suite and offline demos."""

    name = "mock"
    kind = "local"

    def __init__(self, canned_plan: dict | None = None) -> None:
        self.canned_plan = canned_plan or {
            "goal": "continue_gather",
            "reason": "backpack not full; keep collecting",
            "confidence": 0.9,
            "actions": [],
        }

    @property
    def available(self) -> bool:
        return True

    def health_check(self) -> bool:
        return True

    def generate_text(self, prompt: str, *, timeout_ms: int = 30000, max_tokens: int = 1024) -> str:
        return json.dumps(self.canned_plan)
