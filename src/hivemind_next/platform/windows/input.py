"""Windows input via ``SendInput`` (ctypes).

All game control goes through here and *only* here. The Safety Gate decides
whether a given Action is allowed; this controller just executes approved,
typed actions. No free-form command or text is ever injected into the system.
"""
from __future__ import annotations

import ctypes
import logging
import time
from ctypes import wintypes
from typing import Callable, Optional, Set

from ..base import InputController

logger = logging.getLogger("hivemind_next.platform.windows")

USER32 = ctypes.windll.user32  # type: ignore[attr-defined]

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

# Minimal virtual-key map for Bee Swarm Simulator control.
VK_MAP = {
    "W": 0x57, "A": 0x41, "S": 0x53, "D": 0x44,
    "SPACE": 0x20, "SHIFT": 0x10, "CTRL": 0x11, "ALT": 0x12,
    "Q": 0x51, "E": 0x45, "R": 0x52, "T": 0x54, "F": 0x46,
    "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25, "RIGHT": 0x27,
}
for _i in range(1, 13):
    VK_MAP[f"F{_i}"] = 0x70 + (_i - 1)


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG), ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_void_p),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]

    _fields_ = [("type", wintypes.DWORD), ("u", _U)]
    _anonymous_ = ("u",)


class WindowsInputController(InputController):
    def __init__(self, focus_provider: Optional[Callable[[], bool]] = None) -> None:
        self._held: Set[str] = set()
        self._focus_provider = focus_provider or (lambda: True)

    @staticmethod
    def _vk(name: str) -> int:
        key = name.upper()
        if key in VK_MAP:
            return VK_MAP[key]
        if len(key) == 1 and "A" <= key <= "Z":
            return ord(key)
        raise ValueError(f"unknown key: {name}")

    def _send(self, vk: int, flags: int) -> None:
        inp = INPUT()
        inp.type = INPUT_KEYBOARD
        inp.ki.wVk = vk
        inp.ki.dwFlags = flags
        USER32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))  # type: ignore[attr-defined]

    def press(self, key: str) -> None:
        vk = self._vk(key)
        self._held.add(key)
        self._send(vk, 0)

    def release(self, key: str) -> None:
        vk = self._vk(key)
        self._held.discard(key)
        self._send(vk, KEYEVENTF_KEYUP)

    def release_all(self) -> None:
        for k in list(self._held):
            self.release(k)

    def move_to(self, x: int, y: int, *, relative: bool = False) -> None:
        # Mouse is rarely needed for BSS; provided for completeness/plugins.
        flags = 0x0001 | (0x8000 if relative else 0)
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.mi.dx = x
        inp.mi.dy = y
        inp.mi.dwFlags = flags
        USER32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))  # type: ignore[attr-defined]

    def is_target_focused(self) -> bool:
        return bool(self._focus_provider())
