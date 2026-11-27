"""EmuSkin Studio — Full-Featured MSI App Player 5 & BlueStacks 5 Manager & UI Modder."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QSize, QTimer, Signal
from PySide6.QtGui import QIcon, QFont, QColor, QPalette, QPixmap, QPainter, QBrush, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QFrame,
    QSizePolicy,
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
from core.theme_engine import StaticPatcher, ThemeConfig, ThemePalette, generate_qss
from core.conf_manager import BluestacksConf, InstanceSettings
from core.adb_manager import AdbManager

# ─── Dark App Theme ──────────────────────────────────────────────────────
APP_QSS = """
QWidget {
    background-color: #0D0D12;
    color: #E0E0E8;
    font-family: "Segoe UI";
    font-size: 13px;
}
QMainWindow { background-color: #0D0D12; }

/* Sidebar */
#sidebar {
    background-color: #111118;
    border-right: 1px solid #1E1E2A;
}
#sidebar QPushButton {
    background: transparent;
    color: #888898;
    border: none;
    border-radius: 10px;
    padding: 12px 10px;
    font-size: 11px;
    text-align: center;
}
#sidebar QPushButton:hover {
    background-color: #1A1A28;
    color: #CCCCDD;
}
#sidebar QPushButton:checked, #sidebar QPushButton[active="true"] {
    background-color: #7C3AED;
    color: #FFFFFF;
}

/* Header bar */
#headerBar {
    background-color: #111118;
    border-bottom: 1px solid #1E1E2A;
    padding: 8px 20px;
}
#headerTitle {
    font-size: 18px;
    font-weight: bold;
    color: #FFFFFF;
}
#headerSub {
    font-size: 12px;
    color: #888898;
}

/* Cards */
QGroupBox {
    background-color: #13131C;
    border: 1px solid #1E1E2A;
    border-radius: 12px;
    padding: 18px 14px 14px 14px;
    margin-top: 8px;
    font-weight: bold;
    color: #CCCCDD;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 2px 10px;
    color: #AAAABC;
}

