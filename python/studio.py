"""EmuSkin Studio v1.2 — Premium UI with glassmorphic dark theme."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QSize, QRect, QRectF, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import (
    QIcon, QFont, QFontDatabase, QColor, QPalette, QPixmap, QPainter,
    QBrush, QPen, QLinearGradient, QRadialGradient, QPainterPath,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QComboBox, QFileDialog,
    QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QScrollArea, QSlider, QSpinBox, QSplitter,
    QStackedWidget, QTabWidget, QTextBrowser, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget, QFrame, QSizePolicy, QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
)

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    PROJECT_ROOT = Path(sys._MEIPASS)
    THEMES_ROOT = Path(sys.executable).resolve().parent / "themes"
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    THEMES_ROOT = PROJECT_ROOT / "themes"

sys.path.insert(0, str(PROJECT_ROOT / "python"))

from core.detector import EmulatorInstall, detect_emulators, inspect_directory
from core.injector_bridge import find_running_emulators, inject_into_pid, load_ui_dump, locate_native_binaries
from core.rcc_parser import RccArchive
from core.theme_engine import StaticPatcher, ThemeConfig, ThemePalette, generate_qss
from core.conf_manager import BluestacksConf, InstanceSettings
from core.adb_manager import AdbManager

# ═══════════════════════════════════════════════════════════════════════
# COLORS
# ═══════════════════════════════════════════════════════════════════════
C_BG_DEEP       = "#06060C"
C_BG_MAIN       = "#0B0B14"
C_BG_CARD       = "#10101C"
C_BG_CARD_HOVER = "#151524"
C_BG_INPUT      = "#0D0D18"
C_SIDEBAR       = "#09090F"
C_BORDER        = "#1A1A30"
C_BORDER_GLOW   = "#7C3AED40"
C_ACCENT        = "#7C3AED"
C_ACCENT_LIGHT  = "#A78BFA"
C_ACCENT_GLOW   = "#7C3AED"
C_GREEN         = "#10B981"
C_RED           = "#EF4444"
C_ORANGE        = "#F59E0B"
C_CYAN          = "#06B6D4"
C_TEXT          = "#E8E8F0"
C_TEXT_DIM      = "#6B6B8D"
C_TEXT_MUTED    = "#44445A"


# ═══════════════════════════════════════════════════════════════════════
# GLOBAL QSS — polished glassmorphic dark theme
# ═══════════════════════════════════════════════════════════════════════
APP_QSS = f"""
* {{
    font-family: "Segoe UI Variable", "Segoe UI", "SF Pro Display", "Inter", sans-serif;
    outline: none;
}}

QWidget {{
    background-color: {C_BG_MAIN};
    color: {C_TEXT};
    font-size: 13px;
}}

QMainWindow {{
    background-color: {C_BG_DEEP};
}}

/* ─── Sidebar ─── */
#sidebar {{
    background-color: {C_SIDEBAR};
    border-right: 1px solid {C_BORDER};
}}

#sidebarLogo {{
    color: {C_ACCENT};
    font-size: 20px;
    font-weight: 900;
    letter-spacing: 2px;
    padding: 0;
    background: transparent;
    border: none;
}}

#sidebar QPushButton {{
    background: transparent;
    color: {C_TEXT_DIM};
    border: none;
    border-radius: 12px;
    padding: 10px 4px;
    font-size: 10px;
    font-weight: 600;
    text-align: center;
    margin: 2px 6px;
}}
#sidebar QPushButton:hover {{
    background-color: #15152A;
    color: {C_TEXT};
}}
#sidebar QPushButton:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {C_ACCENT}, stop:1 #9333EA);
    color: #FFFFFF;
}}

/* ─── Header ─── */
#headerBar {{
    background-color: {C_BG_DEEP};
    border-bottom: 1px solid {C_BORDER};
}}
#headerIcon {{
    color: {C_ACCENT};
    font-size: 22px;
    background: transparent;
    border: none;
}}
#headerTitle {{
    font-size: 20px;
    font-weight: 700;
    color: #FFFFFF;
    background: transparent;
    border: none;
    letter-spacing: 0.5px;
}}
#headerSub {{
    font-size: 12px;
    color: {C_TEXT_DIM};
    background: transparent;
    border: none;
}}
#statusDot {{
    font-size: 12px;
    padding: 5px 14px;
    border-radius: 14px;
    font-weight: 600;
    border: none;
}}

/* ─── Cards ─── */
QGroupBox {{
    background-color: {C_BG_CARD};
    border: 1px solid {C_BORDER};
    border-radius: 14px;
    padding: 20px 16px 16px 16px;
    margin-top: 10px;
    font-weight: 700;
    font-size: 12px;
    color: {C_TEXT_DIM};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 4px 14px;
    color: {C_TEXT_DIM};
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
}}

/* ─── Buttons ─── */
QPushButton {{
    background-color: {C_BG_CARD};
    color: {C_TEXT};
    border: 1px solid {C_BORDER};
    border-radius: 10px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 12px;
}}
QPushButton:hover {{
    background-color: {C_BG_CARD_HOVER};
    border-color: {C_ACCENT}80;
    color: #FFFFFF;
}}
QPushButton:pressed {{
    background-color: {C_ACCENT}30;
    border-color: {C_ACCENT};
}}
QPushButton:disabled {{
    background-color: {C_BG_DEEP};
    color: {C_TEXT_MUTED};
    border-color: #12121E;
}}

QPushButton[accent="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {C_ACCENT}, stop:1 #9333EA);
    color: white;
    border: none;
    font-weight: 700;
}}
QPushButton[accent="true"]:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:1 #A855F7);
}}

QPushButton[danger="true"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #DC2626, stop:1 #EF4444);
    color: white;
    border: none;
    font-weight: 700;
}}
QPushButton[danger="true"]:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #EF4444, stop:1 #F87171);
}}

QPushButton[ghost="true"] {{
    background: transparent;
    border: 1px solid {C_BORDER};
    color: {C_TEXT_DIM};
}}
QPushButton[ghost="true"]:hover {{
    border-color: {C_ACCENT};
    color: {C_ACCENT_LIGHT};
}}

