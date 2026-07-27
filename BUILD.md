# Building a standalone KeyAxis.exe

# Bundling KeyAxis into a standalone KeyAxis.exe (PyInstaller)

Goal: a single windowed executable that a user runs with no Python installed. The tricky bits are (1) bundling `ui.html` as data and loading it via a runtime path, (2) pulling in the `hid`/`hidapi` DLL and `vgamepad`'s bundled files, and (3) building windowed (no console).

## 0. Prereqs
```bat
python -m pip install -r requirements.txt
python -m pip install pyinstaller
```

## 1. Load ui.html from a bundle-aware path (do this in app.py)
PyInstaller unpacks data to a temp dir exposed as `sys._MEIPASS`. Resolve the HTML like this so it works both from source and frozen:
```python
import os, sys
def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)
# ...
webview.create_window("KeyAxis", url=resource_path("ui.html"), js_api=api)
```

## 2. One-liner build (quick)
```bat
pyinstaller --noconfirm --clean --windowed --name KeyAxis ^
  --add-data "ui.html;." ^
  --collect-all vgamepad ^
  --collect-all hid ^
  --collect-submodules webview ^
  --icon keyaxis.ico ^
  app.py
```
Notes:
- `--windowed` (aka `--noconsole`) = no black console window.
- `--add-data "SRC;DEST"` uses a **semicolon** on Windows (colon on Linux/mac).
- `--collect-all vgamepad` grabs vgamepad's bundled ViGEm client DLLs/data. `--collect-all hid` grabs the `hidapi` DLL. If your build errors on a missing DLL, that's almost always one of these — `--collect-all` is the blunt fix.
- `--collect-submodules webview` ensures the correct pywebview platform backend (edgechromium/WebView2 on Win11) is included. If the window is blank, also try `--collect-all webview`.

## 3. Preferred: a checked-in KeyAxis.spec
A spec is more reproducible than a long command. `KeyAxis.spec`:
```python
# KeyAxis.spec
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas, binaries, hiddenimports = [], [], []
for pkg in ("vgamepad", "hid"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h
hiddenimports += collect_submodules("webview")
datas += [("ui.html", ".")]

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="KeyAxis",
    console=False,          # windowed, no terminal
    icon="keyaxis.ico",
    upx=False,
)
```
Build it:
```bat
pyinstaller --noconfirm --clean KeyAxis.spec
```
Output: `dist\KeyAxis.exe` (one-file). For faster startup / easier debugging use a one-folder build (drop `--onefile`; with a spec, use `COLLECT(...)` instead of a one-file `EXE`).

## 4. Icon
Provide `keyaxis.ico` (a real multi-resolution .ico — 16/32/48/256 px; convert a PNG with an online/`Pillow` converter). Without `--icon` the exe gets the generic PyInstaller icon.

## 5. Ship the driver note
The bundled exe still needs **ViGEmBus** installed on the target machine for pedals (link in README). Bundling can't install a kernel driver. State this in your release notes.

## 6. Gotchas
- Blank window → missing WebView2 runtime on old Win10 (ship the Evergreen bootstrapper) or missing pywebview backend (`--collect-all webview`).
- Antivirus false-positive on one-file exes is common; a one-folder build and/or code-signing reduces it.
- Test the exe on a **clean** machine with no Python — that's the only real proof it's self-contained.


## Licensing

Recommended: a source-available dual license — a permissive-for-personal license such as PolyForm Noncommercial 1.0.0 (or the Business Source License 1.1) for the public repo, keeping personal, hobby, and evaluation use free while reserving all commercial use and redistribution. Pair it with a short COMMERCIAL.md stating that a separate paid commercial license is available on request, so you can monetize without a viral copyleft or giving away a permissive MIT grant that lets others resell your work. Avoid pure MIT/Apache here (they permit unrestricted commercial reuse) and avoid GPL (its copyleft can deter the paying customers you want) — the noncommercial-plus-commercial split keeps the code visible and the revenue yours.