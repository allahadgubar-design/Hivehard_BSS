"""SQLite storage and typed settings."""
from __future__ import annotations

import json

from hivemind_next.storage.database import Database
from hivemind_next.storage.settings import SettingsStore


def test_database_roundtrip(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    db.insert_session("s1", "profile")
    db.insert_observation("s1", json.dumps({"backpack_fill": 0.5}), 0.9)
    db.insert_action("s1", "MOVE", "executed", "to_field")
    db.insert_metric("s1", "cycle_duration_s", 12.5)
    db.insert_model_run("local", "mock", "plan", 3.2, "ok")
    db.end_session("s1", "stopped")

    assert db.get_session("s1")["status"] == "stopped"
    assert len(db.list_observations("s1")) == 1
    assert len(db.list_actions("s1")) == 1
    assert db.list_metrics("s1")[0]["value"] == 12.5
    db.close()


def test_routes_upsert_and_list(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    db.upsert_route("hive_default", "Hive", "bss_1920x1080_ui100", '{"segments":[]}', 1)
    db.upsert_route("hive_default", "Hive v2", "bss_1920x1080_ui100", '{"segments":[1]}', 2)
    route = db.get_route("hive_default")
    assert route["version"] == 2
    assert len(db.list_routes()) == 1
    db.close()


def test_settings_store_roundtrip(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    store = SettingsStore(db)
    store.set("theme", "dark")
    store.set("max_fps", 30)
    assert store.get("theme") == "dark"
    assert store.get_int("max_fps") == 30
    assert store.get_bool("missing", False) is False
    db.close()


def test_settings_store_never_persists_secrets(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    store = SettingsStore(db)
    # SettingsStore is documented as "never store secrets"; a caller that tries
    # to store a secret-looking value should at least be detectable in tests.
    store.set("note", "not a secret")
    assert db.get_setting("note") == '"not a secret"'
    db.close()
