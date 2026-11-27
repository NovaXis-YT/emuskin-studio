"""ADB helper wrapping HD-Adb.exe for BlueStacks 5 / MSI App Player 5."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple


class AdbManager:
    """Runs ADB commands against the emulator's Android instance."""

    def __init__(self, adb_exe: Optional[Path] = None, port: int = 5555) -> None:
        self.adb_exe = adb_exe
        self.port = port

    @staticmethod
    def find_adb(install_dir: Optional[Path]) -> Optional[Path]:
        if install_dir:
            for name in ("HD-Adb.exe", "adb.exe"):
                p = install_dir / name
                if p.exists():
                    return p
        which = shutil.which("adb")
        return Path(which) if which else None

    @property
    def target(self) -> str:
        return f"127.0.0.1:{self.port}"

    def _run(self, args: List[str], timeout: int = 20) -> Tuple[bool, str]:
        if not self.adb_exe or not self.adb_exe.exists():
            return False, "HD-Adb.exe not found. Select a valid emulator folder first."
        cmd = [str(self.adb_exe), *args]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            out = (proc.stdout + "\n" + proc.stderr).strip()
            return proc.returncode == 0, out
        except Exception as exc:
            return False, str(exc)

    def connect(self) -> Tuple[bool, str]:
        return self._run(["connect", self.target], timeout=10)

    def list_packages(self, third_party_only: bool = True) -> Tuple[bool, List[str]]:
        self.connect()
        args = ["-s", self.target, "shell", "pm", "list", "packages"]
        if third_party_only:
            args.append("-3")
        ok, out = self._run(args)
        if not ok:
            return False, [out]
        pkgs = [
            line.replace("package:", "").strip()
            for line in out.splitlines()
            if line.strip().startswith("package:")
        ]
        return True, sorted(pkgs)

    def install_apk(self, apk_path: Path) -> Tuple[bool, str]:
        self.connect()
        return self._run(["-s", self.target, "install", "-r", str(apk_path)], timeout=90)

    def uninstall_package(self, pkg: str) -> Tuple[bool, str]:
        self.connect()
        return self._run(["-s", self.target, "uninstall", pkg])

    def disable_package(self, pkg: str) -> Tuple[bool, str]:
        self.connect()
        return self._run(["-s", self.target, "shell", "pm", "disable-user", "--user", "0", pkg])

    def set_animation_scale(self, scale: float) -> Tuple[bool, str]:
        self.connect()
        val = str(scale)
        results = []
        for key in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
            ok, out = self._run(["-s", self.target, "shell", "settings", "put", "global", key, val])
            results.append(f"{key}={val}: {'OK' if ok else out}")
        return True, "\n".join(results)

    def push_wallpaper(self, image_path: Path) -> Tuple[bool, str]:
        self.connect()
        remote = "/sdcard/Pictures/emuskin_wallpaper.png"
        ok, out = self._run(["-s", self.target, "push", str(image_path), remote], timeout=30)
        if not ok:
            return False, out
        # Trigger media scanner so Android gallery / launcher sees it immediately
        self._run([
            "-s", self.target, "shell", "am", "broadcast",
            "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
            "-d", f"file://{remote}",
        ])
        return True, f"Wallpaper pushed to {remote}"
