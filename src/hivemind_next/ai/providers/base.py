"""AI provider contracts.

Providers are *advisors only*. They may read structured prompts and (with consent)
images, and return text. The gateway validates every structured response against a
schema before it can influence anything, and the Safety Gate still has the final
say over any resulting action. No provider ever receives keyboard/mouse access.
"""
from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

logger = logging.getLogger("hivemind_next.ai.providers")

REQUIRED_PLAN_KEYS = ("goal", "confidence")


class Provider(ABC):
    name: str = "base"
    kind: str = "none"  # local | cloud | none

    @property
    @abstractmethod
    def available(self) -> bool:
        ...

    @abstractmethod
    def health_check(self) -> bool:
        ...

    @abstractmethod
    def generate_text(self, prompt: str, *, timeout_ms: int = 30000, max_tokens: int = 1024) -> str:
        ...

    def analyze_image(self, prompt: str, image, *, timeout_ms: int = 30000) -> str:
        raise NotImplementedError(f"{self.name} does not support image analysis")

    @staticmethod
    def validate_plan_json(text: str) -> Optional[dict]:
        """Return parsed plan dict if it matches the required schema, else None."""
        try:
            data = json.loads(text)
        except (ValueError, TypeError):
            return None
        if not isinstance(data, dict):
            return None
        if not all(k in data for k in REQUIRED_PLAN_KEYS):
            return None
        try:
            conf = float(data["confidence"])
        except (TypeError, ValueError):
            return None
        if not (0.0 <= conf <= 1.0):
            return None
        if not isinstance(data["goal"], str):
            return None
        return data
