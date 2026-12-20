# -*- mode: python ; coding: utf-8 -*-

import os
import shutil
from pathlib import Path


ROOT = Path(SPECPATH).parent
SRC = ROOT / "src"
GUI = SRC / "ugocraft" / "gui"

datas = [
    (str(GUI / "web"), "ugocraft/gui/web"),
    (str(GUI / "assets"), "ugocraft/gui/assets"),
    (str(ROOT / "LICENSE"), "."),
]

binaries = []
if os.environ.get("UGOCRAFT_BUNDLE_FFMPEG") == "1":
    for executable_name in ("ffmpeg.exe", "ffprobe.exe"):
        variable = f"UGOCRAFT_{executable_name.removesuffix('.exe').upper()}_PATH"
        executable_path = os.environ.get(variable) or shutil.which(executable_name)
        if not executable_path:
            raise SystemExit(f"{executable_name} was not found for bundled build")
        binaries.append((str(Path(executable_path).resolve()), "."))

analysis = Analysis(
    [str(GUI / "__main__.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        "webview.platforms.edgechromium",
        "webview.platforms.winforms",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "cefpython3",
        "gi",
        "PyQt5",
        "PyQt6",
        "PySide2",
        "PySide6",
        "webview.platforms.android",
        "webview.platforms.cef",
        "webview.platforms.cocoa",
        "webview.platforms.gtk",
        "webview.platforms.qt",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="UgoCraft",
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
    icon=str(GUI / "assets" / "app-icon.ico"),
    version=str(ROOT / "packaging" / "windows_version_info.txt"),
)
