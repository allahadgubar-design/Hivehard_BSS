"""Configuration validation and secret-safe serialisation."""
from __future__ import annotations

import pytest

from hivemind_next.core.config import AppConfig, default_config, load_config, save_config


def test_default_config_is_valid_and_private():
    cfg = default_config()
    assert cfg.automation.mode == "observe"
    assert cfg.automation.enabled is False
    assert cfg.ai.cloud_enabled is False
    assert cfg.ai.image_sharing_consent is False
    assert cfg.automation.stop_hotkey == "F12"


def test_unknown_keys_are_rejected():
    with pytest.raises(Exception):
        AppConfig.model_validate({"not_a_real_setting": True})


def test_invalid_values_are_rejected():
    with pytest.raises(Exception):
        AppConfig.model_validate({"automation": {"mode": "yolo"}})
    with pytest.raises(Exception):
        AppConfig.model_validate({"automation": {"min_state_confidence": 5}})


def test_safe_dict_redacts_cloud_key():
    cfg = default_config()
    cfg.ai.cloud_api_key = "sk-abcdefghijklmnop1234"
    safe = cfg.to_safe_dict()
    assert safe["ai"]["cloud_api_key"] == "***"
    assert "sk-abcdefghijklmnop1234" not in str(safe)


def test_save_load_roundtrip(tmp_path):
    cfg = default_config()
    cfg.gather.default_field = "sunflower"
    cfg.gather.backpack_full_threshold = 0.9
    path = tmp_path / "config.yaml"
    save_config(cfg, path)
    loaded = load_config(path)
    assert loaded.gather.default_field == "sunflower"
    assert loaded.gather.backpack_full_threshold == 0.9


def test_load_rejects_invalid_file(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("automation: {mode: not-a-mode}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(path)
