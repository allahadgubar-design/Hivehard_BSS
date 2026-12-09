"""Application configuration.

Settings are validated with Pydantic (ranges, enums, unknown-key rejection).
Secrets (e.g. cloud API keys) are *never* serialised in plaintext outside the
credential store; ``to_safe_dict`` redacts them.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError

from ..safety.redaction import REDACTED


def _default_config_path() -> Path:
    """Per-user config location so an installed app never needs admin rights."""
    env = os.environ.get("HMN_CONFIG")
    if env:
        return Path(env)
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "HivemindNext" / "config.yaml"
    return Path.home() / ".config" / "hivemind_next" / "config.yaml"


DEFAULT_CONFIG_PATH = _default_config_path()


class AutomationSettings(BaseModel):
    enabled: bool = False
    mode: str = Field("observe", pattern="^(observe|assist|automate)$")
    min_state_confidence: float = Field(0.92, ge=0.0, le=1.0)
    observation_interval_ms: int = Field(250, ge=16, le=5000)
    max_action_duration_ms: int = Field(1200, ge=50, le=10000)
    require_target_window_focus: bool = True
    stop_hotkey: str = "F12"
    unknown_state_policy: str = Field("stop_and_wait", pattern="^(stop_and_wait|recover|ignore)$")
    # Frames older than this are treated as unsafe to act on (stale-frame guard).
    max_frame_age_ms: int = Field(2000, ge=100, le=60000)


class GatherSettings(BaseModel):
    default_field: str = ""
    max_gather_minutes: int = Field(12, ge=1, le=600)
    backpack_full_threshold: float = Field(0.96, ge=0.0, le=1.0)
    return_route_id: str = "hive_default"
    enable_token_ai: bool = False


class CaptureSettings(BaseModel):
    fps: int = Field(8, ge=1, le=120)
    source: str = Field("window", pattern="^(window|test|file)$")
    target_window_glob: str = "*Roblox*"
    preferred_backend: str = Field("auto", pattern="^(auto|windows|headless|testing)$")


class VisionSettings(BaseModel):
    ocr_backend: str = Field("tesseract", pattern="^(tesseract|paddle|dummy|template)$")
    template_dir: str = "data/game/templates"
    confidence_floor: float = Field(0.5, ge=0.0, le=1.0)
    backpack_confirm_frames: int = Field(3, ge=1, le=20)
    backpack_confirm_window_ms: int = Field(1000, ge=100, le=10000)


class AISettings(BaseModel):
    # Default is "none": no advisor is active until the operator configures a
    # local (Ollama/llama.cpp) or cloud provider. This avoids pretending a model
    # is available when none is.
    provider: str = Field("none", pattern="^(local|cloud|none)$")
    model: str = ""
    cloud_enabled: bool = False
    image_sharing_consent: bool = False
    cloud_api_key: Optional[str] = None  # secret; never persisted in plaintext
    request_timeout_ms: int = Field(30000, ge=1000, le=300000)
    max_tokens: int = Field(1024, ge=16, le=32768)


class SafetySettings(BaseModel):
    allowed_action_kinds: List[str] = Field(
        default_factory=lambda: ["MOVE", "PRESS", "RELEASE", "WAIT", "STOP"]
    )
    allowed_routes: List[str] = Field(default_factory=lambda: ["hive_default", "field_to_hive_v1"])
    confirm_irreversible_actions: bool = True
    max_session_minutes: int = Field(0, ge=0, le=1440)  # 0 = unlimited


class GuiSettings(BaseModel):
    theme: str = Field("dark", pattern="^(dark|light)$")
    live_view_fps: int = Field(15, ge=1, le=60)
    hide_private_areas: bool = False


class LoggingSettings(BaseModel):
    level: str = Field("INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    redact_secrets: bool = True
    retention_days: int = Field(30, ge=1, le=3650)
    dir: str = Field(default_factory=lambda: os.environ.get("HMN_LOG_DIR", "logs"))


class DatabaseSettings(BaseModel):
    path: str = Field(
        default_factory=lambda: str(
            Path(os.environ.get("HMN_DATA_DIR", "data")) / "hivemind_next.db"
        )
    )


class AppConfig(BaseModel):
    app_name: str = "Hivemind Next"
    version: str = "0.1.0"
    automation: AutomationSettings = Field(default_factory=AutomationSettings)
    gather: GatherSettings = Field(default_factory=GatherSettings)
    capture: CaptureSettings = Field(default_factory=CaptureSettings)
    vision: VisionSettings = Field(default_factory=VisionSettings)
    ai: AISettings = Field(default_factory=AISettings)
    safety: SafetySettings = Field(default_factory=SafetySettings)
    gui: GuiSettings = Field(default_factory=GuiSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)

    model_config = {"extra": "forbid"}

    def to_safe_dict(self) -> Dict:
        d = self.model_dump(mode="json")
        if self.ai.cloud_api_key:
            d["ai"]["cloud_api_key"] = REDACTED
        return d


def default_config() -> AppConfig:
    return AppConfig()


def load_config(path: Optional[os.PathLike | str] = None, *, create_if_missing: bool = True) -> AppConfig:
    path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not path.exists():
        if create_if_missing:
            cfg = default_config()
            save_config(cfg, path)
            return cfg
        return default_config()
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    try:
        return AppConfig.model_validate(raw)
    except ValidationError as exc:  # refuse to run on invalid config
        raise ValueError(f"Invalid configuration in {path}: {exc}") from exc


def save_config(config: AppConfig, path: Optional[os.PathLike | str] = None) -> None:
    path = Path(path) if path else DEFAULT_CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        yaml.safe_dump(config.to_safe_dict(), fh, sort_keys=False, default_flow_style=False)
