"""Cloud AI provider (disabled by default) and the null provider."""
from __future__ import annotations

import json
import logging
import urllib.request
from typing import Optional

from .base import Provider

logger = logging.getLogger("hivemind_next.ai.providers.cloud")


class CloudProvider(Provider):
    name = "cloud"
    kind = "cloud"

    def __init__(self, endpoint: str, api_key: Optional[str] = None, *, enabled: bool = False) -> None:
        self.endpoint = endpoint
        self.api_key = api_key  # supplied at runtime; never persisted to logs
        self.enabled = enabled

    @property
    def available(self) -> bool:
        return self.enabled and bool(self.endpoint)

    def health_check(self) -> bool:
        return self.available

    def generate_text(self, prompt: str, *, timeout_ms: int = 30000, max_tokens: int = 1024) -> str:
        if not self.available:
            raise PermissionError("cloud AI is disabled")
        payload = json.dumps({"prompt": prompt, "max_tokens": max_tokens}).encode()
        req = urllib.request.Request(self.endpoint, data=payload, headers={"Content-Type": "application/json"})
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        with urllib.request.urlopen(req, timeout=timeout_ms / 1000.0) as r:
            return r.read().decode()

    def analyze_image(self, prompt: str, image, *, timeout_ms: int = 30000) -> str:
        raise PermissionError("cloud image sharing must be explicitly enabled with user consent")


class NullProvider(Provider):
    name = "none"
    kind = "none"

    @property
    def available(self) -> bool:
        return False

    def health_check(self) -> bool:
        return False

    def generate_text(self, prompt: str, *, timeout_ms: int = 30000, max_tokens: int = 1024) -> str:
        raise NotImplementedError("no AI provider configured")
