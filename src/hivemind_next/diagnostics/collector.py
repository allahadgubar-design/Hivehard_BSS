"""Diagnostics collection.

Gathers system info, *safe* settings, recent errors and model status for the
debug bundle. Everything here is privacy-aware: secrets are already redacted by
the logging/redaction layer, and only non-sensitive settings are included.
"""
from __future__ import annotations

import json
import logging
import platform
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List

import psutil

from ..diagnostics.logger import get_ring

logger = logging.getLogger("hivemind_next.diagnostics")


@dataclass
class BundlePlan:
    entries: List[Dict[str, Any]] = field(default_factory=list)

    def add(self, name: str, size: int, note: str = "") -> None:
        self.entries.append({"name": name, "size_bytes": size, "note": note})

    def total_bytes(self) -> int:
        return sum(e["size_bytes"] for e in self.entries)


def collect_system_info() -> Dict[str, Any]:
    try:
        mem = psutil.virtual_memory()
        return {
            "platform": platform.system(),
            "platform_version": platform.version(),
            "python": sys.version.split()[0],
            "cpu_count": psutil.cpu_count(),
            "memory_total_mb": round(mem.total / 1e6, 1),
            "memory_available_mb": round(mem.available / 1e6, 1),
        }
    except Exception as exc:
        return {"error": str(exc)}


def collect_recent_errors(max_lines: int = 50) -> List[Dict[str, Any]]:
    ring = get_ring()
    recent = ring.recent(500)
    return [r for r in recent if r.get("level") in ("ERROR", "CRITICAL")][-max_lines:]


def collect_models(ai) -> Dict[str, Any]:
    try:
        return ai.health()
    except Exception as exc:
        return {"error": str(exc)}


def gather(app) -> Dict[str, Any]:
    return {
        "system": collect_system_info(),
        "settings_safe": app.config.to_safe_dict(),
        "recent_errors": collect_recent_errors(),
        "models": collect_models(app.ai),
    }


def render_bundle(app, out_dir: str) -> BundlePlan:
    """Write the bundle files to ``out_dir`` and return a plan for preview."""
    from pathlib import Path

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    plan = BundlePlan()

    data = gather(app)
    for fname, key in (
        ("system.json", "system"),
        ("settings.safe.json", "settings_safe"),
        ("models.json", "models"),
    ):
        text = json.dumps(data[key], indent=2, default=str)
        (out / fname).write_text(text, encoding="utf-8")
        plan.add(fname, len(text.encode()), "auto-collected")

    err_text = json.dumps(data["recent_errors"], indent=2, default=str)
    (out / "errors.json").write_text(err_text, encoding="utf-8")
    plan.add("errors.json", len(err_text.encode()), "recent ERROR/CRITICAL logs")

    ring = get_ring()
    log_text = "\n".join(json.dumps(r, default=str) for r in ring.recent(1000))
    (out / "logs.recent.jsonl").write_text(log_text, encoding="utf-8")
    plan.add("logs.recent.jsonl", len(log_text.encode()), "redacted recent logs")

    return plan
