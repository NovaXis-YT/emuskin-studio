"""EmuSkin Studio — PySide6 GUI for MSI App Player 5 & BlueStacks 5 UI Modding & Runtime Injection."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    PROJECT_ROOT = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    THEMES_ROOT = Path(sys.executable).resolve().parent / "themes"
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    THEMES_ROOT = PROJECT_ROOT / "themes"

sys.path.insert(0, str(PROJECT_ROOT / "python"))

from core.detector import EmulatorInstall, detect_emulators, inspect_directory
from core.injector_bridge import (
    find_running_emulators,
    inject_into_pid,
    load_ui_dump,
    locate_native_binaries,
)
from core.rcc_parser import RccArchive
from core.theme_engine import StaticPatcher, ThemeConfig, generate_qss


class EmuSkinStudio(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("EmuSkin Studio — MSI 5 & BlueStacks 5 Qt UI Modder")
        self.resize(1180, 760)

        self.installs: list[EmulatorInstall] = []
        self.selected_install: Optional[EmulatorInstall] = None
        self.active_theme_dir = THEMES_ROOT / "cyber_dark"
        self.theme_cfg = self._load_or_default_theme()
        self.override_map: Dict[Path, Path] = {}

        tabs = QTabWidget()
        tabs.addTab(self._build_target_tab(), "1. Emulator & Live Hook")
        tabs.addTab(self._build_theme_tab(), "2. A-to-Z Theme & QSS")
        tabs.addTab(self._build_rcc_tab(), "3. RCC & Static Modder")
        self.setCentralWidget(tabs)

        self.refresh_installs()
        self.refresh_processes()

    def _load_or_default_theme(self) -> ThemeConfig:
        json_path = self.active_theme_dir / "theme.json"
        if not json_path.exists():
            bundled = PROJECT_ROOT / "themes" / "cyber_dark" / "theme.json"
            if bundled.exists():
                json_path = bundled
        if json_path.exists():
            try:
                return ThemeConfig.from_json(json_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return ThemeConfig()

    # ------------------------------------------------------------------
    # Tab 1: Emulator Detector & Runtime Injector
    # ------------------------------------------------------------------
    def _build_target_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)

        top_bar = QHBoxLayout()
        btn_scan = QPushButton("Scan Installed Emulators")
        btn_scan.clicked.connect(self.refresh_installs)
        btn_browse = QPushButton("Browse Custom Folder...")
        btn_browse.clicked.connect(self.browse_custom_emulator)
        top_bar.addWidget(btn_scan)
        top_bar.addWidget(btn_browse)
        top_bar.addStretch()
        layout.addLayout(top_bar)

        splitter = QSplitter(Qt.Horizontal)

        self.install_list = QListWidget()
        self.install_list.currentRowChanged.connect(self.on_install_selected)
        splitter.addWidget(self.install_list)

        self.install_details = QPlainTextEdit()
        self.install_details.setReadOnly(True)
        splitter.addWidget(self.install_details)
        splitter.setSizes([320, 820])
        layout.addWidget(splitter, 2)

        # Runtime Injection Box
        inj_box = QGroupBox("Runtime Qt Hook Injection (bs_ui_hook.dll)")
        inj_layout = QVBoxLayout(inj_box)

        proc_bar = QHBoxLayout()
        btn_refresh_proc = QPushButton("Refresh Running Processes")
        btn_refresh_proc.clicked.connect(self.refresh_processes)
        btn_inject = QPushButton("Inject Hook into Selected Process")
        btn_inject.clicked.connect(self.inject_selected_process)
        btn_dump = QPushButton("Load ui_dump.json")
        btn_dump.clicked.connect(self.show_ui_dump)
        proc_bar.addWidget(btn_refresh_proc)
        proc_bar.addWidget(btn_inject)
        proc_bar.addWidget(btn_dump)
        proc_bar.addStretch()
        inj_layout.addLayout(proc_bar)

        self.proc_list = QListWidget()
        inj_layout.addWidget(self.proc_list)
        layout.addWidget(inj_box, 1)

        return root

    def refresh_installs(self) -> None:
        self.installs = detect_emulators()
        self.install_list.clear()
        for inst in self.installs:
            self.install_list.addItem(f"{inst.name} ({inst.qt_version}) — {inst.install_dir}")
        if not self.installs:
            self.install_details.setPlainText(
                "No MSI App Player 5 or BlueStacks 5 installation auto-detected.\n"
                "Click 'Browse Custom Folder...' to select your emulator directory."
            )

    def browse_custom_emulator(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Emulator Install Folder")
        if not folder:
            return
        info = inspect_directory(Path(folder), name="Custom Emulator", variant="custom")
        if info:
            self.installs.append(info)
            self.install_list.addItem(f"{info.name} ({info.qt_version}) — {info.install_dir}")
            self.install_list.setCurrentRow(len(self.installs) - 1)

    def on_install_selected(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.installs):
            self.selected_install = None
            return
        inst = self.installs[idx]
        self.selected_install = inst
        lines = [
            f"Name: {inst.name}",
            f"Variant: {inst.variant}",
            f"Version: {inst.version}",
            f"Qt Version: {inst.qt_version}",
            f"Install Dir: {inst.install_dir}",
            f"Data Dir: {inst.data_dir or 'N/A'}",
            "",
            f"Executables ({len(inst.executables)}):",
            *[f"  - {e.name}" for e in inst.executables],
            "",
            f"Qt DLLs ({len(inst.qt_dlls)}):",
            *[f"  - {d}" for d in inst.qt_dlls[:20]],
            "",
            f"RCC Archives ({len(inst.rcc_files)}):",
            *[f"  - {r}" for r in inst.rcc_files[:20]],
            "",
            f"QML Files ({len(inst.qml_files)}):",
            *[f"  - {q}" for q in inst.qml_files[:20]],
        ]
        self.install_details.setPlainText("\n".join(lines))

    def refresh_processes(self) -> None:
        self.proc_list.clear()
        procs = find_running_emulators()
        for p in procs:
            self.proc_list.addItem(f"{p.name} (PID {p.pid}) — {p.exe_path}")
        if not procs:
            self.proc_list.addItem("No running emulator processes found (launch MSI 5 / BlueStacks 5 first).")

    def inject_selected_process(self) -> None:
        item = self.proc_list.currentItem()
        if not item or "PID " not in item.text():
            QMessageBox.warning(self, "No Process", "Select a running emulator process first.")
            return
        pid_str = item.text().split("PID ")[1].split(")")[0]
        pid = int(pid_str)

        bins = locate_native_binaries(PROJECT_ROOT)
        if not bins["dll"] or not bins["injector"]:
            QMessageBox.critical(
                self,
                "Native Binaries Not Built",
                "bs_ui_hook.dll or emuskin_injector.exe not found.\n"
                "Build them with CMake + Visual Studio 2022 (see README.md).",
            )
            return

        self.save_active_theme()
        ok, out = inject_into_pid(bins["injector"], bins["dll"], pid, self.active_theme_dir)
        if ok:
            QMessageBox.information(self, "Injected", f"Hook injected into PID {pid}.\n{out}")
        else:
            QMessageBox.critical(self, "Injection Failed", out)

    def show_ui_dump(self) -> None:
        dump = load_ui_dump(self.active_theme_dir)
        if not dump:
            QMessageBox.information(self, "No Dump", "No ui_dump.json found yet. Inject the hook first.")
            return
        import json
        self.install_details.setPlainText(json.dumps(dump, indent=2))

    # ------------------------------------------------------------------
    # Tab 2: Theme & QSS Editor
    # ------------------------------------------------------------------
    def _build_theme_tab(self) -> QWidget:
        root = QWidget()
        layout = QHBoxLayout(root)

        left = QWidget()
        form = QFormLayout(left)

        self.ed_title = QLineEdit(self.theme_cfg.window_title)
        self.chk_dark_title = QCheckBox("Enable Windows Dark Titlebar (DWM)")
        self.chk_dark_title.setChecked(self.theme_cfg.dark_titlebar)
        self.sp_radius = QSpinBox()
        self.sp_radius.setRange(0, 24)
        self.sp_radius.setValue(self.theme_cfg.palette.border_radius)

        form.addRow("Window Title:", self.ed_title)
        form.addRow("", self.chk_dark_title)
        form.addRow("Corner Radius:", self.sp_radius)

        self.color_fields: Dict[str, QLineEdit] = {}
        for key, label in [
            ("window_bg", "Window Background"),
            ("panel_bg", "Panel Background"),
            ("surface_bg", "Surface / Button"),
            ("accent", "Accent Color"),
            ("text_primary", "Primary Text"),
            ("border", "Border Color"),
        ]:
            row = QHBoxLayout()
            ed = QLineEdit(getattr(self.theme_cfg.palette, key))
            btn = QPushButton("Pick")
            btn.clicked.connect(lambda _=False, e=ed: self._pick_color(e))
            row.addWidget(ed)
            row.addWidget(btn)
            self.color_fields[key] = ed
            form.addRow(label + ":", row)

        btn_gen = QPushButton("Generate QSS from Palette")
        btn_gen.clicked.connect(self.regenerate_qss)
        btn_save = QPushButton("Save & Hot-Reload Active Theme")
        btn_save.clicked.connect(self.save_active_theme)
        form.addRow(btn_gen)
        form.addRow(btn_save)

        self.qss_editor = QPlainTextEdit()
        qss_file = self.active_theme_dir / "style.qss"
        if qss_file.exists():
            self.qss_editor.setPlainText(qss_file.read_text(encoding="utf-8"))
        else:
            self.qss_editor.setPlainText(generate_qss(self.theme_cfg))

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.qss_editor)
        splitter.setSizes([380, 780])
        layout.addWidget(splitter)
        return root

    def _pick_color(self, target_edit: QLineEdit) -> None:
        col = QColorDialog.getColor(parent=self)
        if col.isValid():
            target_edit.setText(col.name())

    def _sync_cfg_from_ui(self) -> None:
        self.theme_cfg.window_title = self.ed_title.text()
        self.theme_cfg.dark_titlebar = self.chk_dark_title.isChecked()
        self.theme_cfg.palette.border_radius = self.sp_radius.value()
        for key, ed in self.color_fields.items():
            setattr(self.theme_cfg.palette, key, ed.text().strip())

    def regenerate_qss(self) -> None:
        self._sync_cfg_from_ui()
        self.qss_editor.setPlainText(generate_qss(self.theme_cfg))

    def save_active_theme(self) -> None:
        self._sync_cfg_from_ui()
        self.active_theme_dir.mkdir(parents=True, exist_ok=True)
        (self.active_theme_dir / "theme.json").write_text(self.theme_cfg.to_json(), encoding="utf-8")
        (self.active_theme_dir / "style.qss").write_text(self.qss_editor.toPlainText(), encoding="utf-8")

    # ------------------------------------------------------------------
    # Tab 3: RCC Inspector & Static Asset Modder
    # ------------------------------------------------------------------
    def _build_rcc_tab(self) -> QWidget:
        root = QWidget()
        layout = QVBoxLayout(root)

        bar = QHBoxLayout()
        btn_open_rcc = QPushButton("Open .rcc File...")
        btn_open_rcc.clicked.connect(self.open_rcc_file)
        btn_extract = QPushButton("Extract .rcc Contents...")
        btn_extract.clicked.connect(self.extract_current_rcc)
        btn_add_override = QPushButton("Queue Asset Replacement...")
        btn_add_override.clicked.connect(self.queue_asset_override)
        btn_apply_static = QPushButton("Apply Static Overrides (with Backup)")
        btn_apply_static.clicked.connect(self.apply_static_overrides)
        btn_restore = QPushButton("Restore Original Files")
        btn_restore.clicked.connect(self.restore_static_backups)

        for b in [btn_open_rcc, btn_extract, btn_add_override, btn_apply_static, btn_restore]:
            bar.addWidget(b)
        bar.addStretch()
        layout.addLayout(bar)

        self.current_rcc: Optional[RccArchive] = None
        self.rcc_tree = QTreeWidget()
        self.rcc_tree.setHeaderLabels(["Resource Path", "Type", "Size (bytes)", "Compressed"])
        layout.addWidget(self.rcc_tree)

        self.override_status = QLabel("Queued static overrides: 0")
        layout.addWidget(self.override_status)
        return root

    def open_rcc_file(self) -> None:
        start_dir = str(self.selected_install.install_dir) if self.selected_install else ""
        path, _ = QFileDialog.getOpenFileName(self, "Open Qt .rcc Archive", start_dir, "Qt Resource (*.rcc)")
        if not path:
            return
        try:
            arc = RccArchive(Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "RCC Error", str(exc))
            return

        self.current_rcc = arc
        self.rcc_tree.clear()
        for entry in arc.entries:
            item = QTreeWidgetItem([
                entry.path,
                "DIR" if entry.is_dir else "FILE",
                str(entry.size),
                "Yes" if entry.compressed else "No",
            ])
            self.rcc_tree.addTopLevelItem(item)

    def extract_current_rcc(self) -> None:
        if not self.current_rcc:
            QMessageBox.warning(self, "No RCC", "Open a .rcc file first.")
            return
        out = QFileDialog.getExistingDirectory(self, "Select Output Folder for Extracted Assets")
        if not out:
            return
        count = self.current_rcc.extract_all(Path(out))
        QMessageBox.information(self, "Extracted", f"Extracted {count} files to {out}")

    def queue_asset_override(self) -> None:
        if not self.selected_install:
            QMessageBox.warning(self, "No Target", "Select an emulator installation in Tab 1 first.")
            return
        src, _ = QFileDialog.getOpenFileName(self, "Select Replacement File")
        if not src:
            return
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Select Target File Inside Emulator Directory to Replace",
            str(self.selected_install.install_dir),
        )
        if not dest:
            return
        try:
            rel = Path(dest).resolve().relative_to(self.selected_install.install_dir.resolve())
        except ValueError:
            QMessageBox.warning(self, "Invalid Path", "Target must be inside the emulator install directory.")
            return
        self.override_map[rel] = Path(src)
        self.override_status.setText(f"Queued static overrides: {len(self.override_map)}")

    def apply_static_overrides(self) -> None:
        if not self.selected_install or not self.override_map:
            QMessageBox.warning(self, "Nothing to Apply", "Select a target emulator and queue at least one override.")
            return
        patcher = StaticPatcher(self.selected_install.install_dir)
        applied = patcher.apply_overrides(self.override_map)
        QMessageBox.information(self, "Applied", f"Patched {len(applied)} file(s). Backups saved in .emuskin_backup.")

    def restore_static_backups(self) -> None:
        if not self.selected_install:
            QMessageBox.warning(self, "No Target", "Select an emulator installation in Tab 1 first.")
            return
        patcher = StaticPatcher(self.selected_install.install_dir)
        restored = patcher.restore_all()
        QMessageBox.information(self, "Restored", f"Restored {restored} original file(s).")


def main() -> None:
    app = QApplication(sys.argv)
    win = EmuSkinStudio()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
