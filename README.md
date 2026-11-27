# EmuSkin Studio — MSI App Player 5 & BlueStacks 5 Qt UI Modder & Runtime Injector

A complete toolkit to customize **A-to-Z** the Qt-based UI of **MSI App Player 5** and **BlueStacks 5**, combining:

1. **Static Resource & Asset Modder (`python/core/`)**
   - Auto-detects MSI App Player 5 (`BlueStacks_msi5`) and BlueStacks 5 (`BlueStacks_nxt`) installations via Windows Registry & common paths.
   - Inspects Qt DLL versions (`Qt5*.dll` / `Qt6*.dll`), `.rcc` resource archives, QML/QSS/icon assets.
   - Pure-Python `.rcc` v1/v2/v3 parser & extractor (inspects embedded/external Qt resource trees).
   - Safe backup & 1-click restore before any static file modification.

2. **Runtime Qt UI Hook & Injector (`native/`)**
   - **`bs_ui_hook.dll`**: C++20 DLL injected into `HD-Player.exe` / `HD-MultiInstanceManager.exe` (or loaded via proxy DLL).
   - Dynamically resolves Qt5/Qt6 exports at runtime (no compile-time Qt SDK required).
   - **Live QSS Injection & Hot-Reload**: Applies `style.qss` to `QApplication` and watches for file edits in real time.
   - **Qt Resource Override**: Registers custom `.rcc` packs via `QResource::registerResource`.
   - **Live UI Tree Dumper**: Walks `QApplication::allWindows()` / `topLevelWidgets()` and QML `QQuickWindow` item trees, exporting every widget/QML item (`objectName`, `className`, geometry, properties) to `ui_dump.json` so you can target any element.
   - **Window & Branding Overrides**: Custom window titles, DWM dark/Mica titlebar, and hiding unwanted panels/ads by `objectName`.
   - **`emuskin_injector.exe`**: Lightweight Win32 CLI injector (`CreateRemoteThread` + `LoadLibraryW`) to attach `bs_ui_hook.dll` to running emulator processes or launch them suspended.

3. **EmuSkin Studio GUI (`python/studio.py`)**
   - PySide6 desktop app with Target Detector, Live UI Tree Inspector, Visual Palette & QSS Editor, Asset/Icon Replacer, and 1-Click Inject / Patch / Restore.

---

## Project Structure

```text
msi emulator/
├── CMakeLists.txt              # Builds bs_ui_hook.dll and emuskin_injector.exe
├── requirements.txt            # Python dependencies (PySide6, pywin32, etc.)
├── native/
│   ├── CMakeLists.txt
│   ├── include/
│   │   ├── qt_dynamic.h        # Dynamic Qt5/Qt6 symbol resolver (zero Qt SDK dep)
│   │   └── theme_config.h      # JSON/INI theme config & hot-reload watcher
│   └── src/
│       ├── dllmain.cpp         # Hook entry point, worker thread, hot-reload loop
│       ├── qt_dynamic.cpp      # Qt5/Qt6 runtime symbol resolution & tree walker
│       ├── theme_config.cpp    # Config loader, panel hider, DWM titlebar styling
│       └── injector.cpp        # Win32 CLI injector (emuskin_injector.exe)
├── python/
│   ├── studio.py               # EmuSkin Studio (PySide6 main GUI)
│   └── core/
│       ├── __init__.py
│       ├── detector.py         # Registry & filesystem detector for MSI 5 / BS5
│       ├── rcc_parser.py       # Pure-Python Qt .rcc (v1/v2/v3) inspector & extractor
│       ├── theme_engine.py     # Palette -> QSS generator, backup & static patcher
│       └── injector_bridge.py  # Python wrapper to invoke emuskin_injector.exe
└── themes/
    └── cyber_dark/             # Example A-to-Z dark neon theme pack
        ├── theme.json
        └── style.qss
```

---

## Prerequisites & Build Instructions

### 1. Python Environment (for EmuSkin Studio & Static Modder)
Install **Python 3.10+** (from [python.org](https://www.python.org/downloads/)), then:
```powershell
pip install -r requirements.txt
python python/studio.py
```

### 2. C++ Build Tools (for `bs_ui_hook.dll` & `emuskin_injector.exe`)
Install **Visual Studio 2022 Build Tools** (Desktop development with C++) and **CMake**, then:
```powershell
cmake -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release
```
Output binaries will be in `build/native/Release/`:
- `bs_ui_hook.dll`
- `emuskin_injector.exe`

> **Note:** Build `x64` for 64-bit BlueStacks 5 / MSI App Player 5 (`HD-Player.exe` is 64-bit).
