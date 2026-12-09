"""AI Gateway: selects a provider and enforces the privacy/safety contract.

* Cloud image sharing is OFF unless ``image_sharing_consent`` is True.
* Provider text is validated against the plan schema before use.
* Any failure falls back to the NullProvider — the advisor is never allowed to
  block or break the control loop.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from ..core.config import AISettings
from ..core.types import GameState, Observation
from .providers.base import Provider
from .providers.cloud import CloudProvider, NullProvider
from .providers.local import MockProvider, OllamaProvider

logger = logging.getLogger("hivemind_next.ai.gateway")


class AIGateway:
    def __init__(self, settings: AISettings) -> None:
        self.settings = settings
        self._provider = self._build(settings)
        self.image_sharing_consent = settings.image_sharing_consent

    @staticmethod
    def _build(settings: AISettings) -> Provider:
        if settings.provider == "local":
            if settings.model:
                return OllamaProvider(model=settings.model)
            return MockProvider()
        if settings.provider == "cloud":
            return CloudProvider(
                endpoint="", api_key=settings.cloud_api_key, enabled=settings.cloud_enabled
            )
        return NullProvider()

    @property
    def provider(self) -> Provider:
        return self._provider

    def health(self) -> Dict[str, Any]:
        return {
            "provider": self._provider.name,
            "kind": self._provider.kind,
            "available": self._provider.available,
            "image_sharing_consent": self.image_sharing_consent,
        }

    def propose_plan(self, gs: GameState, obs: Observation) -> Optional[Dict[str, Any]]:
        """Advisory only. Returns a validated plan dict or None."""
        if not self._provider.available:
            return None
        prompt = self._plan_prompt(gs, obs)
        try:
            text = self._provider.generate_text(prompt, timeout_ms=self.settings.request_timeout_ms)
            return Provider.validate_plan_json(text)
        except Exception:
            logger.exception("ai_propose_plan_failed")
            return None

    def explain(self, decision_reason: str) -> str:
        if not self._provider.available:
            return decision_reason
        try:
            return self._provider.generate_text(
                f"Explain briefly (1 sentence) why this is safe: {decision_reason}",
                timeout_ms=self.settings.request_timeout_ms,
                max_tokens=64,
            )
        except Exception:
            return decision_reason

    def analyze_frame(self, prompt: str, image) -> str:
        if not self.image_sharing_consent:
            raise PermissionError("cloud/image sharing not consented")
        return self._provider.analyze_image(prompt, image, timeout_ms=self.settings.request_timeout_ms)

    @staticmethod
    def _plan_prompt(gs: GameState, obs: Observation) -> str:
        return (
            "You are an advisor for a Bee Swarm Simulator bot. Propose the next goal only. "
            "Respond with JSON: {\"goal\": str, \"reason\": str, \"confidence\": float 0..1, \"actions\": []}.\n"
            f"GameState: {gs.to_dict()}\nObservations: {len(obs.detected)} anchors, {len(obs.tokens)} tokens."
        )
