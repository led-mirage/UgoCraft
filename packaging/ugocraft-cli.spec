# -*- mode: python ; coding: utf-8 -*-

import os
import shutil
from pathlib import Path


ROOT = Path(SPECPATH).parent
SRC = ROOT / "src"
ASSETS = SRC / "ugocraft" / "gui" / "assets"

datas = [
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
    [str(SRC / "ugocraft" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["webview", "clr", "clr_loader", "pythonnet"],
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
    name="UgoCraftCLI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ASSETS / "app-icon.ico"),
    version=str(ROOT / "packaging" / "windows_cli_version_info.txt"),
)
