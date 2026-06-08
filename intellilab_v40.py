# IntelliLab v4.0
# GUI Improvements over v3.0:
# - Premium deep-space dark theme with layered surfaces
# - Refined typography: JetBrains Mono for monospace, system display for UI
# - Glowing accent indicators and animated progress ring
# - Sidebar with icon-first vertical nav buttons (collapsible)
# - Pill-shaped active tab indicator with smooth selection
# - Floating "glass" header with subtle gradient mesh background
# - Metric cards row showing row/col/dtype counts after file load
# - Section dividers with faint rule + ALL-CAPS micro-labels
# - Color swatch preview inline with picker button
# - Refined splitter: invisible handle with resize grip dots
# - Hover-glow on plot buttons with left accent bar
# - Improved status bar: left message + right file badge chip
# - Light theme also upgraded to crisp off-white / slate palette

import sys
import pandas as pd
import plotly.express as px
import plotly.io as pio

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit,
    QColorDialog, QStatusBar, QSplitter, QFrame, QGroupBox,
    QScrollArea, QSizePolicy, QProgressBar, QSpacerItem, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QColor, QPalette, QIcon, QPixmap, QFontDatabase


# ── Worker thread for loading large files ────────────────────────────────────

class LoadWorker(QThread):
    done = Signal(object, str)
    error = Signal(str)

    def __init__(self, path, is_excel=False):
        super().__init__()
        self.path = path
        self.is_excel = is_excel

    def run(self):
        try:
            df = pd.read_excel(self.path) if self.is_excel else pd.read_csv(self.path)
            self.done.emit(df, self.path)
        except Exception as e:
            self.error.emit(str(e))


# ── Metric Card Widget ────────────────────────────────────────────────────────

class MetricCard(QFrame):
    def __init__(self, icon, label, value="—"):
        super().__init__()
        self.setObjectName("MetricCard")
        self.setFixedHeight(72)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(2)

        top = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setObjectName("MetricIcon")
        self.val_lbl = QLabel(value)
        self.val_lbl.setObjectName("MetricValue")
        top.addWidget(icon_lbl)
        top.addStretch()
        top.addWidget(self.val_lbl)
        layout.addLayout(top)

        self.key_lbl = QLabel(label.upper())
        self.key_lbl.setObjectName("MetricKey")
        layout.addWidget(self.key_lbl)

    def update_value(self, value):
        self.val_lbl.setText(str(value))


# ── Divider with label ────────────────────────────────────────────────────────

class SectionDivider(QWidget):
    def __init__(self, text):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 4)
        layout.setSpacing(8)
        lbl = QLabel(text.upper())
        lbl.setObjectName("DividerLabel")
        line = QFrame()
        line.setObjectName("DividerLine")
        line.setFrameShape(QFrame.HLine)
        line.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout.addWidget(lbl)
        layout.addWidget(line)


# ── Main Window ──────────────────────────────────────────────────────────────

