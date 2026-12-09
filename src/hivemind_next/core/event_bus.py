"""Decoupled publish/subscribe bus.

Handlers may be synchronous or coroutines. ``emit`` delivers synchronously to
sync handlers and *schedules* async handlers on the running loop (so it never
blocks the caller). Use ``emit_async`` when you are already inside a coroutine
and want to ``await`` every handler.
"""
from __future__ import annotations

import asyncio
import inspect
import logging
import threading
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")
EventHandler = Callable[[Any], Any]


class EventBus:
    def __init__(self) -> None:
        self._handlers: Dict[Type, List[EventHandler]] = {}
        self._lock = threading.RLock()

    def subscribe(self, event_type: Type, handler: EventHandler) -> Callable[[], None]:
        with self._lock:
            self._handlers.setdefault(event_type, []).append(handler)

        def unsubscribe() -> None:
            with self._lock:
                try:
                    self._handlers[event_type].remove(handler)
                except ValueError:
                    pass

        return unsubscribe

    def subscribe_all(self, handler: EventHandler) -> Callable[[], None]:
        """Receive every event regardless of type (handler takes the event)."""
        return self.subscribe(object, handler)

    def emit(self, event: Any) -> None:
        handlers = self._copy_handlers(type(event))
        loop = None
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        for handler in handlers:
            try:
                if inspect.iscoroutinefunction(handler):
                    if loop is not None:
                        asyncio.ensure_future(handler(event), loop=loop)
                    else:
                        logger.warning("Dropping async handler for %s: no running loop", type(event).__name__)
                else:
                    handler(event)
            except Exception:  # handlers must not break dispatch
                logger.exception("Event handler failed for %s", type(event).__name__)

    async def emit_async(self, event: Any) -> None:
        handlers = self._copy_handlers(type(event))
        for handler in handlers:
            try:
                if inspect.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception:
                logger.exception("Event handler failed for %s", type(event).__name__)

    def _copy_handlers(self, event_type: Type) -> List[EventHandler]:
        with self._lock:
            direct = list(self._handlers.get(event_type, []))
            wildcard = list(self._handlers.get(object, []))
        return direct + wildcard

    def clear(self) -> None:
        with self._lock:
            self._handlers.clear()
