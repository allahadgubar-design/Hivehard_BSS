"""Service registry.

Central place to resolve shared services by name. Keeps construction in one spot
and avoids import cycles between modules.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Type, TypeVar

logger = logging.getLogger("hivemind_next.core.registry")

T = TypeVar("T")


class ServiceRegistry:
    def __init__(self) -> None:
        self._services: Dict[str, Any] = {}

    def register(self, name: str, instance: Any) -> None:
        self._services[name] = instance

    def get(self, name: str) -> Any:
        if name not in self._services:
            raise KeyError(f"service not registered: {name}")
        return self._services[name]

    def get_optional(self, name: str) -> Optional[Any]:
        return self._services.get(name)

    def get_typed(self, name: str, typ: Type[T]) -> T:
        svc = self.get(name)
        if not isinstance(svc, typ):
            raise TypeError(f"service {name} is not a {typ.__name__}")
        return svc

    def all(self) -> Dict[str, Any]:
        return dict(self._services)