/* ─── Inputs ─── */
QLineEdit, QComboBox, QSpinBox {{
    background-color: {C_BG_INPUT};
    color: {C_TEXT};
    border: 1px solid {C_BORDER};
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 13px;
    selection-background-color: {C_ACCENT}60;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border-color: {C_ACCENT};
    background-color: {C_BG_CARD};
}}
QComboBox::drop-down {{
    border: none;
    padding-right: 12px;
}}
QComboBox QAbstractItemView {{
    background-color: {C_BG_CARD};
    border: 1px solid {C_BORDER};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {C_ACCENT};
    color: {C_TEXT};
}}

QPlainTextEdit, QTextBrowser {{
    background-color: {C_BG_INPUT};
    color: #C0C0D8;
    border: 1px solid {C_BORDER};
    border-radius: 10px;
    padding: 12px;
    font-family: "Cascadia Code", "JetBrains Mono", "Consolas", monospace;
    font-size: 12px;
    selection-background-color: {C_ACCENT}60;
}}
QPlainTextEdit:focus, QTextBrowser:focus {{
    border-color: {C_ACCENT}80;
}}

/* ─── Checkbox ─── */
QCheckBox {{
    spacing: 10px;
    color: {C_TEXT};
    font-size: 13px;
}}
QCheckBox::indicator {{
    width: 20px;
    height: 20px;
    border-radius: 6px;
    border: 2px solid {C_BORDER};
    background: {C_BG_INPUT};
}}
QCheckBox::indicator:hover {{
    border-color: {C_ACCENT}80;
}}
QCheckBox::indicator:checked {{
    background-color: {C_ACCENT};
    border-color: {C_ACCENT};
    image: none;
}}

/* ─── Lists ─── */
QListWidget {{
    background-color: {C_BG_INPUT};
    border: 1px solid {C_BORDER};
    border-radius: 10px;
    padding: 6px;
}}
QListWidget::item {{
    padding: 10px 14px;
    border-radius: 8px;
    color: {C_TEXT};
    margin: 1px 0;
}}
QListWidget::item:selected {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {C_ACCENT}, stop:1 #9333EA);
    color: white;
}}
QListWidget::item:hover:!selected {{
    background-color: {C_BG_CARD_HOVER};
}}

