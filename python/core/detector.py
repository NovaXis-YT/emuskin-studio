"""Auto-detector for MSI App Player 5 and BlueStacks 5 installations."""

from __future__ import annotations

import os
import winreg
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class EmulatorInstall:
    name: str  # "MSI App Player 5" or "BlueStacks 5"
    variant: str  # "msi5" or "bs5" or "custom"
    install_dir: Path
    data_dir: Optional[Path] = None
    version: str = "Unknown"
    qt_version: str = "Unknown"  # "Qt5" / "Qt6" / "Unknown"
    qt_dlls: List[str] = field(default_factory=list)
    executables: List[Path] = field(default_factory=list)
    rcc_files: List[Path] = field(default_factory=list)
    qml_files: List[Path] = field(default_factory=list)
    asset_dirs: List[Path] = field(default_factory=list)


_REGISTRY_ROOTS = [
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\BlueStacks_msi5", "MSI App Player 5", "msi5"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\BlueStacks_msi5", "MSI App Player 5", "msi5"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\BlueStacks_nxt", "BlueStacks 5", "bs5"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\BlueStacks_nxt", "BlueStacks 5", "bs5"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\BlueStacks", "BlueStacks", "bs5"),
]

_KNOWN_FOLDER_NAMES = [
    ("BlueStacks_msi5", "MSI App Player 5", "msi5"),
    ("BlueStacks_nxt", "BlueStacks 5", "bs5"),
]


def _read_reg_value(key, name: str) -> Optional[str]:
    try:
        val, _ = winreg.QueryValueEx(key, name)
        return str(val) if val else None
    except OSError:
        return None


def inspect_directory(install_dir: Path, name: str = "Custom Emulator", variant: str = "custom",
                      data_dir: Optional[Path] = None, version: str = "Unknown") -> Optional[EmulatorInstall]:
    """Inspect a candidate emulator directory for Qt DLLs, executables, and resources."""
    if not install_dir.exists() or not install_dir.is_dir():
        return None

    qt_dlls: List[str] = []
    qt_version = "Unknown"
    executables: List[Path] = []
    rcc_files: List[Path] = []
    qml_files: List[Path] = []
    asset_dirs: List[Path] = []

    target_exes = {"hd-player.exe", "hd-multiinstancemanager.exe", "bluestacks.exe", "msiappplayer.exe"}

    for entry in install_dir.iterdir():
        low = entry.name.lower()
        if entry.is_file():
            if low.startswith("qt5") and low.endswith(".dll"):
                qt_dlls.append(entry.name)
                qt_version = "Qt5"
            elif low.startswith("qt6") and low.endswith(".dll"):
                qt_dlls.append(entry.name)
                qt_version = "Qt6"
            elif low in target_exes or (low.startswith("hd-") and low.endswith(".exe")):
                executables.append(entry)
        elif entry.is_dir() and low in {"assets", "qml", "themes", "skins", "locales", "translations"}:
            asset_dirs.append(entry)

    # Search for .rcc and .qml files (bounded depth for speed)
    for root_dir in [install_dir] + ([data_dir] if data_dir and data_dir.exists() else []):
        for dirpath, dirnames, filenames in os.walk(root_dir):
            depth = Path(dirpath).relative_to(root_dir).parts
            if len(depth) > 4:
                dirnames[:] = []
                continue
            for fn in filenames:
                low_fn = fn.lower()
                if low_fn.endswith(".rcc"):
                    rcc_files.append(Path(dirpath) / fn)
                elif low_fn.endswith(".qml"):
                    qml_files.append(Path(dirpath) / fn)

    return EmulatorInstall(
        name=name,
        variant=variant,
        install_dir=install_dir,
        data_dir=data_dir,
        version=version,
        qt_version=qt_version,
        qt_dlls=sorted(qt_dlls),
        executables=sorted(executables),
        rcc_files=sorted(rcc_files),
        qml_files=sorted(qml_files),
        asset_dirs=sorted(asset_dirs),
    )


def detect_emulators() -> List[EmulatorInstall]:
    """Discover installed MSI App Player 5 and BlueStacks 5 instances."""
    found: List[EmulatorInstall] = []
    seen_dirs: set[Path] = set()

    # 1. Registry lookup
    for hive, subkey, name, variant in _REGISTRY_ROOTS:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                inst = _read_reg_value(key, "InstallDir")
                data = _read_reg_value(key, "DataDir") or _read_reg_value(key, "UserDefinedDir")
                ver = _read_reg_value(key, "Version") or "Unknown"
                if inst:
                    p = Path(inst).resolve()
                    if p not in seen_dirs:
                        d = Path(data).resolve() if data else None
                        info = inspect_directory(p, name=name, variant=variant, data_dir=d, version=ver)
                        if info:
                            found.append(info)
                            seen_dirs.add(p)
        except OSError:
            continue

    # 2. Fallback common paths across drives C..F
    for drive in ["C:", "D:", "E:", "F:"]:
        for base in ["Program Files", "Program Files (x86)"]:
            for folder, name, variant in _KNOWN_FOLDER_NAMES:
                p = Path(f"{drive}/{base}/{folder}")
                if p.exists():
                    rp = p.resolve()
                    if rp not in seen_dirs:
                        data_p = Path(f"{drive}/ProgramData/{folder}")
                        info = inspect_directory(
                            rp,
                            name=name,
                            variant=variant,
                            data_dir=data_p if data_p.exists() else None,
                        )
                        if info:
                            found.append(info)
                            seen_dirs.add(rp)

    return found
