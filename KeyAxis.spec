# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for KeyAxis.

Build:  pyinstaller --noconfirm --clean KeyAxis.spec
Output: dist\\KeyAxis\\KeyAxis.exe  (one-FOLDER build)

One-folder rather than one-file on purpose:
  * starts noticeably faster (no unpack-to-temp on every launch),
  * far fewer antivirus false positives,
  * and the Inno Setup installer packs the folder anyway, so the user never
    sees it.

User data (calibration.json / settings.json) is NOT written here - app.py puts
it in %LOCALAPPDATA%\\KeyAxis once frozen, so an install into Program Files
still works without admin rights and survives upgrades.
"""
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas, binaries, hiddenimports = [], [], []

# vgamepad ships the ViGEm client DLLs; hid ships hidapi.dll. Missing-DLL errors
# at runtime are nearly always one of these two - collect_all is the blunt fix.
for pkg in ("vgamepad", "hid"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# Pull in the right pywebview platform backend (edgechromium/WebView2 on Windows).
hiddenimports += collect_submodules("webview")

# Read-only resources loaded through resource_path().
datas += [("ui.html", ".")]

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "PIL"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KeyAxis",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # windowed - no black terminal
    icon="keyaxis.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="KeyAxis",
)