QTreeWidget {{
    background-color: {C_BG_INPUT};
    border: 1px solid {C_BORDER};
    border-radius: 10px;
    padding: 6px;
}}
QTreeWidget::item {{
    padding: 6px;
    border-radius: 6px;
}}
QTreeWidget::item:selected {{
    background: {C_ACCENT};
    color: white;
}}
QHeaderView::section {{
    background-color: {C_BG_CARD};
    color: {C_TEXT_DIM};
    border: none;
    border-bottom: 1px solid {C_BORDER};
    padding: 8px 12px;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

/* ─── Scroll ─── */
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    border-radius: 3px;
    margin: 4px 2px;
}}
QScrollBar::handle:vertical {{
    background: {C_BORDER};
    border-radius: 3px;
    min-height: 40px;
}}
QScrollBar::handle:vertical:hover {{
    background: {C_ACCENT};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
    border-radius: 3px;
}}
QScrollBar::handle:horizontal {{
    background: {C_BORDER};
    border-radius: 3px;
    min-width: 40px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {C_ACCENT};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ─── Tabs ─── */
QTabWidget::pane {{
    border: 1px solid {C_BORDER};
    background: {C_BG_INPUT};
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {C_TEXT_DIM};
    padding: 10px 20px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    font-weight: 600;
    font-size: 12px;
    margin-right: 2px;
}}
QTabBar::tab:selected {{
    background: {C_BG_CARD};
    color: {C_ACCENT_LIGHT};
    border-bottom: 2px solid {C_ACCENT};
}}
QTabBar::tab:hover:!selected {{
    color: {C_TEXT};
    background: {C_BG_CARD}80;
}}

QProgressBar {{
    background-color: {C_BG_INPUT};
    border: 1px solid {C_BORDER};
    border-radius: 8px;
    height: 14px;
    text-align: center;
    color: white;
    font-size: 10px;
    font-weight: 600;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {C_ACCENT}, stop:1 #9333EA);
    border-radius: 7px;
}}

QLabel {{
    background: transparent;
    border: none;
}}

/* form label styling */
QFormLayout QLabel {{
    color: {C_TEXT_DIM};
    font-weight: 600;
    font-size: 12px;
}}
"""


# ═══════════════════════════════════════════════════════════════════════
# Custom Widgets
# ═══════════════════════════════════════════════════════════════════════

class GlowCard(QFrame):
    """A card frame with painted gradient border glow."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("glowCard")
        self.setStyleSheet(f"""
            #glowCard {{
                background-color: {C_BG_CARD};
                border: 1px solid {C_BORDER};
                border-radius: 14px;
            }}
        """)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # subtle top gradient line
        grad = QLinearGradient(0, 0, self.width(), 0)
        grad.setColorAt(0.0, QColor(C_ACCENT + "00"))
        grad.setColorAt(0.5, QColor(C_ACCENT + "50"))
        grad.setColorAt(1.0, QColor(C_ACCENT + "00"))
        p.setPen(QPen(QBrush(grad), 1))
        p.drawLine(20, 0, self.width() - 20, 0)
        p.end()


class StatCard(GlowCard):
    """Dashboard stat card with icon, label, and large value."""

    def __init__(self, icon: str, title: str, value: str, color: str = C_ACCENT, parent=None):
        super().__init__(parent)
        self.setFixedHeight(100)
        self.setMinimumWidth(180)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 14)
        lay.setSpacing(4)

        top = QHBoxLayout()
        ico = QLabel(icon)
        ico.setStyleSheet(f"font-size: 18px; color: {color};")
        lbl = QLabel(title.upper())
        lbl.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {C_TEXT_DIM}; letter-spacing: 1.5px;")
        top.addWidget(ico)
        top.addWidget(lbl)
        top.addStretch()
        lay.addLayout(top)

        self.val_label = QLabel(value)
        self.val_label.setStyleSheet(f"font-size: 24px; font-weight: 800; color: {color};")
        lay.addWidget(self.val_label)

    def set_value(self, text: str, color: str | None = None):
        self.val_label.setText(text)
        if color:
            self.val_label.setStyleSheet(f"font-size: 24px; font-weight: 800; color: {color};")


class SidebarBtn(QPushButton):
    """Sidebar navigation button."""

    def __init__(self, icon: str, label: str, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(64, 56)
        self.setText(f"{icon}\n{label}")
        self.setFont(QFont("Segoe UI", 9, QFont.DemiBold))


def _section(text: str, sub: str = "") -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 8, 0, 4)
    lbl = QLabel(text)
    lbl.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {C_TEXT};")
    lay.addWidget(lbl)
    if sub:
        s = QLabel(sub)
        s.setStyleSheet(f"font-size: 11px; color: {C_TEXT_DIM}; padding-top: 3px;")
        lay.addWidget(s)
    lay.addStretch()
    return w


def _action_btn(text: str, variant: str = "default") -> QPushButton:
    btn = QPushButton(text)
    if variant == "accent":
        btn.setProperty("accent", True)
    elif variant == "danger":
        btn.setProperty("danger", True)
    elif variant == "ghost":
        btn.setProperty("ghost", True)
    return btn


def _make_scroll_page() -> tuple[QWidget, QVBoxLayout]:
    page = QWidget()
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    content = QWidget()
    lay = QVBoxLayout(content)
    lay.setContentsMargins(28, 24, 28, 24)
    lay.setSpacing(16)
    scroll.setWidget(content)
    outer = QVBoxLayout(page)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(scroll)
    return page, lay


# ═══════════════════════════════════════════════════════════════════════
# MAIN WINDOW
# ═══════════════════════════════════════════════════════════════════════

class EmuSkinStudio(QMainWindow):

    _NAV = [
        ("⌂", "Home"),
        ("⚡", "Perf"),
        ("◈", "Display"),
        ("▦", "Apps"),
        ("✦", "Theme"),
        ("◉", "RCC"),
        ("↯", "Inject"),
        ("◎", "About"),
    ]

    _HEADERS = [
        ("Home", "Dashboard & emulator status", "⌂"),
        ("Performance", "CPU · RAM · FPS · Graphics", "⚡"),
        ("Display", "Resolution · DPI · Animations", "◈"),
        ("Apps", "APK install · Package manager · ADB Shell", "▦"),
        ("Theme Editor", "Color palette · QSS · Hot-reload", "✦"),
        ("RCC Inspector", "Qt resource archives", "◉"),
        ("Runtime Inject", "Hook DLL into emulator", "↯"),
        ("About", "EmuSkin Studio", "◎"),
    ]

    def __init__(self):
        super().__init__()
        self.setWindowTitle("EmuSkin Studio")
        self.resize(1240, 800)
        self.setMinimumSize(900, 600)

        self.installs: List[EmulatorInstall] = []
        self.selected_install: Optional[EmulatorInstall] = None
        self.theme_cfg = ThemeConfig()
        self.active_theme_dir = THEMES_ROOT / "cyber_dark"
        self.conf: Optional[BluestacksConf] = None
        self.adb: Optional[AdbManager] = None
        self.current_rcc: Optional[RccArchive] = None
        self.override_map: Dict[Path, Path] = {}

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ──────────────────────────────────────────────
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(72)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(4, 16, 4, 16)
        sb.setSpacing(4)

        logo = QLabel("ES")
        logo.setObjectName("sidebarLogo")
        logo.setAlignment(Qt.AlignCenter)
        logo.setFixedHeight(36)
        sb.addWidget(logo)
        sb.addSpacing(12)

        self.nav_btns: List[SidebarBtn] = []
        for icon, label in self._NAV:
            btn = SidebarBtn(icon, label)
            btn.clicked.connect(lambda _, b=btn: self._nav_to(b))
            sb.addWidget(btn)
            self.nav_btns.append(btn)

        sb.addStretch()

        ver_lbl = QLabel("v1.2")
        ver_lbl.setAlignment(Qt.AlignCenter)
        ver_lbl.setStyleSheet(f"font-size: 9px; color: {C_TEXT_MUTED}; font-weight: 600;")
        sb.addWidget(ver_lbl)

        root.addWidget(sidebar)

        # ── Main area ────────────────────────────────────────────
        main_col = QVBoxLayout()
        main_col.setContentsMargins(0, 0, 0, 0)
        main_col.setSpacing(0)

        # Header
        header = QWidget()
        header.setObjectName("headerBar")
        header.setFixedHeight(60)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 28, 0)

        self.h_icon = QLabel("⌂")
        self.h_icon.setObjectName("headerIcon")
        self.h_title = QLabel("Home")
        self.h_title.setObjectName("headerTitle")
        self.h_sub = QLabel("Dashboard & emulator status")
        self.h_sub.setObjectName("headerSub")
        hl.addWidget(self.h_icon)
        hl.addSpacing(10)
        hl.addWidget(self.h_title)
        hl.addSpacing(8)
        hl.addWidget(self.h_sub)
        hl.addStretch()

        self.status_lbl = QLabel("  ●  No Emulator Detected  ")
        self.status_lbl.setObjectName("statusDot")
        self.status_lbl.setStyleSheet(
            f"background-color: {C_RED}18; color: {C_RED}; border: 1px solid {C_RED}40; border-radius: 14px;"
        )
        hl.addWidget(self.status_lbl)

        main_col.addWidget(header)

        # Pages
        self.stack = QStackedWidget()
        self.stack.addWidget(self._pg_home())     # 0
        self.stack.addWidget(self._pg_perf())     # 1
        self.stack.addWidget(self._pg_display())  # 2
        self.stack.addWidget(self._pg_apps())     # 3
        self.stack.addWidget(self._pg_theme())    # 4
        self.stack.addWidget(self._pg_rcc())      # 5
        self.stack.addWidget(self._pg_inject())   # 6
        self.stack.addWidget(self._pg_about())    # 7
        main_col.addWidget(self.stack, 1)

        root.addLayout(main_col, 1)

        self.nav_btns[0].setChecked(True)
        self._refresh_all()

    # ── Nav ──────────────────────────────────────────────────────
    def _nav_to(self, btn: SidebarBtn):
        for b in self.nav_btns:
            b.setChecked(b is btn)
        idx = self.nav_btns.index(btn)
        self.stack.setCurrentIndex(idx)
        title, sub, ico = self._HEADERS[idx]
        self.h_icon.setText(ico)
        self.h_title.setText(title)
        self.h_sub.setText(sub)

    def _refresh_all(self):
        self.installs = detect_emulators()
        inst = self.installs[0] if self.installs else None
        self.selected_install = inst
        if inst:
            self.status_lbl.setText(f"  ●  {inst.name} ({inst.qt_version})  ")
            self.status_lbl.setStyleSheet(
                f"background-color: {C_GREEN}18; color: {C_GREEN}; border: 1px solid {C_GREEN}40; border-radius: 14px;"
            )
            self._fill_home(inst)
            cp = BluestacksConf.find_conf(inst.data_dir or inst.install_dir)
            if cp:
                self.conf = BluestacksConf(cp)
                self._fill_perf()
            self.adb = AdbManager(AdbManager.find_adb(inst.install_dir))
        else:
            self.status_lbl.setText("  ●  No Emulator Detected  ")
            self.status_lbl.setStyleSheet(
                f"background-color: {C_RED}18; color: {C_RED}; border: 1px solid {C_RED}40; border-radius: 14px;"
            )
        self._refresh_procs()

    # ── PAGE 0: HOME ─────────────────────────────────────────────
    def _pg_home(self) -> QWidget:
        page, lay = _make_scroll_page()

        # Stats row
        row = QHBoxLayout()
        row.setSpacing(14)
        self.sc_emu = StatCard("🖥", "Emulator", "Not Detected", C_RED)
        self.sc_qt = StatCard("⬡", "Qt Version", "—", C_CYAN)
        self.sc_inst = StatCard("▤", "Instances", "—", C_ORANGE)
        self.sc_run = StatCard("▶", "Running", "0", C_GREEN)
        for c in [self.sc_emu, self.sc_qt, self.sc_inst, self.sc_run]:
            row.addWidget(c)
        lay.addLayout(row)

        # Quick Actions
        lay.addWidget(_section("Quick Actions"))
        ag = QGridLayout()
        ag.setSpacing(10)
        b1 = _action_btn("🔍  Scan Emulators", "ghost")
        b1.clicked.connect(self._refresh_all)
        b2 = _action_btn("📂  Browse Folder", "ghost")
        b2.clicked.connect(self._browse_custom)
        b3 = _action_btn("💉  Quick Inject", "accent")
        b3.clicked.connect(self._go_inject)
        b4 = _action_btn("♻  Restore Backups", "danger")
        b4.clicked.connect(self._quick_restore)
        ag.addWidget(b1, 0, 0)
        ag.addWidget(b2, 0, 1)
        ag.addWidget(b3, 0, 2)
        ag.addWidget(b4, 0, 3)
        lay.addLayout(ag)

        # Install list
        lay.addWidget(_section("Detected Installations", "auto-scanned from registry & common paths"))
        self.home_list = QListWidget()
        self.home_list.setMaximumHeight(140)
        self.home_list.currentRowChanged.connect(self._on_home_sel)
        lay.addWidget(self.home_list)

        self.home_info = QTextBrowser()
        self.home_info.setMaximumHeight(180)
        self.home_info.setPlaceholderText("Select an emulator above to see details...")
        lay.addWidget(self.home_info)

        lay.addStretch()
        return page

    def _fill_home(self, inst: EmulatorInstall):
        self.sc_emu.set_value(inst.name, C_GREEN)
        self.sc_qt.set_value(inst.qt_version, C_CYAN)
        self.home_list.clear()
        for i in self.installs:
            self.home_list.addItem(f"{i.name}   ·   {i.install_dir}")
        if self.installs:
            self.home_list.setCurrentRow(0)
        cp = BluestacksConf.find_conf(inst.data_dir or inst.install_dir)
        if cp:
            c = BluestacksConf(cp)
            self.sc_inst.set_value(str(len(c.list_instances())), C_ORANGE)
        self.sc_run.set_value(str(len(find_running_emulators())), C_GREEN)

    def _on_home_sel(self, idx):
        if idx < 0 or idx >= len(self.installs):
            return
        inst = self.installs[idx]
        self.selected_install = inst
        self.home_info.setHtml(
            f"<div style='line-height:1.7; color:{C_TEXT}'>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Name:</b> {inst.name}<br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Variant:</b> {inst.variant}<br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Version:</b> {inst.version}<br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Qt:</b> {inst.qt_version}<br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Path:</b> <code>{inst.install_dir}</code><br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Data:</b> <code>{inst.data_dir or 'N/A'}</code><br><br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Executables:</b> {', '.join(e.name for e in inst.executables[:10]) or 'None'}<br>"
            f"<b style='color:{C_ACCENT_LIGHT}'>Qt DLLs:</b> {len(inst.qt_dlls)}&emsp;"
            f"<b style='color:{C_ACCENT_LIGHT}'>RCC:</b> {len(inst.rcc_files)}&emsp;"
            f"<b style='color:{C_ACCENT_LIGHT}'>QML:</b> {len(inst.qml_files)}</div>"
        )

    def _browse_custom(self):
        d = QFileDialog.getExistingDirectory(self, "Select Emulator Folder")
        if not d:
            return
        info = inspect_directory(Path(d), name="Custom Emulator", variant="custom")
        if info:
            self.installs.append(info)
            self.home_list.addItem(f"{info.name}   ·   {info.install_dir}")
            self.home_list.setCurrentRow(len(self.installs) - 1)

    def _go_inject(self):
        self._nav_to(self.nav_btns[6])

    def _quick_restore(self):
        if not self.selected_install:
            QMessageBox.warning(self, "No Target", "No emulator detected.")
            return
        n = StaticPatcher(self.selected_install.install_dir).restore_all()
        QMessageBox.information(self, "Restored", f"Restored {n} original file(s).")

    # ── PAGE 1: PERFORMANCE ──────────────────────────────────────
    def _pg_perf(self) -> QWidget:
        page, lay = _make_scroll_page()

        lay.addWidget(_section("Instance", "select which emulator instance to configure"))
        self.perf_combo = QComboBox()
        self.perf_combo.currentTextChanged.connect(self._on_perf_inst)
        lay.addWidget(self.perf_combo)

        hw = QGroupBox("HARDWARE")
        hf = QFormLayout(hw)
        self.sp_cpu = QSpinBox(); self.sp_cpu.setRange(1, 16); self.sp_cpu.setValue(4)
        self.sp_ram = QSpinBox(); self.sp_ram.setRange(512, 32768); self.sp_ram.setSingleStep(512); self.sp_ram.setSuffix(" MB"); self.sp_ram.setValue(4096)
        hf.addRow("CPU Cores:", self.sp_cpu)
        hf.addRow("RAM:", self.sp_ram)
        lay.addWidget(hw)

        gfx = QGroupBox("GRAPHICS & FPS")
        gf = QFormLayout(gfx)
        self.sp_fps = QSpinBox(); self.sp_fps.setRange(15, 240); self.sp_fps.setValue(60); self.sp_fps.setSuffix(" FPS")
        self.chk_hfps = QCheckBox("Unlock High FPS (>60)"); self.chk_hfps.setChecked(True)
        self.chk_vsync = QCheckBox("V-Sync")
        gf.addRow("Target FPS:", self.sp_fps)
        gf.addRow("", self.chk_hfps)
        gf.addRow("", self.chk_vsync)
        lay.addWidget(gfx)

        dev = QGroupBox("DEVELOPER")
        df = QFormLayout(dev)
        self.chk_adb = QCheckBox("Enable ADB Access"); self.chk_adb.setChecked(True)
        self.chk_root = QCheckBox("Enable Root Access")
        df.addRow("", self.chk_adb)
        df.addRow("", self.chk_root)
        lay.addWidget(dev)

        btn = _action_btn("💾  Save Performance Settings", "accent")
        btn.clicked.connect(self._save_perf)
        lay.addWidget(btn)
        lay.addStretch()
        return page

    def _fill_perf(self):
        if not self.conf: return
        self.perf_combo.clear()
        self.perf_combo.addItems(self.conf.list_instances())

    def _on_perf_inst(self, name):
        if not self.conf or not name: return
        s = self.conf.read_instance(name)
        self.sp_cpu.setValue(s.cpus); self.sp_ram.setValue(s.ram_mb)
        self.sp_fps.setValue(s.fps); self.chk_hfps.setChecked(s.high_fps)
        self.chk_vsync.setChecked(s.vsync); self.chk_adb.setChecked(s.enable_adb); self.chk_root.setChecked(s.enable_root)
        self.sp_w.setValue(s.width); self.sp_h.setValue(s.height); self.sp_dpi.setValue(s.dpi)

    def _save_perf(self):
        if not self.conf:
            QMessageBox.warning(self, "No Config", "bluestacks.conf not found."); return
        s = InstanceSettings(
            instance_name=self.perf_combo.currentText(),
            cpus=self.sp_cpu.value(), ram_mb=self.sp_ram.value(), fps=self.sp_fps.value(),
            high_fps=self.chk_hfps.isChecked(), vsync=self.chk_vsync.isChecked(),
            width=self.sp_w.value(), height=self.sp_h.value(), dpi=self.sp_dpi.value(),
            enable_adb=self.chk_adb.isChecked(), enable_root=self.chk_root.isChecked(),
        )
        self.conf.write_instance(s)
        bak = self.conf.save()
        QMessageBox.information(self, "Saved", f"Settings saved.\nBackup: {bak}")

    # ── PAGE 2: DISPLAY ──────────────────────────────────────────
    def _pg_display(self) -> QWidget:
        page, lay = _make_scroll_page()

        res = QGroupBox("RESOLUTION & DPI")
        rf = QFormLayout(res)
        self.combo_res = QComboBox()
        self.combo_res.addItems(["Custom", "Phone HD (720×1280)", "Phone FHD (1080×1920)", "Tablet (1920×1080)", "PC (2560×1440)"])
        self.combo_res.currentTextChanged.connect(self._on_res_preset)
        self.sp_w = QSpinBox(); self.sp_w.setRange(320, 3840); self.sp_w.setValue(1920); self.sp_w.setSuffix(" px")
        self.sp_h = QSpinBox(); self.sp_h.setRange(320, 2160); self.sp_h.setValue(1080); self.sp_h.setSuffix(" px")
        self.sp_dpi = QSpinBox(); self.sp_dpi.setRange(120, 640); self.sp_dpi.setValue(240); self.sp_dpi.setSuffix(" DPI")
        rf.addRow("Preset:", self.combo_res)
        rf.addRow("Width:", self.sp_w)
        rf.addRow("Height:", self.sp_h)
        rf.addRow("DPI:", self.sp_dpi)
        lay.addWidget(res)

        anim = QGroupBox("ANIMATIONS (ADB)")
        al = QHBoxLayout(anim)
        al.setSpacing(10)
        b1 = _action_btn("🚀 Off", "accent"); b1.clicked.connect(lambda: self._set_anim(0.0))
        b2 = _action_btn("½× Half", "ghost"); b2.clicked.connect(lambda: self._set_anim(0.5))
        b3 = _action_btn("1× Default", "ghost"); b3.clicked.connect(lambda: self._set_anim(1.0))
        al.addWidget(b1); al.addWidget(b2); al.addWidget(b3); al.addStretch()
        lay.addWidget(anim)

        wp = QGroupBox("WALLPAPER (ADB)")
        wl = QHBoxLayout(wp)
        bw = _action_btn("📷  Push Wallpaper...", "ghost")
        bw.clicked.connect(self._push_wp)
        wl.addWidget(bw); wl.addStretch()
        lay.addWidget(wp)

        sb = _action_btn("💾  Save Display Settings", "accent")
        sb.clicked.connect(self._save_perf)
        lay.addWidget(sb)
        lay.addStretch()
        return page

    def _on_res_preset(self, t):
        m = {"Phone HD (720×1280)": (720,1280,240), "Phone FHD (1080×1920)": (1080,1920,320),
             "Tablet (1920×1080)": (1920,1080,240), "PC (2560×1440)": (2560,1440,320)}
        if t in m:
            w,h,d = m[t]; self.sp_w.setValue(w); self.sp_h.setValue(h); self.sp_dpi.setValue(d)

    def _set_anim(self, s):
        if not self.adb: QMessageBox.warning(self, "No ADB", "ADB not available."); return
        ok, out = self.adb.set_animation_scale(s)
        QMessageBox.information(self, "Animations", out)

    def _push_wp(self):
        if not self.adb: QMessageBox.warning(self, "No ADB", "ADB not available."); return
        p, _ = QFileDialog.getOpenFileName(self, "Wallpaper", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if p:
            ok, out = self.adb.push_wallpaper(Path(p))
            QMessageBox.information(self, "Wallpaper", out)

    # ── PAGE 3: APPS ─────────────────────────────────────────────
    def _pg_apps(self) -> QWidget:
        page, lay = _make_scroll_page()

        inst = QGroupBox("INSTALL APK")
        il = QHBoxLayout(inst)
        bi = _action_btn("📲  Install APK File...", "accent")
        bi.clicked.connect(self._install_apk)
        il.addWidget(bi); il.addStretch()
        lay.addWidget(inst)

        lay.addWidget(_section("Installed Packages", "3rd-party apps"))
        bar = QHBoxLayout(); bar.setSpacing(8)
        br = _action_btn("🔄 Refresh", "ghost"); br.clicked.connect(self._ref_pkgs)
        bu = _action_btn("🗑 Uninstall", "danger"); bu.clicked.connect(self._uninstall)
        bd = _action_btn("🚫 Disable", "ghost"); bd.clicked.connect(self._disable)
        bar.addWidget(br); bar.addWidget(bu); bar.addWidget(bd); bar.addStretch()
        lay.addLayout(bar)
        self.pkg_list = QListWidget()
        self.pkg_list.setSelectionMode(QListWidget.ExtendedSelection)
        lay.addWidget(self.pkg_list)

        lay.addWidget(_section("ADB Shell"))
        sr = QHBoxLayout()
        self.adb_in = QLineEdit()
        self.adb_in.setPlaceholderText("shell command, e.g.  pm list packages -s")
        sb = _action_btn("▶ Run", "accent")
        sb.clicked.connect(self._run_shell)
        sr.addWidget(self.adb_in, 1); sr.addWidget(sb)
        lay.addLayout(sr)
        self.adb_out = QPlainTextEdit()
        self.adb_out.setReadOnly(True); self.adb_out.setMaximumHeight(180)
        self.adb_out.setPlaceholderText("Output appears here...")
        lay.addWidget(self.adb_out)
        lay.addStretch()
        return page

    def _install_apk(self):
        if not self.adb: QMessageBox.warning(self,"No ADB","ADB not available."); return
        p,_ = QFileDialog.getOpenFileName(self,"APK","","APK (*.apk)")
        if p:
            ok,out = self.adb.install_apk(Path(p))
            QMessageBox.information(self,"Install",out)
            if ok: self._ref_pkgs()

    def _ref_pkgs(self):
        if not self.adb: QMessageBox.warning(self,"No ADB","ADB not available."); return
        ok,pkgs = self.adb.list_packages(True)
        self.pkg_list.clear()
        for p in pkgs: self.pkg_list.addItem(p)

    def _uninstall(self):
        if not self.adb: return
        for it in self.pkg_list.selectedItems():
            ok,out = self.adb.uninstall_package(it.text())
            self.adb_out.appendPlainText(f"Uninstall {it.text()}: {'OK' if ok else out}")
        self._ref_pkgs()

    def _disable(self):
        if not self.adb: return
        for it in self.pkg_list.selectedItems():
            ok,out = self.adb.disable_package(it.text())
            self.adb_out.appendPlainText(f"Disable {it.text()}: {'OK' if ok else out}")

    def _run_shell(self):
        if not self.adb: QMessageBox.warning(self,"No ADB","ADB not available."); return
        cmd = self.adb_in.text().strip()
        if not cmd: return
        self.adb.connect()
        ok,out = self.adb._run(["-s",self.adb.target,"shell"]+cmd.split(), 15)
        self.adb_out.setPlainText(out)

    # ── PAGE 4: THEME EDITOR ─────────────────────────────────────
    def _pg_theme(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(14)

        # Left panel
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.NoFrame)
        left_w = QWidget()
        fl = QVBoxLayout(left_w)
        fl.setSpacing(12)

        fl.addWidget(_section("Theme Preset"))
        self.theme_combo = QComboBox()
        self._scan_presets()
        self.theme_combo.currentTextChanged.connect(self._on_preset)
        fl.addWidget(self.theme_combo)

        cfg = self._load_theme(self.active_theme_dir)
        self.theme_cfg = cfg

        fl.addWidget(_section("Window"))
        wf = QFormLayout()
        self.ed_title = QLineEdit(cfg.window_title)
        self.chk_dark = QCheckBox("Dark Titlebar (DWM)"); self.chk_dark.setChecked(cfg.dark_titlebar)
        self.sp_rad = QSpinBox(); self.sp_rad.setRange(0,24); self.sp_rad.setValue(cfg.palette.border_radius)
        wf.addRow("Title:", self.ed_title)
        wf.addRow("", self.chk_dark)
        wf.addRow("Radius:", self.sp_rad)
        fl.addLayout(wf)

        fl.addWidget(_section("Color Palette"))
        self.color_eds: Dict[str, QLineEdit] = {}
        cf = QFormLayout()
        for key, lbl in [("window_bg","Window BG"),("panel_bg","Panel BG"),("surface_bg","Surface"),
                          ("accent","Accent"),("accent_hover","Accent Hover"),("text_primary","Text"),
                          ("text_muted","Muted"),("border","Border")]:
            r = QHBoxLayout()
            ed = QLineEdit(getattr(cfg.palette, key))
            dot = QPushButton(""); dot.setFixedSize(28,28)
            dot.setStyleSheet(f"background-color:{getattr(cfg.palette,key)}; border-radius:14px; border:2px solid {C_BORDER};")
            dot.clicked.connect(lambda _,e=ed,b=dot: self._pick_col(e,b))
            r.addWidget(ed); r.addWidget(dot)
            self.color_eds[key] = ed
            cf.addRow(lbl+":", r)
        fl.addLayout(cf)

        bg = _action_btn("🎨  Generate QSS", "accent"); bg.clicked.connect(self._regen_qss)
        bs = _action_btn("💾  Save & Hot-Reload", "ghost"); bs.clicked.connect(self._save_theme)
        fl.addWidget(bg); fl.addWidget(bs)
        fl.addStretch()
        left_scroll.setWidget(left_w)

        # Right: QSS editor
        right = QWidget()
        rl = QVBoxLayout(right); rl.setContentsMargins(0,0,0,0)
        rl.addWidget(_section("QSS Stylesheet Editor"))
        self.qss_ed = QPlainTextEdit()
        qf = self.active_theme_dir / "style.qss"
        self.qss_ed.setPlainText(qf.read_text("utf-8") if qf.exists() else generate_qss(self.theme_cfg))
        rl.addWidget(self.qss_ed)

        sp = QSplitter(Qt.Horizontal)
        sp.addWidget(left_scroll); sp.addWidget(right)
        sp.setSizes([360,700])
        lay.addWidget(sp)
        return page

    def _scan_presets(self):
        self.theme_combo.clear()
        if THEMES_ROOT.exists():
            for d in sorted(THEMES_ROOT.iterdir()):
                if d.is_dir() and (d/"theme.json").exists():
                    self.theme_combo.addItem(d.name)

    def _on_preset(self, name):
        d = THEMES_ROOT / name
        if not d.exists(): return
        self.active_theme_dir = d
        cfg = self._load_theme(d); self.theme_cfg = cfg
        self.ed_title.setText(cfg.window_title)
        self.chk_dark.setChecked(cfg.dark_titlebar)
        self.sp_rad.setValue(cfg.palette.border_radius)
        for k,e in self.color_eds.items(): e.setText(getattr(cfg.palette, k))
        qf = d / "style.qss"
        if qf.exists(): self.qss_ed.setPlainText(qf.read_text("utf-8"))

    def _load_theme(self, d):
        p = d/"theme.json"
        if p.exists():
            try: return ThemeConfig.from_json(p.read_text("utf-8"))
            except: pass
        return ThemeConfig()

    def _pick_col(self, ed, btn):
        c = QColorDialog.getColor(QColor(ed.text()), self)
        if c.isValid():
            ed.setText(c.name())
            btn.setStyleSheet(f"background-color:{c.name()}; border-radius:14px; border:2px solid {C_BORDER};")

    def _sync_theme(self):
        self.theme_cfg.window_title = self.ed_title.text()
        self.theme_cfg.dark_titlebar = self.chk_dark.isChecked()
        self.theme_cfg.palette.border_radius = self.sp_rad.value()
        for k,e in self.color_eds.items(): setattr(self.theme_cfg.palette, k, e.text().strip())

    def _regen_qss(self):
        self._sync_theme(); self.qss_ed.setPlainText(generate_qss(self.theme_cfg))

    def _save_theme(self):
        self._sync_theme()
        self.active_theme_dir.mkdir(parents=True, exist_ok=True)
        (self.active_theme_dir/"theme.json").write_text(self.theme_cfg.to_json(), "utf-8")
        (self.active_theme_dir/"style.qss").write_text(self.qss_ed.toPlainText(), "utf-8")
        QMessageBox.information(self, "Saved", f"Theme saved to {self.active_theme_dir}")

    # ── PAGE 5: RCC ──────────────────────────────────────────────
    def _pg_rcc(self) -> QWidget:
        page, lay = _make_scroll_page()
        bar = QHBoxLayout(); bar.setSpacing(8)
        b1 = _action_btn("📂 Open .rcc","ghost"); b1.clicked.connect(self._open_rcc)
        b2 = _action_btn("📤 Extract All","ghost"); b2.clicked.connect(self._extract_rcc)
        b3 = _action_btn("🔀 Queue Replace","ghost"); b3.clicked.connect(self._queue_ovr)
        b4 = _action_btn("✅ Apply Overrides","accent"); b4.clicked.connect(self._apply_ovr)
        for b in [b1,b2,b3,b4]: bar.addWidget(b)
        bar.addStretch(); lay.addLayout(bar)
        self.rcc_tree = QTreeWidget()
        self.rcc_tree.setHeaderLabels(["Path","Type","Size","Compressed"])
        lay.addWidget(self.rcc_tree)
        self.ovr_lbl = QLabel(f"Queued overrides: 0")
        self.ovr_lbl.setStyleSheet(f"color:{C_TEXT_DIM}; font-size:12px;")
        lay.addWidget(self.ovr_lbl)
        lay.addStretch()
        return page

    def _open_rcc(self):
        s = str(self.selected_install.install_dir) if self.selected_install else ""
        p,_ = QFileDialog.getOpenFileName(self,"Open .rcc",s,"Qt Resource (*.rcc)")
        if not p: return
        try: arc = RccArchive(Path(p))
        except Exception as e: QMessageBox.critical(self,"Error",str(e)); return
        self.current_rcc = arc; self.rcc_tree.clear()
        for e in arc.entries:
            self.rcc_tree.addTopLevelItem(QTreeWidgetItem([e.path,"DIR" if e.is_dir else "FILE",str(e.size),"Yes" if e.compressed else "No"]))

    def _extract_rcc(self):
        if not self.current_rcc: QMessageBox.warning(self,"No RCC","Open a .rcc first."); return
        o = QFileDialog.getExistingDirectory(self,"Extract To")
        if o:
            n = self.current_rcc.extract_all(Path(o))
            QMessageBox.information(self,"Done",f"Extracted {n} files.")

    def _queue_ovr(self):
        if not self.selected_install: QMessageBox.warning(self,"No Target","Select emulator first."); return
        src,_ = QFileDialog.getOpenFileName(self,"Replacement")
        if not src: return
        dst,_ = QFileDialog.getSaveFileName(self,"Target",str(self.selected_install.install_dir))
        if not dst: return
        try: rel = Path(dst).resolve().relative_to(self.selected_install.install_dir.resolve())
        except ValueError: QMessageBox.warning(self,"Invalid","Must be inside emulator dir."); return
        self.override_map[rel] = Path(src)
        self.ovr_lbl.setText(f"Queued overrides: {len(self.override_map)}")

    def _apply_ovr(self):
        if not self.selected_install or not self.override_map: QMessageBox.warning(self,"Nothing","Queue overrides first."); return
        a = StaticPatcher(self.selected_install.install_dir).apply_overrides(self.override_map)
        QMessageBox.information(self,"Applied",f"Patched {len(a)} file(s).")

    # ── PAGE 6: INJECT ───────────────────────────────────────────
    def _pg_inject(self) -> QWidget:
        page, lay = _make_scroll_page()
        lay.addWidget(_section("Running Emulator Processes"))
        bar = QHBoxLayout(); bar.setSpacing(8)
        br = _action_btn("🔄 Refresh","ghost"); br.clicked.connect(self._refresh_procs)
        bi = _action_btn("💉 Inject bs_ui_hook.dll","accent"); bi.clicked.connect(self._do_inject)
        bd = _action_btn("📄 Load ui_dump.json","ghost"); bd.clicked.connect(self._load_dump)
        bar.addWidget(br); bar.addWidget(bi); bar.addWidget(bd); bar.addStretch()
        lay.addLayout(bar)
        self.proc_list = QListWidget()
        lay.addWidget(self.proc_list)
        lay.addWidget(_section("UI Dump / Diagnostics"))
        self.dump_txt = QPlainTextEdit()
        self.dump_txt.setReadOnly(True)
        self.dump_txt.setPlaceholderText("Inject hook first, then load ui_dump.json...")
        lay.addWidget(self.dump_txt)
        lay.addStretch()
        return page

    def _refresh_procs(self):
        self.proc_list.clear()
        procs = find_running_emulators()
        for p in procs: self.proc_list.addItem(f"{p.name}   (PID {p.pid})   ·   {p.exe_path}")
        if not procs: self.proc_list.addItem("No running emulator processes found.")

    def _do_inject(self):
        item = self.proc_list.currentItem()
        if not item or "PID " not in item.text(): QMessageBox.warning(self,"No Process","Select a process."); return
        pid = int(item.text().split("PID ")[1].split(")")[0])
        bins = locate_native_binaries(PROJECT_ROOT)
        if not bins["dll"] or not bins["injector"]:
            QMessageBox.critical(self,"Not Built","bs_ui_hook.dll / emuskin_injector.exe not found.\nBuild with CMake."); return
        self._save_theme()
        ok,out = inject_into_pid(bins["injector"], bins["dll"], pid, self.active_theme_dir)
        (QMessageBox.information if ok else QMessageBox.critical)(self, "Inject", out)

    def _load_dump(self):
        d = load_ui_dump(self.active_theme_dir)
        if not d: QMessageBox.information(self,"No Dump","No ui_dump.json. Inject first."); return
        self.dump_txt.setPlainText(json.dumps(d, indent=2))

    # ── PAGE 7: ABOUT ────────────────────────────────────────────
    def _pg_about(self) -> QWidget:
        page, lay = _make_scroll_page()
        lay.setAlignment(Qt.AlignTop)

        t = QLabel("EmuSkin Studio")
        t.setStyleSheet(f"font-size: 36px; font-weight: 900; color: {C_ACCENT}; letter-spacing: 1px;")
        lay.addWidget(t)

        s = QLabel("A-to-Z MSI App Player 5 & BlueStacks 5\nManager & UI Modder")
        s.setStyleSheet(f"font-size: 14px; color: {C_TEXT_DIM}; line-height: 1.5;")
        lay.addWidget(s)

        v = QLabel("Version 1.2.0")
        v.setStyleSheet(f"""
            font-size: 12px; font-weight: 700; color: {C_ACCENT_LIGHT};
            background-color: {C_ACCENT}18; padding: 6px 16px;
            border: 1px solid {C_ACCENT}40; border-radius: 12px;
        """)
        v.setFixedWidth(120); v.setAlignment(Qt.AlignCenter)
        lay.addWidget(v)
        lay.addSpacing(16)

        features = [
            f"<span style='color:{C_ACCENT}'>✦</span>  Auto-detect MSI App Player 5 & BlueStacks 5",
            f"<span style='color:{C_CYAN}'>✦</span>  Tune CPU, RAM, FPS, Resolution, DPI per instance",
            f"<span style='color:{C_GREEN}'>✦</span>  Install / Uninstall / Disable APKs via ADB",
            f"<span style='color:{C_ORANGE}'>✦</span>  Disable Android animations for speed",
            f"<span style='color:{C_ACCENT}'>✦</span>  Push custom wallpaper via ADB",
            f"<span style='color:{C_CYAN}'>✦</span>  Visual palette → QSS theme generator with hot-reload",
            f"<span style='color:{C_GREEN}'>✦</span>  Inspect & extract Qt .rcc resource archives",
            f"<span style='color:{C_ORANGE}'>✦</span>  Static file patching with safe backup & restore",
            f"<span style='color:{C_ACCENT}'>✦</span>  Runtime C++ Qt hook injection",
            f"<span style='color:{C_CYAN}'>✦</span>  ADB shell command runner",
            f"<span style='color:{C_GREEN}'>✦</span>  Root access toggle & developer options",
        ]
        fl = QLabel("<br>".join(features))
        fl.setStyleSheet(f"font-size: 13px; color: {C_TEXT}; line-height: 2;")
        fl.setTextFormat(Qt.RichText)
        lay.addWidget(fl)

        lay.addSpacing(12)
        gl = QLabel(f'<a href="https://github.com/NovaXis-YT/emuskin-studio" style="color:{C_ACCENT_LIGHT}; text-decoration:none;">GitHub — NovaXis-YT/emuskin-studio</a>')
        gl.setOpenExternalLinks(True)
        lay.addWidget(gl)
        lay.addStretch()
        return page


# ═══════════════════════════════════════════════════════════════════════
def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_QSS)
    win = EmuSkinStudio()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
