"""Release metadata consistency checks.

These guard the packaging contract: the version is the same everywhere, the
changelog/release notes exist, core dependencies are pinned, and critical source
paths contain no TODO/FIXME markers.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

import hivemind_next

ROOT = Path(__file__).resolve().parents[1]


def test_package_version_matches_pyproject():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["version"] == hivemind_next.__version__ == "0.1.0"


def test_installer_version_matches():
    text = (ROOT / "installer" / "HivemindNext.iss").read_text(encoding="utf-8")
    match = re.search(r'#define\s+MyAppVersion\s+"([^"]+)"', text)
    assert match and match.group(1) == hivemind_next.__version__


def test_changelog_and_release_notes_exist():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"[{hivemind_next.__version__}]" in changelog
    assert (ROOT / "docs" / f"release-notes-v{hivemind_next.__version__}.md").exists()


def test_core_dependencies_are_pinned():
    lock = (ROOT / "requirements.lock").read_text(encoding="utf-8")
    for package in ("numpy", "pydantic", "opencv-python-headless", "pyyaml", "psutil"):
        pattern = re.compile(rf"^{re.escape(package)}==\S+$", re.MULTILINE)
        assert pattern.search(lock), f"{package} is not pinned"


def test_license_present():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8", errors="ignore")
    assert "GNU GENERAL PUBLIC LICENSE" in text


def test_no_todo_in_critical_paths():
    critical = [
        ROOT / "src" / "hivemind_next" / "safety",
        ROOT / "src" / "hivemind_next" / "core",
        ROOT / "src" / "hivemind_next" / "platform",
        ROOT / "src" / "hivemind_next" / "replay",
    ]
    for folder in critical:
        for path in folder.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            assert "TODO" not in text and "FIXME" not in text, path


def test_committed_assets_exist():
    assert (ROOT / "assets" / "dataset" / "labels.json").exists()
    assert (ROOT / "assets" / "replays" / "prototype-0.1" / "events.jsonl").exists()
