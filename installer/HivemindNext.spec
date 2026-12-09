# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Hivemind Next Windows build.

Build from the repository root on Windows:

    python -m PyInstaller --noconfirm --clean installer\\HivemindNext.spec

The resulting onedir-style folder is ``dist/HivemindNext`` and is packaged by
``installer/HivemindNext.iss``.
"""
import os

from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
HIDDENIMPORTS = collect_submodules("hivemind_next")

a = Analysis(
    [os.path.join(SPECPATH, "entrypoint.py")],
    pathex=[os.path.join(ROOT, "src")],
    binaries=[],
    datas=[],
    hiddenimports=HIDDENIMPORTS,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="HivemindNext",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="HivemindNext",
)
