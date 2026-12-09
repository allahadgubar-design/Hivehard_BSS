"""Global hotkey registration via ``RegisterHotKey`` + a message pump.

The panic key (F12) is registered here and bound to the emergency stop so it
works regardless of GUI focus or AI state. The message pump runs in its own
thread; ``stop`` unregisters and terminates it.
"""
from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes
from typing import Callable, Dict, Optional

from ..base import HotkeyManager

logger = logging.getLogger("hivemind_next.platform.windows")

USER32 = ctypes.windll.user32  # type: ignore[attr-defined]

WM_HOTKEY = 0x0312
MOD_NOREPEAT = 0x4000
VK_F12 = 0x7B


class WindowsHotkeyManager(HotkeyManager):
    def __init__(self) -> None:
        self._callbacks: Dict[int, Callable[[], None]] = {}
        self._combo_by_id: Dict[int, str] = {}
        self._next_id = 1
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()

    @staticmethod
    def _combo_to_vk_mod(combo: str):
        parts = [p.strip().upper() for p in combo.replace("+", " ").split()]
        vk = VK_F12 if "F12" in parts else None
        if vk is None and len(parts) == 1 and parts[0].startswith("F") and parts[0][1:].isdigit():
            vk = 0x70 + (int(parts[0][1:]) - 1)
        if vk is None:
            raise ValueError(f"unsupported hotkey combo: {combo}")
        return vk, MOD_NOREPEAT

    def register(self, combo: str, callback: Callable[[], None]):
        vk, mod = self._combo_to_vk_mod(combo)
        hid = self._next_id
        self._next_id += 1
        with self._lock:
            self._callbacks[hid] = callback
            self._combo_by_id[hid] = combo
        if self._running:
            USER32.RegisterHotKey(0, hid, mod, vk)  # type: ignore[attr-defined]
        return hid

    def unregister(self, token) -> None:
        with self._lock:
            self._callbacks.pop(token, None)
            self._combo_by_id.pop(token, None)
        if self._running:
            USER32.UnregisterHotKey(0, token)  # type: ignore[attr-defined]

    def start(self) -> None:
        with self._lock:
            if self._running:
                return
            for hid in list(self._callbacks):
                combo = self._combo_by_id[hid]
                vk, mod = self._combo_to_vk_mod(combo)
                USER32.RegisterHotKey(0, hid, mod, vk)  # type: ignore[attr-defined]
            self._running = True
        self._thread = threading.Thread(target=self._pump, name="hotkey-pump", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        with self._lock:
            if not self._running:
                return
            for hid in list(self._callbacks):
                USER32.UnregisterHotKey(0, hid)  # type: ignore[attr-defined]
            self._running = False
        # The pump exits when _running is False.

    def _pump(self) -> None:
        msg = wintypes.MSG()
        while self._running:
            ret = USER32.GetMessageW(ctypes.byref(msg), 0, 0, 0)  # type: ignore[attr-defined]
            if ret == 0 or ret == -1:
                break
            if msg.message == WM_HOTKEY:
                cb = self._callbacks.get(msg.wParam)
                if cb:
                    try:
                        cb()
                    except Exception:
                        logger.exception("hotkey_callback_failed")
            USER32.TranslateMessage(ctypes.byref(msg))  # type: ignore[attr-defined]
            USER32.DispatchMessageW(ctypes.byref(msg))  # type: ignore[attr-defined]
