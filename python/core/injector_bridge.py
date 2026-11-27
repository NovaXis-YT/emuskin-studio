"""Bridge between Python Studio GUI and the native C++ injector / hook DLL."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import psutil
except ImportError:
    psutil = None  # type: ignore[assignment]


TARGET_PROCESS_NAMES = {
    "hd-player.exe",
    "hd-multiinstancemanager.exe",
    "bluestacks.exe",
    "msiappplayer.exe",
}


@dataclass
class RunningEmulator:
    pid: int
    name: str
    exe_path: str


def find_running_emulators() -> List[RunningEmulator]:
    results: List[RunningEmulator] = []
    if psutil is not None:
        for proc in psutil.process_iter(["pid", "name", "exe"]):
            try:
                pname = (proc.info.get("name") or "").lower()
                if pname in TARGET_PROCESS_NAMES:
                    results.append(
                        RunningEmulator(
                            pid=proc.info["pid"],
                            name=proc.info["name"],
                            exe_path=proc.info.get("exe") or "",
                        )
                    )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    return results


def locate_native_binaries(project_root: Path) -> Dict[str, Optional[Path]]:
    """Locate built bs_ui_hook.dll and emuskin_injector.exe (supports PyInstaller _MEIPASS)."""
    import sys

    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "native_bin")  # type: ignore[attr-defined]
    candidates.extend([
        project_root / "native_bin",
        project_root / "build" / "native" / "Release",
        project_root / "build" / "native" / "Debug",
        project_root / "build" / "Release",
        project_root / "bin",
    ])
    dll_path: Optional[Path] = None
    exe_path: Optional[Path] = None
    for base in candidates:
        if (base / "bs_ui_hook.dll").exists() and dll_path is None:
            dll_path = base / "bs_ui_hook.dll"
        if (base / "emuskin_injector.exe").exists() and exe_path is None:
            exe_path = base / "emuskin_injector.exe"
    return {"dll": dll_path, "injector": exe_path}


def inject_into_pid(injector_exe: Path, hook_dll: Path, pid: int, theme_dir: Path) -> tuple[bool, str]:
    """Run emuskin_injector.exe against a target PID with theme_dir passed via env."""
    env = dict(**subprocess.os.environ)
    env["EMUSKIN_THEME_DIR"] = str(theme_dir.resolve())
    proc = subprocess.run(
        [str(injector_exe), "--pid", str(pid), "--dll", str(hook_dll.resolve())],
        capture_output=True,
        text=True,
        env=env,
        timeout=15,
    )
    ok = proc.returncode == 0
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return ok, output


def load_ui_dump(theme_dir: Path) -> Optional[Dict[str, Any]]:
    dump_file = theme_dir / "ui_dump.json"
    if not dump_file.exists():
        return None
    return json.loads(dump_file.read_text(encoding="utf-8"))
