"""Build the Python release artifacts (sdist + wheel + SHA256SUMS).

Cross-platform; run from the repository root:

    python scripts/build_release.py

The Windows installer is built separately on Windows with
``scripts/build_windows.ps1`` (PyInstaller + Inno Setup).
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    subprocess.check_call([sys.executable, "-m", "build", "--sdist", "--wheel"], cwd=ROOT)

    artifacts = sorted(p for p in DIST.iterdir() if p.is_file())
    if not artifacts:
        print("no artifacts produced", file=sys.stderr)
        return 1
    lines = [f"{sha256(p)}  {p.name}" for p in artifacts]
    (DIST / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