QPushButton {
    background-color: #1A1A28;
    color: #E0E0E8;
    border: 1px solid #2A2A3D;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #7C3AED;
    color: white;
    border-color: #9D5CFF;
}
QPushButton:pressed { background-color: #6D28D9; }
QPushButton:disabled {
    background-color: #111118;
    color: #555566;
    border-color: #1E1E2A;
}

/* Accent button variant */
QPushButton[accent="true"] {
    background-color: #7C3AED;
    color: white;
    border: none;
    font-weight: bold;
}
QPushButton[accent="true"]:hover { background-color: #9D5CFF; }

/* Danger button */
QPushButton[danger="true"] {
    background-color: #DC2626;
    color: white;
    border: none;
}
QPushButton[danger="true"]:hover { background-color: #EF4444; }

QLineEdit, QComboBox, QSpinBox, QSlider {
    background-color: #111118;
    color: #E0E0E8;
    border: 1px solid #2A2A3D;
    border-radius: 8px;
    padding: 6px 10px;
}
QLineEdit:focus, QComboBox:focus { border-color: #7C3AED; }

QPlainTextEdit, QTextBrowser {
    background-color: #0A0A10;
    color: #C8C8D8;
    border: 1px solid #1E1E2A;
    border-radius: 8px;
    padding: 8px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 12px;
}

QCheckBox {
    spacing: 8px;
    color: #CCCCDD;
}
QCheckBox::indicator {
    width: 18px; height: 18px;
    border-radius: 4px;
    border: 1px solid #2A2A3D;
    background: #111118;
}
QCheckBox::indicator:checked {
    background-color: #7C3AED;
    border-color: #9D5CFF;
}

QListWidget {
    background-color: #0D0D12;
    border: 1px solid #1E1E2A;
    border-radius: 8px;
    padding: 4px;
}
QListWidget::item {
    padding: 8px 12px;
    border-radius: 6px;
}
QListWidget::item:selected {
    background-color: #7C3AED;
    color: white;
}
QListWidget::item:hover { background-color: #1A1A28; }

QTreeWidget {
    background-color: #0D0D12;
    border: 1px solid #1E1E2A;
    border-radius: 8px;
    padding: 4px;
}
QTreeWidget::item { padding: 4px; border-radius: 4px; }
QTreeWidget::item:selected { background-color: #7C3AED; color: white; }

QScrollBar:vertical { background: #0D0D12; width: 8px; border-radius: 4px; }
QScrollBar::handle:vertical { background: #2A2A3D; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #7C3AED; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: #0D0D12; height: 8px; border-radius: 4px; }
QScrollBar::handle:horizontal { background: #2A2A3D; border-radius: 4px; min-width: 30px; }
QScrollBar::handle:horizontal:hover { background: #7C3AED; }

QTabWidget::pane { border: 1px solid #1E1E2A; background: #0D0D12; border-radius: 8px; }
QTabBar::tab {
    background: #111118; color: #888898;
    padding: 8px 16px; border-top-left-radius: 8px; border-top-right-radius: 8px;
}
QTabBar::tab:selected { background: #1A1A28; color: #7C3AED; border-bottom: 2px solid #7C3AED; }
QTabBar::tab:hover { color: #CCCCDD; }

QProgressBar {
    background-color: #111118;
    border: 1px solid #1E1E2A;
    border-radius: 6px;
    height: 12px;
    text-align: center;
    color: #FFFFFF;
    font-size: 10px;
}
QProgressBar::chunk { background-color: #7C3AED; border-radius: 5px; }
"""


# ─── Sidebar Button ─────────────────────────────────────────────────────
class SidebarButton(QPushButton):
    def __init__(self, label: str, icon_text: str = "", parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(72, 68)
        self._label = label
        self._icon_text = icon_text
        self.setText(f"{icon_text}\n{label}")
        font = QFont("Segoe UI", 10)
        self.setFont(font)


# ─── Stat Card ───────────────────────────────────────────────────────────
def make_stat_card(title: str, value: str, color: str = "#7C3AED") -> QGroupBox:
    box = QGroupBox()
    box.setFixedHeight(90)
    lay = QVBoxLayout(box)
    lay.setContentsMargins(14, 14, 14, 10)
    lbl_title = QLabel(title)
    lbl_title.setStyleSheet(f"color: #888898; font-size: 11px; font-weight: normal; background: transparent; border: none;")
    lbl_val = QLabel(value)
    lbl_val.setStyleSheet(f"color: {color}; font-size: 22px; font-weight: bold; background: transparent; border: none;")
    lay.addWidget(lbl_title)
    lay.addWidget(lbl_val)
    return box


def section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #CCCCDD; padding: 6px 0; border: none; background: transparent;")
    return lbl


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class EmuSkinStudio(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("EmuSkin Studio")
        self.resize(1220, 780)

        self.installs: List[EmulatorInstall] = []
        self.selected_install: Optional[EmulatorInstall] = None
        self.theme_cfg = ThemeConfig()
        self.active_theme_dir = THEMES_ROOT / "cyber_dark"
        self.conf: Optional[BluestacksConf] = None
        self.adb: Optional[AdbManager] = None
        self.current_rcc: Optional[RccArchive] = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ──
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(78)
        sb_lay = QVBoxLayout(sidebar)
        sb_lay.setContentsMargins(3, 12, 3, 12)
        sb_lay.setSpacing(2)

        logo = QLabel("⬡")
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("font-size: 26px; color: #7C3AED; padding: 4px 0 12px 0; border: none; background: transparent;")
        sb_lay.addWidget(logo)

        self.nav_buttons: List[SidebarButton] = []
        nav_items = [
            ("Home", "🏠"),
            ("Perf", "⚡"),
            ("Display", "🎨"),
            ("Apps", "📦"),
            ("Theme", "✨"),
            ("RCC", "📁"),
            ("Inject", "💉"),
            ("About", "ℹ️"),
        ]
        for label, icon in nav_items:
            btn = SidebarButton(label, icon)
            btn.clicked.connect(lambda checked, b=btn: self._on_nav(b))
            sb_lay.addWidget(btn)
            self.nav_buttons.append(btn)

        sb_lay.addStretch()
        root.addWidget(sidebar)

        # ── Main Area ──
        main_area = QVBoxLayout()
        main_area.setContentsMargins(0, 0, 0, 0)
        main_area.setSpacing(0)

        # Header
        header = QWidget()
        header.setObjectName("headerBar")
        header.setFixedHeight(56)
        h_lay = QHBoxLayout(header)
        self.header_title = QLabel("Home")
        self.header_title.setObjectName("headerTitle")
        self.header_sub = QLabel("Dashboard & emulator status")
        self.header_sub.setObjectName("headerSub")
        h_lay.addWidget(self.header_title)
        h_lay.addWidget(self.header_sub)
        h_lay.addStretch()

        self.lbl_status = QLabel("● No Emulator Detected")
        self.lbl_status.setStyleSheet("color: #EF4444; font-size: 12px; padding-right: 12px; border: none; background: transparent;")
        h_lay.addWidget(self.lbl_status)
        main_area.addWidget(header)

        # Stacked pages
        self.pages = QStackedWidget()
        self.pages.addWidget(self._page_home())       # 0
        self.pages.addWidget(self._page_perf())        # 1
        self.pages.addWidget(self._page_display())     # 2
        self.pages.addWidget(self._page_apps())        # 3
        self.pages.addWidget(self._page_theme())       # 4
        self.pages.addWidget(self._page_rcc())         # 5
        self.pages.addWidget(self._page_inject())      # 6
        self.pages.addWidget(self._page_about())       # 7
        main_area.addWidget(self.pages, 1)
        root.addLayout(main_area, 1)

        # Activate first tab
        self.nav_buttons[0].setChecked(True)
        self._refresh_all()

    # ─── Navigation ──────────────────────────────────────────────────
    _PAGE_INFO = [
        ("Home", "Dashboard & emulator status"),
        ("Performance", "CPU, RAM, FPS, resolution tuning"),
        ("Display", "Resolution, DPI, and animation settings"),
        ("Apps", "Install, uninstall, and manage APKs via ADB"),
        ("Theme Editor", "QSS stylesheet and color palette"),
        ("RCC Inspector", "Inspect and extract Qt resource archives"),
        ("Runtime Inject", "Inject hook DLL into running emulator"),
        ("About", "EmuSkin Studio information"),
    ]

    def _on_nav(self, clicked_btn: SidebarButton) -> None:
        for b in self.nav_buttons:
            b.setChecked(b is clicked_btn)
        idx = self.nav_buttons.index(clicked_btn)
        self.pages.setCurrentIndex(idx)
        title, sub = self._PAGE_INFO[idx]
        self.header_title.setText(title)
        self.header_sub.setText(sub)

    # ─── Refresh ─────────────────────────────────────────────────────
    def _refresh_all(self) -> None:
        self.installs = detect_emulators()
        inst = self.installs[0] if self.installs else None
        self.selected_install = inst

        if inst:
            self.lbl_status.setText(f"● {inst.name} ({inst.qt_version})")
            self.lbl_status.setStyleSheet("color: #22C55E; font-size: 12px; padding-right: 12px; border: none; background: transparent;")
            self._populate_home(inst)
            conf_path = BluestacksConf.find_conf(inst.data_dir or inst.install_dir)
            if conf_path:
                self.conf = BluestacksConf(conf_path)
                self._populate_perf()
            self.adb = AdbManager(AdbManager.find_adb(inst.install_dir))
        else:
            self.lbl_status.setText("● No Emulator Detected")
            self.lbl_status.setStyleSheet("color: #EF4444; font-size: 12px; padding-right: 12px; border: none; background: transparent;")

        self._refresh_procs()

    # ─────────────────────────────────────────────────────────────────
    # PAGE 0: HOME / DASHBOARD
    # ─────────────────────────────────────────────────────────────────
    def _page_home(self) -> QWidget:
        page = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(16)

        # Stat cards row
        self.stats_row = QHBoxLayout()
        self.stat_emulator = make_stat_card("Emulator", "Not Detected", "#EF4444")
        self.stat_qt = make_stat_card("Qt Version", "—")
        self.stat_instances = make_stat_card("Instances", "—")
        self.stat_running = make_stat_card("Running", "0", "#22C55E")
        for w in [self.stat_emulator, self.stat_qt, self.stat_instances, self.stat_running]:
            self.stats_row.addWidget(w)
        lay.addLayout(self.stats_row)

        # Quick Actions
        lay.addWidget(section_label("Quick Actions"))
        actions_grid = QGridLayout()
        self.btn_scan = QPushButton("🔍  Scan Emulators")
        self.btn_scan.clicked.connect(self._refresh_all)
        self.btn_browse = QPushButton("📂  Browse Custom Folder")
        self.btn_browse.clicked.connect(self._browse_custom)
        self.btn_inject_quick = QPushButton("💉  Quick Inject Theme")
        self.btn_inject_quick.setProperty("accent", True)
        self.btn_inject_quick.clicked.connect(self._quick_inject)
        self.btn_restore_quick = QPushButton("♻️  Restore All Backups")
        self.btn_restore_quick.setProperty("danger", True)
        self.btn_restore_quick.clicked.connect(self._quick_restore)
        actions_grid.addWidget(self.btn_scan, 0, 0)
        actions_grid.addWidget(self.btn_browse, 0, 1)
        actions_grid.addWidget(self.btn_inject_quick, 0, 2)
        actions_grid.addWidget(self.btn_restore_quick, 0, 3)
        lay.addLayout(actions_grid)

        # Detected emulators list
        lay.addWidget(section_label("Detected Installations"))
        self.home_install_list = QListWidget()
        self.home_install_list.setMaximumHeight(150)
        self.home_install_list.currentRowChanged.connect(self._on_home_install_changed)
        lay.addWidget(self.home_install_list)

        # Details text
        self.home_details = QTextBrowser()
        self.home_details.setMaximumHeight(200)
        self.home_details.setPlaceholderText("Select an emulator above to see details...")
        lay.addWidget(self.home_details)

        lay.addStretch()
        scroll.setWidget(content)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return page

    def _populate_home(self, inst: EmulatorInstall) -> None:
        self.stat_emulator.findChildren(QLabel)[1].setText(inst.name)
        self.stat_emulator.findChildren(QLabel)[1].setStyleSheet("color: #22C55E; font-size: 22px; font-weight: bold; background: transparent; border: none;")
        self.stat_qt.findChildren(QLabel)[1].setText(inst.qt_version)
        self.home_install_list.clear()
        for i in self.installs:
            self.home_install_list.addItem(f"{i.name}  —  {i.install_dir}")
        if self.installs:
            self.home_install_list.setCurrentRow(0)

        conf_path = BluestacksConf.find_conf(inst.data_dir or inst.install_dir)
        if conf_path:
            c = BluestacksConf(conf_path)
            names = c.list_instances()
            self.stat_instances.findChildren(QLabel)[1].setText(str(len(names)))
        procs = find_running_emulators()
        self.stat_running.findChildren(QLabel)[1].setText(str(len(procs)))

    def _on_home_install_changed(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.installs):
            return
        inst = self.installs[idx]
        self.selected_install = inst
        html = (
            f"<b>Name:</b> {inst.name}<br>"
            f"<b>Variant:</b> {inst.variant}<br>"
            f"<b>Version:</b> {inst.version}<br>"
            f"<b>Qt:</b> {inst.qt_version}<br>"
            f"<b>Path:</b> {inst.install_dir}<br>"
            f"<b>Data:</b> {inst.data_dir or 'N/A'}<br><br>"
            f"<b>Executables:</b> {', '.join(e.name for e in inst.executables[:10]) or 'None found'}<br>"
            f"<b>Qt DLLs:</b> {len(inst.qt_dlls)}<br>"
            f"<b>RCC Archives:</b> {len(inst.rcc_files)}<br>"
            f"<b>QML Files:</b> {len(inst.qml_files)}"
        )
        self.home_details.setHtml(html)

    def _browse_custom(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Emulator Install Folder")
        if not folder:
            return
        info = inspect_directory(Path(folder), name="Custom Emulator", variant="custom")
        if info:
            self.installs.append(info)
            self.home_install_list.addItem(f"{info.name}  —  {info.install_dir}")
            self.home_install_list.setCurrentRow(len(self.installs) - 1)

    def _quick_inject(self) -> None:
        self.pages.setCurrentIndex(6)
        self.nav_buttons[6].setChecked(True)
        for b in self.nav_buttons:
            if b is not self.nav_buttons[6]:
                b.setChecked(False)
        self.header_title.setText("Runtime Inject")
        self.header_sub.setText("Inject hook DLL into running emulator")

    def _quick_restore(self) -> None:
        if not self.selected_install:
            QMessageBox.warning(self, "No Target", "No emulator detected.")
            return
        patcher = StaticPatcher(self.selected_install.install_dir)
        n = patcher.restore_all()
        QMessageBox.information(self, "Restored", f"Restored {n} original file(s).")

    # ─────────────────────────────────────────────────────────────────
    # PAGE 1: PERFORMANCE
    # ─────────────────────────────────────────────────────────────────
    def _page_perf(self) -> QWidget:
        page = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        lay.addWidget(section_label("Instance"))
        self.perf_instance_combo = QComboBox()
        self.perf_instance_combo.currentTextChanged.connect(self._on_perf_instance_changed)
        lay.addWidget(self.perf_instance_combo)

        # CPU & RAM
        hw_box = QGroupBox("Hardware Allocation")
        hw_form = QFormLayout(hw_box)
        self.sp_cpus = QSpinBox()
        self.sp_cpus.setRange(1, 16)
        self.sp_cpus.setValue(4)
        self.sp_ram = QSpinBox()
        self.sp_ram.setRange(512, 32768)
        self.sp_ram.setSingleStep(512)
        self.sp_ram.setSuffix(" MB")
        self.sp_ram.setValue(4096)
        hw_form.addRow("CPU Cores:", self.sp_cpus)
        hw_form.addRow("RAM:", self.sp_ram)
        lay.addWidget(hw_box)

        # FPS & Rendering
        gfx_box = QGroupBox("Graphics & FPS")
        gfx_form = QFormLayout(gfx_box)
        self.sp_fps = QSpinBox()
        self.sp_fps.setRange(15, 240)
        self.sp_fps.setValue(60)
        self.sp_fps.setSuffix(" FPS")
        self.chk_highfps = QCheckBox("Enable High FPS (unlock >60)")
        self.chk_highfps.setChecked(True)
        self.chk_vsync = QCheckBox("V-Sync")
        gfx_form.addRow("Target FPS:", self.sp_fps)
        gfx_form.addRow("", self.chk_highfps)
        gfx_form.addRow("", self.chk_vsync)
        lay.addWidget(gfx_box)

        # Root & ADB
        dev_box = QGroupBox("Developer Options")
        dev_form = QFormLayout(dev_box)
        self.chk_adb = QCheckBox("Enable ADB Access")
        self.chk_adb.setChecked(True)
        self.chk_root = QCheckBox("Enable Root Access")
        dev_form.addRow("", self.chk_adb)
        dev_form.addRow("", self.chk_root)
        lay.addWidget(dev_box)

        btn_save_perf = QPushButton("💾  Save Performance Settings")
        btn_save_perf.setProperty("accent", True)
        btn_save_perf.clicked.connect(self._save_perf)
        lay.addWidget(btn_save_perf)
        lay.addStretch()

        scroll.setWidget(content)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return page

    def _populate_perf(self) -> None:
        if not self.conf:
            return
        names = self.conf.list_instances()
        self.perf_instance_combo.clear()
        self.perf_instance_combo.addItems(names)

    def _on_perf_instance_changed(self, name: str) -> None:
        if not self.conf or not name:
            return
        s = self.conf.read_instance(name)
        self.sp_cpus.setValue(s.cpus)
        self.sp_ram.setValue(s.ram_mb)
        self.sp_fps.setValue(s.fps)
        self.chk_highfps.setChecked(s.high_fps)
        self.chk_vsync.setChecked(s.vsync)
        self.chk_adb.setChecked(s.enable_adb)
        self.chk_root.setChecked(s.enable_root)
        # Update display tab too
        self.sp_width.setValue(s.width)
        self.sp_height.setValue(s.height)
        self.sp_dpi.setValue(s.dpi)

    def _save_perf(self) -> None:
        if not self.conf:
            QMessageBox.warning(self, "No Config", "No bluestacks.conf found.")
            return
        name = self.perf_instance_combo.currentText()
        s = InstanceSettings(
            instance_name=name,
            cpus=self.sp_cpus.value(),
            ram_mb=self.sp_ram.value(),
            fps=self.sp_fps.value(),
            high_fps=self.chk_highfps.isChecked(),
            vsync=self.chk_vsync.isChecked(),
            width=self.sp_width.value(),
            height=self.sp_height.value(),
            dpi=self.sp_dpi.value(),
            enable_adb=self.chk_adb.isChecked(),
            enable_root=self.chk_root.isChecked(),
        )
        self.conf.write_instance(s)
        bak = self.conf.save()
        QMessageBox.information(self, "Saved", f"Settings saved to {self.conf.conf_path}\nBackup: {bak}")

    # ─────────────────────────────────────────────────────────────────
    # PAGE 2: DISPLAY
    # ─────────────────────────────────────────────────────────────────
    def _page_display(self) -> QWidget:
        page = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        # Resolution
        res_box = QGroupBox("Resolution & DPI")
        res_form = QFormLayout(res_box)
        self.sp_width = QSpinBox()
        self.sp_width.setRange(320, 3840)
        self.sp_width.setValue(1920)
        self.sp_width.setSuffix(" px")
        self.sp_height = QSpinBox()
        self.sp_height.setRange(320, 2160)
        self.sp_height.setValue(1080)
        self.sp_height.setSuffix(" px")
        self.sp_dpi = QSpinBox()
        self.sp_dpi.setRange(120, 640)
        self.sp_dpi.setValue(240)
        self.sp_dpi.setSuffix(" DPI")
        self.combo_presets = QComboBox()
        self.combo_presets.addItems([
            "Custom",
            "Phone HD (720×1280 @ 240)",
            "Phone FHD (1080×1920 @ 320)",
            "Tablet (1920×1080 @ 240)",
            "PC (2560×1440 @ 320)",
        ])
        self.combo_presets.currentTextChanged.connect(self._on_res_preset)
        res_form.addRow("Preset:", self.combo_presets)
        res_form.addRow("Width:", self.sp_width)
        res_form.addRow("Height:", self.sp_height)
        res_form.addRow("DPI:", self.sp_dpi)
        lay.addWidget(res_box)

        # Animations via ADB
        anim_box = QGroupBox("Android Animations (via ADB)")
        anim_lay = QVBoxLayout(anim_box)
        anim_row = QHBoxLayout()
        btn_anim_off = QPushButton("🚀 Disable All Animations")
        btn_anim_off.clicked.connect(lambda: self._set_animations(0.0))
        btn_anim_half = QPushButton("½× Animations")
        btn_anim_half.clicked.connect(lambda: self._set_animations(0.5))
        btn_anim_on = QPushButton("1× Default")
        btn_anim_on.clicked.connect(lambda: self._set_animations(1.0))
        anim_row.addWidget(btn_anim_off)
        anim_row.addWidget(btn_anim_half)
        anim_row.addWidget(btn_anim_on)
        anim_lay.addLayout(anim_row)
        lay.addWidget(anim_box)

        # Wallpaper
        wp_box = QGroupBox("Android Wallpaper (push via ADB)")
        wp_lay = QHBoxLayout(wp_box)
        btn_wp = QPushButton("📷  Push Wallpaper Image...")
        btn_wp.clicked.connect(self._push_wallpaper)
        wp_lay.addWidget(btn_wp)
        wp_lay.addStretch()
        lay.addWidget(wp_box)

        btn_save_disp = QPushButton("💾  Save Display Settings")
        btn_save_disp.setProperty("accent", True)
        btn_save_disp.clicked.connect(self._save_perf)
        lay.addWidget(btn_save_disp)
        lay.addStretch()

        scroll.setWidget(content)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return page

    def _on_res_preset(self, text: str) -> None:
        presets = {
            "Phone HD (720×1280 @ 240)": (720, 1280, 240),
            "Phone FHD (1080×1920 @ 320)": (1080, 1920, 320),
            "Tablet (1920×1080 @ 240)": (1920, 1080, 240),
            "PC (2560×1440 @ 320)": (2560, 1440, 320),
        }
        if text in presets:
            w, h, d = presets[text]
            self.sp_width.setValue(w)
            self.sp_height.setValue(h)
            self.sp_dpi.setValue(d)

    def _set_animations(self, scale: float) -> None:
        if not self.adb:
            QMessageBox.warning(self, "No ADB", "ADB not available. Select an emulator first.")
            return
        ok, out = self.adb.set_animation_scale(scale)
        QMessageBox.information(self, "Animations", out)

    def _push_wallpaper(self) -> None:
        if not self.adb:
            QMessageBox.warning(self, "No ADB", "ADB not available.")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select Wallpaper Image", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if not path:
            return
        ok, out = self.adb.push_wallpaper(Path(path))
        QMessageBox.information(self, "Wallpaper", out)

    # ─────────────────────────────────────────────────────────────────
    # PAGE 3: APPS
    # ─────────────────────────────────────────────────────────────────
    def _page_apps(self) -> QWidget:
        page = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        # Install APK
        inst_box = QGroupBox("Install APK")
        inst_lay = QHBoxLayout(inst_box)
        btn_install_apk = QPushButton("📲  Install APK File...")
        btn_install_apk.clicked.connect(self._install_apk)
        inst_lay.addWidget(btn_install_apk)
        inst_lay.addStretch()
        lay.addWidget(inst_box)

        # Package Manager
        lay.addWidget(section_label("Installed Packages (3rd-party)"))
        bar = QHBoxLayout()
        btn_refresh_pkgs = QPushButton("🔄 Refresh")
        btn_refresh_pkgs.clicked.connect(self._refresh_packages)
        btn_uninstall = QPushButton("🗑️ Uninstall Selected")
        btn_uninstall.setProperty("danger", True)
        btn_uninstall.clicked.connect(self._uninstall_selected)
        btn_disable = QPushButton("🚫 Disable Selected")
        btn_disable.clicked.connect(self._disable_selected)
        bar.addWidget(btn_refresh_pkgs)
        bar.addWidget(btn_uninstall)
        bar.addWidget(btn_disable)
        bar.addStretch()
        lay.addLayout(bar)

        self.pkg_list = QListWidget()
        self.pkg_list.setSelectionMode(QListWidget.ExtendedSelection)
        lay.addWidget(self.pkg_list)

        # ADB Shell
        lay.addWidget(section_label("ADB Shell Command"))
        shell_row = QHBoxLayout()
        self.adb_cmd_input = QLineEdit()
        self.adb_cmd_input.setPlaceholderText("e.g.  pm list packages -s   or   getprop ro.build.version.sdk")
        btn_adb_run = QPushButton("▶ Run")
        btn_adb_run.setProperty("accent", True)
        btn_adb_run.clicked.connect(self._run_adb_shell)
        shell_row.addWidget(self.adb_cmd_input, 1)
        shell_row.addWidget(btn_adb_run)
        lay.addLayout(shell_row)

        self.adb_output = QPlainTextEdit()
        self.adb_output.setReadOnly(True)
        self.adb_output.setMaximumHeight(200)
        self.adb_output.setPlaceholderText("ADB output will appear here...")
        lay.addWidget(self.adb_output)

        lay.addStretch()
        scroll.setWidget(content)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return page

    def _install_apk(self) -> None:
        if not self.adb:
            QMessageBox.warning(self, "No ADB", "ADB not available. Select an emulator first.")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select APK File", "", "APK (*.apk)")
        if not path:
            return
        ok, out = self.adb.install_apk(Path(path))
        QMessageBox.information(self, "Install APK", out)
        if ok:
            self._refresh_packages()

    def _refresh_packages(self) -> None:
        if not self.adb:
            QMessageBox.warning(self, "No ADB", "ADB not available.")
            return
        ok, pkgs = self.adb.list_packages(third_party_only=True)
        self.pkg_list.clear()
        for p in pkgs:
            self.pkg_list.addItem(p)

    def _uninstall_selected(self) -> None:
        if not self.adb:
            return
        items = self.pkg_list.selectedItems()
        if not items:
            return
        for item in items:
            ok, out = self.adb.uninstall_package(item.text())
            self.adb_output.appendPlainText(f"Uninstall {item.text()}: {'OK' if ok else out}")
        self._refresh_packages()

    def _disable_selected(self) -> None:
        if not self.adb:
            return
        items = self.pkg_list.selectedItems()
        for item in items:
            ok, out = self.adb.disable_package(item.text())
            self.adb_output.appendPlainText(f"Disable {item.text()}: {'OK' if ok else out}")

    def _run_adb_shell(self) -> None:
        if not self.adb:
            QMessageBox.warning(self, "No ADB", "ADB not available.")
            return
        cmd = self.adb_cmd_input.text().strip()
        if not cmd:
            return
        self.adb.connect()
        args = ["-s", self.adb.target, "shell"] + cmd.split()
        ok, out = self.adb._run(args, timeout=15)
        self.adb_output.setPlainText(out)

    # ─────────────────────────────────────────────────────────────────
    # PAGE 4: THEME EDITOR
    # ─────────────────────────────────────────────────────────────────
    def _page_theme(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # Left panel: palette controls
        left = QWidget()
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.NoFrame)
        left_inner = QWidget()
        form = QVBoxLayout(left_inner)
        form.setSpacing(10)

        # Theme preset selector
        form.addWidget(section_label("Theme Preset"))
        self.theme_preset_combo = QComboBox()
        self._scan_theme_presets()
        self.theme_preset_combo.currentTextChanged.connect(self._on_theme_preset)
        form.addWidget(self.theme_preset_combo)

        cfg = self._load_theme_from_dir(self.active_theme_dir)
        self.theme_cfg = cfg

        form.addWidget(section_label("Window"))
        frm = QFormLayout()
        self.ed_title = QLineEdit(cfg.window_title)
        self.chk_dark_title = QCheckBox("Dark Titlebar (DWM)")
        self.chk_dark_title.setChecked(cfg.dark_titlebar)
        self.sp_radius = QSpinBox()
        self.sp_radius.setRange(0, 24)
        self.sp_radius.setValue(cfg.palette.border_radius)
        frm.addRow("Title:", self.ed_title)
        frm.addRow("", self.chk_dark_title)
        frm.addRow("Radius:", self.sp_radius)
        form.addLayout(frm)

        form.addWidget(section_label("Color Palette"))
        self.color_fields: Dict[str, QLineEdit] = {}
        color_form = QFormLayout()
        for key, label in [
            ("window_bg", "Window BG"),
            ("panel_bg", "Panel BG"),
            ("surface_bg", "Surface"),
            ("accent", "Accent"),
            ("accent_hover", "Accent Hover"),
            ("text_primary", "Text"),
            ("text_muted", "Muted Text"),
            ("border", "Border"),
        ]:
            row = QHBoxLayout()
            ed = QLineEdit(getattr(cfg.palette, key))
            btn = QPushButton("●")
            btn.setFixedSize(28, 28)
            btn.setStyleSheet(f"background-color: {getattr(cfg.palette, key)}; border-radius: 14px; border: 2px solid #2A2A3D;")
            btn.clicked.connect(lambda _, e=ed, b=btn: self._pick_color(e, b))
            row.addWidget(ed)
            row.addWidget(btn)
            self.color_fields[key] = ed
            color_form.addRow(label + ":", row)
        form.addLayout(color_form)

        btn_gen = QPushButton("🎨  Generate QSS from Palette")
        btn_gen.setProperty("accent", True)
        btn_gen.clicked.connect(self._regenerate_qss)
        btn_save = QPushButton("💾  Save Theme & Hot-Reload")
        btn_save.clicked.connect(self._save_active_theme)
        form.addWidget(btn_gen)
        form.addWidget(btn_save)
        form.addStretch()

        left_scroll.setWidget(left_inner)

        # Right panel: QSS editor
        right = QWidget()
        r_lay = QVBoxLayout(right)
        r_lay.setContentsMargins(0, 0, 0, 0)
        r_lay.addWidget(section_label("QSS Stylesheet Editor"))
        self.qss_editor = QPlainTextEdit()
        qss_file = self.active_theme_dir / "style.qss"
        if qss_file.exists():
            self.qss_editor.setPlainText(qss_file.read_text(encoding="utf-8"))
        else:
            self.qss_editor.setPlainText(generate_qss(self.theme_cfg))
        r_lay.addWidget(self.qss_editor)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_scroll)
        splitter.addWidget(right)
        splitter.setSizes([360, 700])
        layout.addWidget(splitter)
        return page

    def _scan_theme_presets(self) -> None:
        self.theme_preset_combo.clear()
        if THEMES_ROOT.exists():
            for d in sorted(THEMES_ROOT.iterdir()):
                if d.is_dir() and (d / "theme.json").exists():
                    self.theme_preset_combo.addItem(d.name)

    def _on_theme_preset(self, name: str) -> None:
        d = THEMES_ROOT / name
        if d.exists():
            self.active_theme_dir = d
            cfg = self._load_theme_from_dir(d)
            self.theme_cfg = cfg
            self.ed_title.setText(cfg.window_title)
            self.chk_dark_title.setChecked(cfg.dark_titlebar)
            self.sp_radius.setValue(cfg.palette.border_radius)
            for key, ed in self.color_fields.items():
                ed.setText(getattr(cfg.palette, key))
            qss_file = d / "style.qss"
            if qss_file.exists():
                self.qss_editor.setPlainText(qss_file.read_text(encoding="utf-8"))

    def _load_theme_from_dir(self, d: Path) -> ThemeConfig:
        json_path = d / "theme.json"
        if json_path.exists():
            try:
                return ThemeConfig.from_json(json_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return ThemeConfig()

    def _pick_color(self, target_edit: QLineEdit, btn: QPushButton) -> None:
        col = QColorDialog.getColor(QColor(target_edit.text()), self)
        if col.isValid():
            target_edit.setText(col.name())
            btn.setStyleSheet(f"background-color: {col.name()}; border-radius: 14px; border: 2px solid #2A2A3D;")

    def _sync_cfg(self) -> None:
        self.theme_cfg.window_title = self.ed_title.text()
        self.theme_cfg.dark_titlebar = self.chk_dark_title.isChecked()
        self.theme_cfg.palette.border_radius = self.sp_radius.value()
        for key, ed in self.color_fields.items():
            setattr(self.theme_cfg.palette, key, ed.text().strip())

    def _regenerate_qss(self) -> None:
        self._sync_cfg()
        self.qss_editor.setPlainText(generate_qss(self.theme_cfg))

    def _save_active_theme(self) -> None:
        self._sync_cfg()
        self.active_theme_dir.mkdir(parents=True, exist_ok=True)
        (self.active_theme_dir / "theme.json").write_text(self.theme_cfg.to_json(), encoding="utf-8")
        (self.active_theme_dir / "style.qss").write_text(self.qss_editor.toPlainText(), encoding="utf-8")
        QMessageBox.information(self, "Saved", f"Theme saved to {self.active_theme_dir}")

    # ─────────────────────────────────────────────────────────────────
    # PAGE 5: RCC INSPECTOR
    # ─────────────────────────────────────────────────────────────────
    def _page_rcc(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(12)

        bar = QHBoxLayout()
        btn_open = QPushButton("📂  Open .rcc File...")
        btn_open.clicked.connect(self._open_rcc)
        btn_extract = QPushButton("📤  Extract All...")
        btn_extract.clicked.connect(self._extract_rcc)
        btn_replace = QPushButton("🔀  Queue File Replacement...")
        btn_replace.clicked.connect(self._queue_override)
        btn_apply = QPushButton("✅  Apply Static Overrides")
        btn_apply.setProperty("accent", True)
        btn_apply.clicked.connect(self._apply_overrides)
        for b in [btn_open, btn_extract, btn_replace, btn_apply]:
            bar.addWidget(b)
        bar.addStretch()
        lay.addLayout(bar)

        self.rcc_tree = QTreeWidget()
        self.rcc_tree.setHeaderLabels(["Path", "Type", "Size", "Compressed"])
        lay.addWidget(self.rcc_tree)

        self.override_map: Dict[Path, Path] = {}
        self.rcc_status = QLabel("Queued overrides: 0")
        self.rcc_status.setStyleSheet("color: #888898; border: none; background: transparent;")
        lay.addWidget(self.rcc_status)
        return page

    def _open_rcc(self) -> None:
        start = str(self.selected_install.install_dir) if self.selected_install else ""
        path, _ = QFileDialog.getOpenFileName(self, "Open .rcc", start, "Qt Resource (*.rcc)")
        if not path:
            return
        try:
            arc = RccArchive(Path(path))
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))
            return
        self.current_rcc = arc
        self.rcc_tree.clear()
        for e in arc.entries:
            self.rcc_tree.addTopLevelItem(QTreeWidgetItem([
                e.path, "DIR" if e.is_dir else "FILE", str(e.size), "Yes" if e.compressed else "No",
            ]))

    def _extract_rcc(self) -> None:
        if not self.current_rcc:
            QMessageBox.warning(self, "No RCC", "Open a .rcc file first.")
            return
        out = QFileDialog.getExistingDirectory(self, "Extract To")
        if out:
            n = self.current_rcc.extract_all(Path(out))
            QMessageBox.information(self, "Done", f"Extracted {n} files.")

    def _queue_override(self) -> None:
        if not self.selected_install:
            QMessageBox.warning(self, "No Target", "Select an emulator in Home tab first.")
            return
        src, _ = QFileDialog.getOpenFileName(self, "Replacement File")
        if not src:
            return
        dest, _ = QFileDialog.getSaveFileName(self, "Target in Emulator Dir", str(self.selected_install.install_dir))
        if not dest:
            return
        try:
            rel = Path(dest).resolve().relative_to(self.selected_install.install_dir.resolve())
        except ValueError:
            QMessageBox.warning(self, "Invalid", "Target must be inside emulator directory.")
            return
        self.override_map[rel] = Path(src)
        self.rcc_status.setText(f"Queued overrides: {len(self.override_map)}")

    def _apply_overrides(self) -> None:
        if not self.selected_install or not self.override_map:
            QMessageBox.warning(self, "Nothing", "Queue overrides first.")
            return
        patcher = StaticPatcher(self.selected_install.install_dir)
        applied = patcher.apply_overrides(self.override_map)
        QMessageBox.information(self, "Applied", f"Patched {len(applied)} file(s). Backups in .emuskin_backup.")

    # ─────────────────────────────────────────────────────────────────
    # PAGE 6: RUNTIME INJECT
    # ─────────────────────────────────────────────────────────────────
    def _page_inject(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        lay.addWidget(section_label("Running Emulator Processes"))
        bar = QHBoxLayout()
        btn_refresh = QPushButton("🔄  Refresh Processes")
        btn_refresh.clicked.connect(self._refresh_procs)
        btn_inject = QPushButton("💉  Inject bs_ui_hook.dll")
        btn_inject.setProperty("accent", True)
        btn_inject.clicked.connect(self._do_inject)
        btn_dump = QPushButton("📄  Load ui_dump.json")
        btn_dump.clicked.connect(self._load_dump)
        bar.addWidget(btn_refresh)
        bar.addWidget(btn_inject)
        bar.addWidget(btn_dump)
        bar.addStretch()
        lay.addLayout(bar)

        self.proc_list = QListWidget()
        lay.addWidget(self.proc_list)

        lay.addWidget(section_label("UI Dump / Diagnostics"))
        self.dump_text = QPlainTextEdit()
        self.dump_text.setReadOnly(True)
        self.dump_text.setPlaceholderText("Inject hook first, then click 'Load ui_dump.json' to see the widget tree...")
        lay.addWidget(self.dump_text)
        return page

    def _refresh_procs(self) -> None:
        self.proc_list.clear()
        procs = find_running_emulators()
        for p in procs:
            self.proc_list.addItem(f"{p.name}  (PID {p.pid})  —  {p.exe_path}")
        if not procs:
            self.proc_list.addItem("No running emulator processes. Launch MSI 5 / BlueStacks 5 first.")

    def _do_inject(self) -> None:
        item = self.proc_list.currentItem()
        if not item or "PID " not in item.text():
            QMessageBox.warning(self, "No Process", "Select a running process first.")
            return
        pid = int(item.text().split("PID ")[1].split(")")[0])
        bins = locate_native_binaries(PROJECT_ROOT)
        if not bins["dll"] or not bins["injector"]:
            QMessageBox.critical(self, "Not Built", "bs_ui_hook.dll or emuskin_injector.exe not found.\nBuild with CMake (see README).")
            return
        self._save_active_theme()
        ok, out = inject_into_pid(bins["injector"], bins["dll"], pid, self.active_theme_dir)
        if ok:
            QMessageBox.information(self, "Injected", f"Hook injected into PID {pid}.\n{out}")
        else:
            QMessageBox.critical(self, "Failed", out)

    def _load_dump(self) -> None:
        dump = load_ui_dump(self.active_theme_dir)
        if not dump:
            QMessageBox.information(self, "No Dump", "No ui_dump.json found. Inject the hook first.")
            return
        self.dump_text.setPlainText(json.dumps(dump, indent=2))

    # ─────────────────────────────────────────────────────────────────
    # PAGE 7: ABOUT
    # ─────────────────────────────────────────────────────────────────
    def _page_about(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.setSpacing(16)
        lay.setAlignment(Qt.AlignTop)

        title = QLabel("EmuSkin Studio")
        title.setStyleSheet("font-size: 32px; font-weight: bold; color: #7C3AED; border: none; background: transparent;")
        sub = QLabel("A-to-Z MSI App Player 5 & BlueStacks 5 Manager & UI Modder")
        sub.setStyleSheet("font-size: 14px; color: #888898; border: none; background: transparent;")
        ver = QLabel("Version 1.1.0")
        ver.setStyleSheet("font-size: 13px; color: #CCCCDD; border: none; background: transparent;")

        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addWidget(ver)
        lay.addSpacing(20)

        features = QLabel(
            "✦  Auto-detect MSI App Player 5 & BlueStacks 5 installations\n"
            "✦  Tune CPU, RAM, FPS, Resolution, DPI per instance\n"
            "✦  Install/Uninstall/Disable APKs & manage packages via ADB\n"
            "✦  Disable Android animations for snappier performance\n"
            "✦  Push custom wallpaper to emulator via ADB\n"
            "✦  Visual color-palette → QSS theme generator with hot-reload\n"
            "✦  Inspect & extract Qt .rcc resource archives\n"
            "✦  Static file patching with safe 1-click backup & restore\n"
            "✦  Runtime C++ Qt hook injection (live QSS, .rcc override, DWM styling)\n"
            "✦  ADB shell command runner\n"
            "✦  Root access toggle & developer options"
        )
        features.setStyleSheet("font-size: 13px; color: #CCCCDD; line-height: 1.6; border: none; background: transparent;")
        lay.addWidget(features)

        gh = QLabel('<a href="https://github.com/NovaXis-YT/emuskin-studio" style="color: #7C3AED;">GitHub — NovaXis-YT/emuskin-studio</a>')
        gh.setOpenExternalLinks(True)
        gh.setStyleSheet("border: none; background: transparent;")
        lay.addWidget(gh)
        lay.addStretch()
        return page


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_QSS)
    win = EmuSkinStudio()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
