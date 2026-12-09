"""Platform abstractions.

The automation core only ever talks to these interfaces, never to Windows APIs
directly. Two back-ends implement them:

* ``windows``   — real Windows Graphics Capture / SendInput / RegisterHotKey.
* ``headless``  — scriptable fakes used for development and the Linux test-suite.

This keeps the entire control + vision + planning + safety stack testable without
a display, Roblox or Windows, and lets the Windows code live behind a guarded
boundary that never breaks imports on other platforms.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, List, Optional

from ..core.types import Action, Frame


@dataclass
class WindowInfo:
    title: str
    hwnd: int = 0
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0
    is_focused: bool = False
    dpi_scale: float = 1.0
    backend: str = "unknown"


class WindowProvider(ABC):
    @abstractmethod
    def find_window(self, title_glob: str) -> Optional[WindowInfo]:
        ...

    @abstractmethod
    def get_window_info(self) -> Optional[WindowInfo]:
        ...

    @abstractmethod
    def is_focused(self) -> bool:
        ...

    def wait_for_window(self, title_glob: str, timeout_s: float = 30.0) -> Optional[WindowInfo]:
        import time
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            info = self.find_window(title_glob)
            if info:
                return info
            time.sleep(0.25)
        return None


class FrameCapture(ABC):
    @abstractmethod
    def start(self) -> None:
        ...

    @abstractmethod
    def stop(self) -> None:
        ...

    @abstractmethod
    def next_frame(self, timeout: float = 1.0) -> Optional[Frame]:
        ...

    @property
    def running(self) -> bool:
        return getattr(self, "_running", False)


class InputController(ABC):
    @abstractmethod
    def press(self, key: str) -> None:
        ...

    @abstractmethod
    def release(self, key: str) -> None:
        ...

    @abstractmethod
    def release_all(self) -> None:
        ...

    @abstractmethod
    def move_to(self, x: int, y: int, *, relative: bool = False) -> None:
        ...

    @abstractmethod
    def is_target_focused(self) -> bool:
        ...

    def tap(self, key: str, duration_ms: int = 60) -> None:
        self.press(key)
        import time
        time.sleep(duration_ms / 1000.0)
        self.release(key)

    def send_action(self, action: Action) -> bool:
        """Execute a single typed, already-approved Action. Returns success."""
        if action.kind.value == "PRESS":
            self.press(str(action.parameters.get("key", "")))
        elif action.kind.value == "RELEASE":
            self.release(str(action.parameters.get("key", "")))
        elif action.kind.value == "MOVE":
            # Movement is expressed as a held-key pattern for the prototype.
            keys = action.parameters.get("keys", [])
            for k in keys:
                self.press(str(k))
            import time
            time.sleep(action.max_duration_ms / 1000.0)
            for k in keys:
                self.release(str(k))
        elif action.kind.value == "WAIT":
            import time
            time.sleep(action.parameters.get("duration_ms", 0) / 1000.0)
        elif action.kind.value == "STOP":
            self.release_all()
        return True


class HotkeyManager(ABC):
    @abstractmethod
    def register(self, combo: str, callback: Callable[[], None]) -> object:
        ...

    @abstractmethod
    def unregister(self, token: object) -> None:
        ...

    @abstractmethod
    def start(self) -> None:
        ...

    @abstractmethod
    def stop(self) -> None:
        ...

    def trigger(self, combo: str) -> None:  # override in scriptable back-ends
        """Programmatic trigger (used by headless/testing back-ends)."""
        raise NotImplementedError


@dataclass
class PlatformBundle:
    window: WindowProvider
    capture: FrameCapture
    input: InputController
    hotkeys: HotkeyManager
    backend: str