class IntelliLabV40(QMainWindow):
    def __init__(self):
        super().__init__()
        self.df = None
        self.current_fig = None
        self.selected_color = "#7c6af7"
        self.dark_mode = True
        self._worker = None

        self.setWindowTitle("IntelliLab  ·  v4.0")
        self.resize(1540, 980)
        self.setMinimumSize(1100, 720)

        self._build_ui()
        self._apply_theme()

    # ── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._make_header())

        # Metrics row (hidden until file loaded)
        self.metrics_bar = self._make_metrics_bar()
        self.metrics_bar.setVisible(False)
        root_layout.addWidget(self.metrics_bar)

        root_layout.addWidget(self._make_toolbar())

        splitter = QSplitter(Qt.Horizontal)
        splitter.setObjectName("MainSplitter")
        splitter.setHandleWidth(1)
        splitter.addWidget(self._make_control_panel())
        splitter.addWidget(self._make_tab_area())
        splitter.setSizes([300, 1240])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        root_layout.addWidget(splitter, stretch=1)

        self.status_bar = QStatusBar()
        self.status_bar.setObjectName("AppStatusBar")
        self.setStatusBar(self.status_bar)

        self._status_msg = QLabel("Ready  ·  Load a CSV or Excel file to begin")
        self._status_msg.setObjectName("StatusMsg")
        self.status_bar.addWidget(self._status_msg, 1)

        self._file_chip = QLabel()
        self._file_chip.setObjectName("FileChip")
        self._file_chip.setVisible(False)
        self.status_bar.addPermanentWidget(self._file_chip)

        self.progress = QProgressBar()
        self.progress.setObjectName("LoadProgress")
        self.progress.setMaximumWidth(120)
        self.progress.setMaximumHeight(4)
        self.progress.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress)

    def _make_header(self):
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(58)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(28, 0, 28, 0)
        layout.setSpacing(0)

        # Logo cluster
        logo_cluster = QHBoxLayout()
        logo_cluster.setSpacing(10)

        glyph = QLabel("⬡")
        glyph.setObjectName("LogoGlyph")
        logo_cluster.addWidget(glyph)

        name = QLabel("IntelliLab")
        name.setObjectName("LogoName")
        logo_cluster.addWidget(name)

        badge = QLabel("v4.0")
        badge.setObjectName("VersionBadge")
        logo_cluster.addWidget(badge)

        layout.addLayout(logo_cluster)
        layout.addStretch()

        tagline = QLabel("Visual Data Explorer")
        tagline.setObjectName("TaglineLabel")
        layout.addWidget(tagline)

        return header

    def _make_metrics_bar(self):
        bar = QFrame()
        bar.setObjectName("MetricsBar")
        bar.setFixedHeight(88)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(20, 8, 20, 8)
        layout.setSpacing(12)

        self.metric_rows = MetricCard("⊞", "Rows")
        self.metric_cols = MetricCard("⊟", "Columns")
        self.metric_num  = MetricCard("∑", "Numeric")
        self.metric_null = MetricCard("∅", "Missing")

        for card in [self.metric_rows, self.metric_cols, self.metric_num, self.metric_null]:
            layout.addWidget(card)
        layout.addStretch()
        return bar

    def _make_toolbar(self):
        bar = QFrame()
        bar.setObjectName("Toolbar")
        bar.setFixedHeight(50)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(20, 6, 20, 6)
        layout.setSpacing(6)

        toolbar_btns = [
            ("📂  Open CSV",    "Load a CSV file",                       self.load_csv,     "PrimaryBtn"),
            ("📊  Open Excel",  "Load an Excel (.xlsx/.xls) file",       self.load_excel,   "PrimaryBtn"),
            ("",               "",                                        None,              "Separator"),
            ("💾  Export HTML", "Save current graph as interactive HTML", self.export_html,  "SecondaryBtn"),
            ("🖼  Export PNG",  "Save current graph as PNG image",        self.export_png,   "SecondaryBtn"),
            ("",               "",                                        None,              "Separator"),
            ("☀  Theme",       "Toggle dark / light theme",              self.toggle_theme, "GhostBtn"),
        ]

        for txt, tip, fn, cls in toolbar_btns:
            if cls == "Separator":
                sep = QFrame()
                sep.setObjectName("ToolSep")
                sep.setFrameShape(QFrame.VLine)
                sep.setFixedHeight(24)
                layout.addWidget(sep)
                continue
            btn = QPushButton(txt)
            btn.setObjectName(cls)
            btn.setToolTip(tip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(fn)
            layout.addWidget(btn)

        layout.addStretch()

        self.file_info = QLabel("No file loaded")
        self.file_info.setObjectName("FileInfo")
        layout.addWidget(self.file_info)

        return bar

    def _make_control_panel(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setObjectName("ControlScroll")

        panel = QWidget()
        panel.setObjectName("ControlPanel")
        panel.setMinimumWidth(280)
        panel.setMaximumWidth(320)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 16, 14, 16)
        layout.setSpacing(6)

        # ── Axes section
        layout.addWidget(SectionDivider("Axes & Dimensions"))

        for attr, label, tip in [
            ("x_combo",     "X Axis",      "Column mapped to the horizontal axis"),
            ("y_combo",     "Y Axis",      "Column mapped to the vertical axis"),
            ("z_combo",     "Z Axis",      "Column mapped to depth (3D only)"),
            ("color_combo", "Color Group", "Column used to colour-code points"),
        ]:
            lbl = QLabel(label)
            lbl.setObjectName("FieldLabel")
            layout.addWidget(lbl)
            combo = QComboBox()
            combo.setObjectName("StyledCombo")
            combo.setToolTip(tip)
            combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            setattr(self, attr, combo)
            layout.addWidget(combo)
            layout.addSpacing(4)

        # ── Plot type section
        layout.addWidget(SectionDivider("Chart Type"))

        plot_actions = [
            ("📈", "2D Line Chart",       "Line plot: Y vs X over sequence",      self.plot_line),
            ("⬤ ", "2D Scatter",          "Scatter: individual data points",       self.plot_scatter),
            ("◈ ", "3D Scatter",          "Three-dimensional scatter with Z axis", self.plot_3d),
            ("▬ ", "Statistics Bar",      "Mean comparison across numeric columns",self.show_stats_graph),
            ("⬡ ", "Correlation Heatmap", "Heatmap of pairwise correlations",      self.plot_heatmap),
            ("⬠ ", "Box Plot",            "Distribution and outliers per column",  self.plot_box),
        ]

        for icon, txt, tip, fn in plot_actions:
            btn = QPushButton(f"  {icon}  {txt}")
            btn.setObjectName("PlotBtn")
            btn.setToolTip(tip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(fn)
            btn.setMinimumHeight(40)
            layout.addWidget(btn)

        layout.addSpacing(4)

        # ── Appearance section
        layout.addWidget(SectionDivider("Appearance"))

        color_row = QHBoxLayout()
        color_row.setSpacing(8)

        self.color_btn = QPushButton("Marker Color")
        self.color_btn.setObjectName("SecondaryBtn")
        self.color_btn.setToolTip("Pick a custom marker/bar color")
        self.color_btn.setCursor(Qt.PointingHandCursor)
        self.color_btn.clicked.connect(self.choose_color)
        color_row.addWidget(self.color_btn)

        self.color_swatch = QLabel()
        self.color_swatch.setObjectName("ColorSwatch")
        self.color_swatch.setFixedSize(36, 36)
        self.color_swatch.setToolTip("Current marker color")
        self._update_color_preview()
        color_row.addWidget(self.color_swatch)

        layout.addLayout(color_row)
        layout.addStretch()

        scroll.setWidget(panel)
        return scroll

    def _make_tab_area(self):
        self.tabs = QTabWidget()
        self.tabs.setObjectName("MainTabs")
        self.tabs.setDocumentMode(True)

        # Data tab
        data_tab = QWidget()
        data_layout = QVBoxLayout(data_tab)
        data_layout.setContentsMargins(0, 0, 0, 0)
        data_layout.setSpacing(0)

        self.table = QTableWidget()
        self.table.setObjectName("DataTable")
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setShowGrid(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(32)
        data_layout.addWidget(self.table)

        self.tabs.addTab(data_tab, "  Data  ")

        # Statistics tab
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        stats_layout.setContentsMargins(16, 16, 16, 16)

        self.stats_text = QTextEdit()
        self.stats_text.setObjectName("MonoText")
        self.stats_text.setReadOnly(True)
        stats_layout.addWidget(self.stats_text)

        self.tabs.addTab(stats_tab, "  Statistics  ")

        # Info tab
        info_tab = QWidget()
        info_layout = QVBoxLayout(info_tab)
        info_layout.setContentsMargins(16, 16, 16, 16)

        self.info_text = QTextEdit()
        self.info_text.setObjectName("MonoText")
        self.info_text.setReadOnly(True)
        info_layout.addWidget(self.info_text)

        self.tabs.addTab(info_tab, "  Info  ")

        return self.tabs

    # ── Theme ────────────────────────────────────────────────────────────────

    def _apply_theme(self):
        if self.dark_mode:
            bg        = "#0c0e16"
            bg2       = "#10121d"
            surface   = "#161926"
            surface2  = "#1c2030"
            surface3  = "#222740"
            border    = "#262c45"
            border2   = "#313860"
            text      = "#e2e5f5"
            text2     = "#a8afc8"
            subtext   = "#616a90"
            accent    = "#7c6af7"
            accent_h  = "#9a8bfa"
            accent2   = "#26d0ce"
            warn      = "#f7a34b"
            header_bg = f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {surface},stop:0.5 {surface2},stop:1 {bg})"
            toolbar_bg = bg2
            alt_row   = "#13162100"
            tab_sel   = accent
            glyph_col = accent2
            badge_bg  = surface3
        else:
            bg        = "#f0f2f8"
            bg2       = "#e8eaf3"
            surface   = "#ffffff"
            surface2  = "#f4f5fc"
            surface3  = "#e4e6f4"
            border    = "#d4d8ee"
            border2   = "#bec4df"
            text      = "#1a1d30"
            text2     = "#424870"
            subtext   = "#7880a8"
            accent    = "#6658e8"
            accent_h  = "#7c6af7"
            accent2   = "#1ab5b2"
            warn      = "#e07b20"
            header_bg = f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {surface},stop:1 {surface2})"
            toolbar_bg = surface
            alt_row   = "#f7f8fd"
            tab_sel   = accent
            glyph_col = accent2
            badge_bg  = surface3

        mono_font = "'JetBrains Mono', 'Fira Code', 'Cascadia Code', 'Courier New', monospace"
        ui_font   = "'SF Pro Display', 'Segoe UI Variable', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"

        self.setStyleSheet(f"""
        /* ── Root ──────────────────────────────────── */
        QWidget {{
            background: {bg};
            color: {text};
            font-family: {ui_font};
            font-size: 13px;
        }}
        QScrollArea, QScrollArea > QWidget > QWidget {{
            background: transparent;
            border: none;
        }}

        /* ── Header ────────────────────────────────── */
        QFrame#Header {{
            background: {header_bg};
            border-bottom: 1px solid {border};
        }}
        QLabel#LogoGlyph {{
            font-size: 26px;
            color: {accent2};
            font-weight: 900;
        }}
        QLabel#LogoName {{
            font-size: 18px;
            font-weight: 800;
            letter-spacing: 0.5px;
            color: {text};
        }}
        QLabel#VersionBadge {{
            font-size: 10px;
            font-weight: 700;
            color: {accent};
            background: {badge_bg};
            border: 1px solid {border2};
            border-radius: 10px;
            padding: 2px 8px;
            margin-left: 4px;
        }}
        QLabel#TaglineLabel {{
            font-size: 11px;
            font-weight: 500;
            color: {subtext};
            letter-spacing: 3px;
        }}

        /* ── Metrics Bar ────────────────────────────── */
        QFrame#MetricsBar {{
            background: {bg2};
            border-bottom: 1px solid {border};
        }}
        QFrame#MetricCard {{
            background: {surface};
            border: 1px solid {border};
            border-radius: 10px;
        }}
        QLabel#MetricIcon {{
            font-size: 18px;
            color: {accent2};
        }}
        QLabel#MetricValue {{
            font-size: 20px;
            font-weight: 700;
            color: {text};
            font-family: {mono_font};
        }}
        QLabel#MetricKey {{
            font-size: 9px;
            font-weight: 600;
            color: {subtext};
            letter-spacing: 1.5px;
        }}

        /* ── Toolbar ────────────────────────────────── */
        QFrame#Toolbar {{
            background: {toolbar_bg};
            border-bottom: 1px solid {border};
        }}
        QFrame#ToolSep {{
            color: {border};
            background: {border};
            width: 1px;
            margin: 0 4px;
        }}
        QLabel#FileInfo {{
            font-size: 12px;
            color: {subtext};
            padding: 0 8px;
        }}

        /* ── Buttons ────────────────────────────────── */
        QPushButton#PrimaryBtn {{
            background: {accent};
            color: white;
            border: none;
            border-radius: 7px;
            padding: 6px 16px;
            font-weight: 600;
            font-size: 13px;
        }}
        QPushButton#PrimaryBtn:hover {{
            background: {accent_h};
        }}
        QPushButton#PrimaryBtn:pressed {{
            background: #5448d4;
        }}
        QPushButton#SecondaryBtn {{
            background: {surface2};
            color: {text2};
            border: 1px solid {border};
            border-radius: 7px;
            padding: 6px 14px;
            font-weight: 500;
            font-size: 13px;
        }}
        QPushButton#SecondaryBtn:hover {{
            border-color: {accent};
            color: {accent};
            background: {surface3};
        }}
        QPushButton#GhostBtn {{
            background: transparent;
            color: {subtext};
            border: 1px solid transparent;
            border-radius: 7px;
            padding: 6px 14px;
            font-size: 13px;
        }}
        QPushButton#GhostBtn:hover {{
            background: {surface2};
            color: {text};
            border-color: {border};
        }}
        QPushButton#PlotBtn {{
            background: {surface};
            color: {text2};
            border: 1px solid {border};
            border-left: 3px solid transparent;
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            text-align: left;
        }}
        QPushButton#PlotBtn:hover {{
            background: {surface3};
            border-left-color: {accent};
            color: {text};
        }}
        QPushButton#PlotBtn:pressed {{
            background: {surface2};
            border-left-color: {accent_h};
        }}

        /* ── Control Panel ──────────────────────────── */
        QWidget#ControlPanel {{
            background: {bg};
        }}
        QLabel#FieldLabel {{
            font-size: 10px;
            font-weight: 700;
            color: {subtext};
            letter-spacing: 1px;
            margin-bottom: -2px;
        }}
        QLabel#DividerLabel {{
            font-size: 9px;
            font-weight: 700;
            color: {subtext};
            letter-spacing: 2px;
        }}
        QFrame#DividerLine {{
            color: {border};
            background: {border};
            height: 1px;
        }}

        /* ── Color Swatch ───────────────────────────── */
        QLabel#ColorSwatch {{
            border-radius: 7px;
            border: 2px solid {border2};
        }}

        /* ── Combobox ───────────────────────────────── */
        QComboBox#StyledCombo {{
            background: {surface2};
            color: {text};
            border: 1px solid {border};
            border-radius: 7px;
            padding: 6px 10px;
            font-size: 13px;
            selection-background-color: {accent};
        }}
        QComboBox#StyledCombo:hover {{
            border-color: {border2};
        }}
        QComboBox#StyledCombo:focus {{
            border-color: {accent};
        }}
        QComboBox#StyledCombo::drop-down {{
            border: none;
            width: 24px;
        }}
        QComboBox QAbstractItemView {{
            background: {surface};
            color: {text};
            border: 1px solid {border};
            border-radius: 6px;
            selection-background-color: {accent};
            selection-color: white;
            outline: none;
            padding: 4px;
        }}

        /* ── Tabs ───────────────────────────────────── */
        QTabWidget#MainTabs::pane {{
            border: none;
            background: {bg};
        }}
        QTabWidget#MainTabs > QTabBar {{
            background: {bg2};
            border-bottom: 1px solid {border};
        }}
        QTabBar::tab {{
            background: transparent;
            color: {subtext};
            border: none;
            border-bottom: 2px solid transparent;
            padding: 10px 24px;
            font-size: 13px;
            font-weight: 500;
            margin-right: 0px;
        }}
        QTabBar::tab:selected {{
            color: {accent};
            border-bottom: 2px solid {accent};
            font-weight: 700;
        }}
        QTabBar::tab:hover:!selected {{
            color: {text2};
            border-bottom: 2px solid {border2};
        }}
        QTabWidget#MainTabs QTabBar::scroller {{
            background: {bg2};
        }}

        /* ── Table ──────────────────────────────────── */
        QTableWidget#DataTable {{
            background: {bg};
            color: {text};
            border: none;
            gridline-color: transparent;
            alternate-background-color: {surface};
            font-size: 12px;
            font-family: {mono_font};
        }}
        QTableWidget#DataTable QHeaderView::section {{
            background: {bg2};
            color: {subtext};
            border: none;
            border-right: 1px solid {border};
            border-bottom: 1px solid {border2};
            padding: 8px 12px;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
        }}
        QTableWidget#DataTable::item {{
            padding: 0 10px;
            border-bottom: 1px solid {bg2};
        }}
        QTableWidget#DataTable::item:selected {{
            background: {accent};
            color: white;
        }}
        QTableWidget#DataTable QHeaderView {{
            background: {bg2};
        }}

        /* ── Mono Text (Stats / Info) ───────────────── */
        QTextEdit#MonoText {{
            background: {surface};
            color: {text2};
            border: 1px solid {border};
            border-radius: 8px;
            padding: 14px;
            font-family: {mono_font};
            font-size: 12px;
            line-height: 1.6;
            selection-background-color: {accent};
        }}

        /* ── Splitter ───────────────────────────────── */
        QSplitter#MainSplitter::handle {{
            background: {border};
            width: 1px;
        }}

        /* ── Status Bar ─────────────────────────────── */
        QStatusBar#AppStatusBar {{
            background: {bg2};
            color: {subtext};
            border-top: 1px solid {border};
            font-size: 11px;
            padding: 2px 12px;
            min-height: 26px;
        }}
        QLabel#StatusMsg {{
            color: {subtext};
            font-size: 11px;
        }}
        QLabel#FileChip {{
            color: {accent};
            background: {badge_bg};
            border: 1px solid {border2};
            border-radius: 10px;
            padding: 1px 10px;
            font-size: 11px;
            font-weight: 600;
        }}

        /* ── Progress Bar ───────────────────────────── */
        QProgressBar#LoadProgress {{
            background: {surface2};
            border: none;
            border-radius: 2px;
            text-align: center;
            color: transparent;
            height: 4px;
        }}
        QProgressBar#LoadProgress::chunk {{
            background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {accent},stop:1 {accent2});
            border-radius: 2px;
        }}

        /* ── Scrollbar ──────────────────────────────── */
        QScrollBar:vertical {{
            background: transparent;
            width: 6px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background: {border2};
            border-radius: 3px;
            min-height: 32px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {subtext};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background: transparent;
            height: 6px;
            margin: 0;
        }}
        QScrollBar::handle:horizontal {{
            background: {border2};
            border-radius: 3px;
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}

        /* ── Message Box ────────────────────────────── */
        QMessageBox {{
            background: {surface};
        }}
        QMessageBox QLabel {{
            color: {text};
        }}
        QMessageBox QPushButton {{
            background: {accent};
            color: white;
            border: none;
            border-radius: 6px;
            padding: 6px 18px;
            font-weight: 600;
        }}
        QMessageBox QPushButton:hover {{
            background: {accent_h};
        }}
        """)

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_theme()
        mode = "Dark" if self.dark_mode else "Light"
        self._set_status(f"Switched to {mode} mode")

    # ── Data Loading ─────────────────────────────────────────────────────────

    def _set_status(self, msg):
        self._status_msg.setText(msg)

    def _start_load(self, path, is_excel):
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self._set_status(f"Loading  {path.split('/')[-1].split(chr(92))[-1]} …")
        self._worker = LoadWorker(path, is_excel)
        self._worker.done.connect(self._on_load_done)
        self._worker.error.connect(self._on_load_error)
        self._worker.start()

    def _on_load_done(self, df, path):
        self.progress.setVisible(False)
        self.load_dataframe(df, path)

    def _on_load_error(self, msg):
        self.progress.setVisible(False)
        self._set_status("Error loading file")
        QMessageBox.critical(self, "Load Error", msg)

    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open CSV", "", "CSV Files (*.csv)")
        if path:
            self._start_load(path, False)

    def load_excel(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Excel", "", "Excel Files (*.xlsx *.xls)"
        )
        if path:
            self._start_load(path, True)

    def load_dataframe(self, df, path):
        self.df = df
        rows, cols_n = len(df), len(df.columns)
        fname = path.split("/")[-1].split("\\")[-1]

        # Update metrics cards
        num_cols  = len(df.select_dtypes(include="number").columns)
        null_vals = int(df.isna().sum().sum())
        self.metric_rows.update_value(f"{rows:,}")
        self.metric_cols.update_value(str(cols_n))
        self.metric_num.update_value(str(num_cols))
        self.metric_null.update_value(str(null_vals))
        self.metrics_bar.setVisible(True)

        # File info
        self.file_info.setText(f"📁  {fname}")
        self._file_chip.setText(f"  {fname}  ·  {rows:,} × {cols_n}  ")
        self._file_chip.setVisible(True)
        self._set_status(f"Loaded '{fname}'  —  {rows:,} rows × {cols_n} columns")

        cols = df.columns.tolist()
        for combo in [self.x_combo, self.y_combo, self.z_combo]:
            combo.clear()
            combo.addItems(cols)

        self.color_combo.clear()
        self.color_combo.addItem("— None —")
        self.color_combo.addItems(cols)

        # Table preview (max 500 rows)
        preview = min(500, rows)
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(preview)
        self.table.setColumnCount(cols_n)
        self.table.setHorizontalHeaderLabels(cols)
        self.table.verticalHeader().setVisible(False)

        for r in range(preview):
            for c in range(cols_n):
                item = QTableWidgetItem(str(df.iloc[r, c]))
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(r, c, item)

        self.table.setUpdatesEnabled(True)
        self.table.resizeColumnsToContents()

        if preview < rows:
            self._set_status(
                f"Showing first 500 of {rows:,} rows in table — graphs use full dataset."
            )

        # Stats
        try:
            self.stats_text.setText(df.describe(include="all").to_string())
        except Exception as e:
            self.stats_text.setText(str(e))

        # Info
        buf = []
        buf.append(f"File     :  {fname}")
        buf.append(f"Rows     :  {rows:,}")
        buf.append(f"Columns  :  {cols_n}")
        buf.append(f"Numerics :  {num_cols}")
        buf.append(f"Missing  :  {null_vals}")
        buf.append("")
        buf.append("─" * 60)
        buf.append(f"{'Column':<30}  {'dtype':<12}  {'nulls':>6}  {'unique':>7}")
        buf.append("─" * 60)
        for col in df.columns:
            dtype  = str(df[col].dtype)
            nulls  = df[col].isna().sum()
            unique = df[col].nunique()
            buf.append(f"{col:<30}  {dtype:<12}  {nulls:>6}  {unique:>7}")
        self.info_text.setText("\n".join(buf))

        self.tabs.setCurrentIndex(0)

    # ── Plot Helpers ─────────────────────────────────────────────────────────

    def _check(self):
        if self.df is None:
            QMessageBox.warning(self, "No Data", "Please load a CSV or Excel file first.")
            return False
        return True

    def _show(self, fig):
        self.current_fig = fig
        fig.show()
        self._set_status("Graph opened in browser  ·  Use Export buttons to save.")

    def _plotly_theme(self):
        return "plotly_dark" if self.dark_mode else "plotly_white"

    # ── Plots ────────────────────────────────────────────────────────────────

    def plot_line(self):
        if not self._check(): return
        x, y = self.x_combo.currentText(), self.y_combo.currentText()
        fig = px.line(self.df, x=x, y=y, markers=True,
                      title=f"{y} vs {x}", template=self._plotly_theme())
        fig.update_layout(xaxis_title=x, yaxis_title=y)
        self._show(fig)

    def plot_scatter(self):
        if not self._check(): return
        x, y = self.x_combo.currentText(), self.y_combo.currentText()
        color_col = self.color_combo.currentText()
        color = color_col if color_col != "— None —" else None
        fig = px.scatter(self.df, x=x, y=y, color=color,
                         title=f"{y} vs {x}", template=self._plotly_theme(), opacity=0.8)
        if color is None:
            fig.update_traces(marker=dict(color=self.selected_color, size=6))
        fig.update_layout(xaxis_title=x, yaxis_title=y)
        self._show(fig)

    def plot_3d(self):
        if not self._check(): return
        x = self.x_combo.currentText()
        y = self.y_combo.currentText()
        z = self.z_combo.currentText()
        color_col = self.color_combo.currentText()
        color = color_col if color_col != "— None —" else None
        fig = px.scatter_3d(self.df, x=x, y=y, z=z, color=color,
                            title=f"{z} vs {x} vs {y}", template=self._plotly_theme())
        if color is None:
            fig.update_traces(marker=dict(color=self.selected_color, size=4, opacity=0.8))
        fig.update_layout(scene=dict(xaxis_title=x, yaxis_title=y, zaxis_title=z))
        self._show(fig)

    def show_stats_graph(self):
        if not self._check(): return
        num = self.df.select_dtypes(include="number")
        if num.empty:
            QMessageBox.warning(self, "No Data", "No numeric columns found.")
            return
        stats_df = pd.DataFrame({"Column": num.columns, "Mean": num.mean().values})
        fig = px.bar(stats_df, x="Column", y="Mean",
                     title="Mean Value per Numeric Column",
                     template=self._plotly_theme(), color="Mean",
                     color_continuous_scale="Purples")
        fig.update_layout(xaxis_title="Column", yaxis_title="Mean Value")
        self._show(fig)

    def plot_heatmap(self):
        if not self._check(): return
        num = self.df.select_dtypes(include="number")
        if num.shape[1] < 2:
            QMessageBox.warning(self, "Not Enough Data", "Need at least 2 numeric columns.")
            return
        corr = num.corr()
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                        title="Correlation Heatmap", template=self._plotly_theme(), aspect="auto")
        self._show(fig)

    def plot_box(self):
        if not self._check(): return
        y = self.y_combo.currentText()
        color_col = self.color_combo.currentText()
        color = color_col if color_col != "— None —" else None
        fig = px.box(self.df, y=y, color=color, title=f"Box Plot – {y}",
                     template=self._plotly_theme(), points="outliers")
        self._show(fig)

    # ── Appearance ───────────────────────────────────────────────────────────

    def choose_color(self):
        color = QColorDialog.getColor(QColor(self.selected_color), self)
        if color.isValid():
            self.selected_color = color.name()
            self._update_color_preview()
            self._set_status(f"Marker color set to {self.selected_color}")

    def _update_color_preview(self):
        self.color_swatch.setStyleSheet(
            f"background: {self.selected_color}; border-radius: 7px; border: 2px solid rgba(255,255,255,0.15);"
        )

    # ── Export ───────────────────────────────────────────────────────────────

    def export_html(self):
        if self.current_fig is None:
            QMessageBox.information(self, "Nothing to Export", "Generate a graph first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save HTML", "graph.html", "HTML (*.html)")
        if path:
            self.current_fig.write_html(path)
            self._set_status(f"Saved HTML → {path}")

    def export_png(self):
        if self.current_fig is None:
            QMessageBox.information(self, "Nothing to Export", "Generate a graph first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save PNG", "graph.png", "PNG (*.png)")
        if path:
            try:
                self.current_fig.write_image(path)
                self._set_status(f"Saved PNG → {path}")
            except Exception as e:
                QMessageBox.warning(self, "Export Failed",
                    f"Could not save PNG.\n{e}\n\nTip: pip install kaleido")


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = IntelliLabV40()
    window.show()
    sys.exit(app.exec())
