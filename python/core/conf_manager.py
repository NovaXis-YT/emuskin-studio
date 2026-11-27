"""Safe parser and editor for BlueStacks 5 / MSI App Player 5 bluestacks.conf."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class InstanceSettings:
    instance_name: str = "Pie64"
    cpus: int = 4
    ram_mb: int = 4096
    fps: int = 60
    high_fps: bool = True
    vsync: bool = False
    width: int = 1920
    height: int = 1080
    dpi: int = 240
    adb_port: int = 5555
    enable_adb: bool = True
    enable_root: bool = False


class BluestacksConf:
    """Reads and writes key="value" entries in bluestacks.conf with automatic backup."""

    def __init__(self, conf_path: Path) -> None:
        self.conf_path = conf_path
        self.lines: List[str] = []
        self.data: Dict[str, str] = {}
        self.load()

    @staticmethod
    def find_conf(data_dir: Optional[Path]) -> Optional[Path]:
        candidates = []
        if data_dir:
            candidates.append(data_dir / "bluestacks.conf")
            candidates.append(data_dir.parent / "bluestacks.conf")
        for base in [
            Path("C:/ProgramData/BlueStacks_msi5/bluestacks.conf"),
            Path("C:/ProgramData/BlueStacks_nxt/bluestacks.conf"),
        ]:
            candidates.append(base)
        for p in candidates:
            if p.exists():
                return p
        return None

    def load(self) -> None:
        if not self.conf_path.exists():
            return
        self.lines = self.conf_path.read_text(encoding="utf-8", errors="replace").splitlines()
        self.data.clear()
        for line in self.lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            self.data[k.strip()] = v.strip().strip('"')

    def list_instances(self) -> List[str]:
        names = set()
        for k in self.data:
            if k.startswith("bst.instance."):
                parts = k.split(".")
                if len(parts) >= 3:
                    names.add(parts[2])
        return sorted(names) or ["Pie64"]

    def get(self, key: str, default: str = "") -> str:
        return self.data.get(key, default)

    def set(self, key: str, value: str) -> None:
        self.data[key] = value
        prefix = f"{key}="
        for i, line in enumerate(self.lines):
            if line.strip().startswith(prefix):
                self.lines[i] = f'{key}="{value}"'
                return
        self.lines.append(f'{key}="{value}"')

    def read_instance(self, instance_name: str) -> InstanceSettings:
        p = f"bst.instance.{instance_name}"
        return InstanceSettings(
            instance_name=instance_name,
            cpus=int(self.get(f"{p}.cpus", "4") or 4),
            ram_mb=int(self.get(f"{p}.ram", "4096") or 4096),
            fps=int(self.get(f"{p}.max_fps", self.get("bst.max_fps", "60")) or 60),
            high_fps=self.get("bst.enable_high_fps", "1") == "1",
            vsync=self.get("bst.enable_vsync", "0") == "1",
            width=int(self.get(f"{p}.fb_width", "1920") or 1920),
            height=int(self.get(f"{p}.fb_height", "1080") or 1080),
            dpi=int(self.get(f"{p}.dpi", "240") or 240),
            adb_port=int(self.get(f"{p}.status.adb_port", "5555") or 5555),
            enable_adb=self.get("bst.enable_adb_access", "1") == "1",
            enable_root=self.get(f"{p}.enable_root_access", "0") == "1",
        )

    def write_instance(self, s: InstanceSettings) -> None:
        p = f"bst.instance.{s.instance_name}"
        self.set(f"{p}.cpus", str(s.cpus))
        self.set(f"{p}.ram", str(s.ram_mb))
        self.set(f"{p}.max_fps", str(s.fps))
        self.set("bst.max_fps", str(s.fps))
        self.set("bst.enable_high_fps", "1" if s.high_fps else "0")
        self.set("bst.enable_vsync", "1" if s.vsync else "0")
        self.set(f"{p}.fb_width", str(s.width))
        self.set(f"{p}.fb_height", str(s.height))
        self.set(f"{p}.dpi", str(s.dpi))
        self.set("bst.enable_adb_access", "1" if s.enable_adb else "0")
        self.set(f"{p}.enable_root_access", "1" if s.enable_root else "0")

    def save(self) -> Path:
        bak = self.conf_path.with_suffix(".conf.emuskin.bak")
        if self.conf_path.exists() and not bak.exists():
            shutil.copy2(self.conf_path, bak)
        self.conf_path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        return bak
