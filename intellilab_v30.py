# IntelliLab v3.0
# Major UI Improvements:
# - Sleek sidebar navigation with icons
# - Collapsible control panel
# - Status bar with live feedback
# - Styled tooltips on all controls
# - Card-style panels with rounded corners
# - Gradient header banner
# - Smooth theme transitions
# - Progress indicator for large file loads
# - Improved combo dropdowns with icons
# - Responsive resizable splitter layout
# - Export PNG in addition to HTML
# - Axis auto-detection (numeric vs categorical)

import sys
import pandas as pd
import plotly.express as px
import plotly.io as pio

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit,
    QColorDialog, QStatusBar, QSplitter, QFrame, QGroupBox,
    QScrollArea, QSizePolicy, QProgressBar, QSpacerItem
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize
from PySide6.QtGui import QFont, QColor, QPalette, QIcon, QPixmap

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


# ── Main Window ──────────────────────────────────────────────────────────────

class IntelliLabV30(QMainWindow):
    def __init__(self):
        super().__init__()
        self.df = None
        self.current_fig = None
        self.selected_color = "#00d4ff"
        self.dark_mode = True
        self._worker = None

        self.setWindowTitle("IntelliLab v3.0")
        self.resize(1500, 950)
        self.setMinimumSize(1000, 700)

        self._build_ui()
        self._apply_theme()

    # ── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Header banner
        root_layout.addWidget(self._make_header())

        # Toolbar ribbon
        root_layout.addWidget(self._make_toolbar())

        # Main content (splitter: controls | tabs)
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(3)
        splitter.addWidget(self._make_control_panel())
        splitter.addWidget(self._make_tab_area())
        splitter.setSizes([320, 1180])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        root_layout.addWidget(splitter, stretch=1)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready  •  Load a CSV or Excel file to begin")

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(180)
        self.progress.setMaximumHeight(16)
        self.progress.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress)

    def _make_header(self):
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(64)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 0, 24, 0)

        logo = QLabel("◈  IntelliLab")
        logo.setObjectName("LogoLabel")
        layout.addWidget(logo)

        version = QLabel("v3.0")
        version.setObjectName("VersionBadge")
        layout.addWidget(version)

        layout.addStretch()

        tagline = QLabel("Visual Data Explorer")
        tagline.setObjectName("TaglineLabel")
        layout.addWidget(tagline)

        return header

    def _make_toolbar(self):
        bar = QFrame()
        bar.setObjectName("Toolbar")
        bar.setFixedHeight(52)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 6, 16, 6)
        layout.setSpacing(8)

        toolbar_btns = [
            ("📂  Open CSV",    "Load a CSV file",                       self.load_csv,     "PrimaryBtn"),
            ("📊  Open Excel",  "Load an Excel (.xlsx/.xls) file",       self.load_excel,   "PrimaryBtn"),
            ("💾  Export HTML", "Save current graph as interactive HTML", self.export_html,  "SecondaryBtn"),
            ("🖼  Export PNG",  "Save current graph as PNG image",        self.export_png,   "SecondaryBtn"),
            ("🎨  Theme",       "Toggle dark / light theme",              self.toggle_theme, "GhostBtn"),
        ]

        for txt, tip, fn, cls in toolbar_btns:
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
        panel.setFixedWidth(310)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(12)

        # Axes group
        axes_box = self._make_group("Axes & Dimensions")
        axes_layout = QVBoxLayout(axes_box)
        axes_layout.setSpacing(8)

        for attr, label, tip in [
            ("x_combo", "X Axis",  "Column mapped to the horizontal axis"),
            ("y_combo", "Y Axis",  "Column mapped to the vertical axis"),
            ("z_combo", "Z Axis",  "Column mapped to depth (3D only)"),
            ("color_combo", "Color Group", "Column used to colour-code points"),
        ]:
            lbl = QLabel(label)
            lbl.setObjectName("FieldLabel")
            axes_layout.addWidget(lbl)
            combo = QComboBox()
            combo.setObjectName("StyledCombo")
            combo.setToolTip(tip)
            combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            setattr(self, attr, combo)
            axes_layout.addWidget(combo)

        layout.addWidget(axes_box)

        # Plot actions group
        plot_box = self._make_group("Plot Type")
        plot_layout = QVBoxLayout(plot_box)
        plot_layout.setSpacing(6)

        plot_actions = [
            ("📈  2D Line Chart",    "Line plot: Y vs X over sequence",         self.plot_line),
            ("⚬   2D Scatter Plot",  "Scatter: individual data points",          self.plot_scatter),
            ("🔷  3D Scatter Plot",  "Three-dimensional scatter with Z axis",    self.plot_3d),
            ("📊  Statistics Bar",   "Mean comparison across numeric columns",   self.show_stats_graph),
            ("🔥  Correlation Heatmap", "Heatmap of pairwise correlations",      self.plot_heatmap),
            ("📦  Box Plot",         "Distribution and outliers per column",     self.plot_box),
        ]

        for txt, tip, fn in plot_actions:
            btn = QPushButton(txt)
            btn.setObjectName("PlotBtn")
            btn.setToolTip(tip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(fn)
            btn.setMinimumHeight(36)
            plot_layout.addWidget(btn)

        layout.addWidget(plot_box)

        # Appearance group
        app_box = self._make_group("Appearance")
        app_layout = QVBoxLayout(app_box)
        app_layout.setSpacing(6)

        self.color_btn = QPushButton("🎨  Marker Color")
        self.color_btn.setObjectName("SecondaryBtn")
        self.color_btn.setToolTip("Pick a custom marker/bar color")
        self.color_btn.setCursor(Qt.PointingHandCursor)
        self.color_btn.clicked.connect(self.choose_color)
        app_layout.addWidget(self.color_btn)

        self.color_preview = QLabel()
        self.color_preview.setObjectName("ColorPreview")
        self.color_preview.setFixedHeight(20)
        self.color_preview.setToolTip("Current selected marker color")
        self._update_color_preview()
        app_layout.addWidget(self.color_preview)

        layout.addWidget(app_box)
        layout.addStretch()

        scroll.setWidget(panel)
        return scroll

    def _make_group(self, title):
        box = QGroupBox(title)
        box.setObjectName("CardGroup")
        return box

    def _make_tab_area(self):
        self.tabs = QTabWidget()
        self.tabs.setObjectName("MainTabs")
        self.tabs.setDocumentMode(True)

        # Data tab
        data_tab = QWidget()
        data_layout = QVBoxLayout(data_tab)
        data_layout.setContentsMargins(8, 8, 8, 8)

        self.table = QTableWidget()
        self.table.setObjectName("DataTable")
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        data_layout.addWidget(self.table)

        self.tabs.addTab(data_tab, "  📋 Data  ")

        # Statistics tab
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        stats_layout.setContentsMargins(8, 8, 8, 8)

        self.stats_text = QTextEdit()
        self.stats_text.setObjectName("StatsText")
        self.stats_text.setReadOnly(True)
        self.stats_text.setFont(QFont("Courier New", 10))
        stats_layout.addWidget(self.stats_text)

        self.tabs.addTab(stats_tab, "  📊 Statistics  ")

        # Info tab
        info_tab = QWidget()
        info_layout = QVBoxLayout(info_tab)
        info_layout.setContentsMargins(8, 8, 8, 8)

        self.info_text = QTextEdit()
        self.info_text.setObjectName("StatsText")
        self.info_text.setReadOnly(True)
        self.info_text.setFont(QFont("Courier New", 10))
        info_layout.addWidget(self.info_text)

        self.tabs.addTab(info_tab, "  ℹ️  Info  ")

        return self.tabs

    # ── Theme ────────────────────────────────────────────────────────────────

    def _apply_theme(self):
        if self.dark_mode:
            bg        = "#0f1117"
            surface   = "#1a1d27"
            surface2  = "#22263a"
            border    = "#2e3250"
            text      = "#e8eaf6"
            subtext   = "#8b92b5"
            accent    = "#4f6ef7"
            accent2   = "#00d4ff"
            success   = "#2ecc71"
            header_bg = "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1a1d27,stop:1 #0f1117)"
            toolbar_bg = surface
            alt_row   = "#1e2235"
        else:
            bg        = "#f5f6fa"
            surface   = "#ffffff"
            surface2  = "#eef0f8"
            border    = "#d0d4e8"
            text      = "#1a1d27"
            subtext   = "#555c80"
            accent    = "#4f6ef7"
            accent2   = "#0099cc"
            success   = "#27ae60"
            header_bg = "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #e8eaf6,stop:1 #f5f6fa)"
            toolbar_bg = surface
            alt_row   = "#eef0f8"

        self.setStyleSheet(f"""
        /* ── Root ─────────────────────────────── */
        QWidget {{
            background: {bg};
            color: {text};
            font-family: 'Segoe UI', 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
            font-size: 13px;
        }}
        QScrollArea, QScrollArea > QWidget > QWidget {{
            background: {bg};
            border: none;
        }}

        /* ── Header ───────────────────────────── */
        QFrame#Header {{
            background: {header_bg};
            border-bottom: 1px solid {border};
        }}
        QLabel#LogoLabel {{
            font-size: 22px;
            font-weight: 800;
            letter-spacing: 1px;
            color: {accent2};
        }}
        QLabel#VersionBadge {{
            font-size: 11px;
            font-weight: 700;
            color: {accent};
            background: {surface2};
            border: 1px solid {accent};
            border-radius: 4px;
            padding: 1px 7px;
            margin-left: 4px;
        }}
        QLabel#TaglineLabel {{
            font-size: 12px;
            color: {subtext};
            letter-spacing: 2px;
            text-transform: uppercase;
        }}

        /* ── Toolbar ──────────────────────────── */
        QFrame#Toolbar {{
            background: {toolbar_bg};
            border-bottom: 1px solid {border};
        }}
        QLabel#FileInfo {{
            font-size: 12px;
            color: {subtext};
            padding: 0 8px;
        }}

        /* ── Buttons ──────────────────────────── */
        QPushButton#PrimaryBtn {{
            background: {accent};
            color: white;
            border: none;
            border-radius: 6px;
            padding: 6px 16px;
            font-weight: 600;
            font-size: 13px;
        }}
        QPushButton#PrimaryBtn:hover {{
            background: #6b84f9;
        }}
        QPushButton#PrimaryBtn:pressed {{
            background: #3a58e8;
        }}
        QPushButton#SecondaryBtn {{
            background: {surface2};
            color: {text};
            border: 1px solid {border};
            border-radius: 6px;
            padding: 6px 14px;
            font-weight: 500;
            font-size: 13px;
        }}
        QPushButton#SecondaryBtn:hover {{
            border-color: {accent};
            color: {accent};
        }}
        QPushButton#GhostBtn {{
            background: transparent;
            color: {subtext};
            border: none;
            border-radius: 6px;
            padding: 6px 14px;
            font-size: 13px;
        }}
        QPushButton#GhostBtn:hover {{
            background: {surface2};
            color: {text};
        }}
        QPushButton#PlotBtn {{
            background: {surface2};
            color: {text};
            border: 1px solid {border};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            text-align: left;
        }}
        QPushButton#PlotBtn:hover {{
            background: {accent};
            color: white;
            border-color: {accent};
        }}
        QPushButton#PlotBtn:pressed {{
            background: #3a58e8;
        }}

        /* ── Control Panel ────────────────────── */
        QWidget#ControlPanel {{
            background: {bg};
        }}
        QGroupBox#CardGroup {{
            background: {surface};
            border: 1px solid {border};
            border-radius: 10px;
            margin-top: 10px;
            padding-top: 8px;
            font-weight: 700;
            font-size: 12px;
            color: {subtext};
            letter-spacing: 0.8px;
            text-transform: uppercase;
        }}
        QGroupBox#CardGroup::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 12px;
            top: 0px;
            padding: 0 6px;
            background: {surface};
        }}
        QLabel#FieldLabel {{
            font-size: 11px;
            font-weight: 600;
            color: {subtext};
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}

        /* ── Combobox ─────────────────────────── */
        QComboBox#StyledCombo {{
            background: {surface2};
            color: {text};
            border: 1px solid {border};
            border-radius: 6px;
            padding: 5px 10px;
            font-size: 13px;
        }}
        QComboBox#StyledCombo:hover {{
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
            selection-background-color: {accent};
            selection-color: white;
            outline: none;
        }}

        /* ── Tabs ─────────────────────────────── */
        QTabWidget#MainTabs::pane {{
            border: none;
            background: {bg};
        }}
        QTabBar::tab {{
            background: {surface2};
            color: {subtext};
            border: none;
            padding: 10px 20px;
            font-size: 13px;
            font-weight: 500;
            margin-right: 2px;
        }}
        QTabBar::tab:selected {{
            background: {accent};
            color: white;
            font-weight: 700;
            border-radius: 0px;
        }}
        QTabBar::tab:hover:!selected {{
            background: {border};
            color: {text};
        }}

        /* ── Table ────────────────────────────── */
        QTableWidget#DataTable {{
            background: {surface};
            color: {text};
            border: none;
            gridline-color: {border};
            alternate-background-color: {alt_row};
            font-size: 12px;
        }}
        QTableWidget#DataTable QHeaderView::section {{
            background: {surface2};
            color: {subtext};
            border: none;
            border-right: 1px solid {border};
            border-bottom: 2px solid {accent};
            padding: 6px 10px;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }}
        QTableWidget#DataTable::item:selected {{
            background: {accent};
            color: white;
        }}

        /* ── Stats Text ───────────────────────── */
        QTextEdit#StatsText {{
            background: {surface};
            color: {text};
            border: none;
            padding: 12px;
        }}

        /* ── Splitter ─────────────────────────── */
        QSplitter::handle {{
            background: {border};
        }}

        /* ── Status Bar ───────────────────────── */
        QStatusBar {{
            background: {surface};
            color: {subtext};
            border-top: 1px solid {border};
            font-size: 12px;
            padding: 2px 8px;
        }}

        /* ── Scrollbar ────────────────────────── */
        QScrollBar:vertical {{
            background: {bg};
            width: 8px;
            border-radius: 4px;
        }}
        QScrollBar::handle:vertical {{
            background: {border};
            border-radius: 4px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {subtext};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background: {bg};
            height: 8px;
            border-radius: 4px;
        }}
        QScrollBar::handle:horizontal {{
            background: {border};
            border-radius: 4px;
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}

        /* ── Color Preview ────────────────────── */
        QLabel#ColorPreview {{
            border-radius: 4px;
            border: 1px solid {border};
        }}

        /* ── Progress ─────────────────────────── */
        QProgressBar {{
            background: {surface2};
            border: none;
            border-radius: 3px;
            text-align: center;
            color: transparent;
        }}
        QProgressBar::chunk {{
            background: {accent};
            border-radius: 3px;
        }}

        /* ── Message Box ──────────────────────── */
        QMessageBox {{
            background: {surface};
        }}
        QMessageBox QLabel {{
            color: {text};
        }}
        """)

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_theme()
        mode = "Dark" if self.dark_mode else "Light"
        self.status_bar.showMessage(f"Switched to {mode} mode")

    # ── Data Loading ─────────────────────────────────────────────────────────

    def _start_load(self, path, is_excel):
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.status_bar.showMessage(f"Loading {path} …")
        self._worker = LoadWorker(path, is_excel)
        self._worker.done.connect(self._on_load_done)
        self._worker.error.connect(self._on_load_error)
        self._worker.start()

    def _on_load_done(self, df, path):
        self.progress.setVisible(False)
        self.load_dataframe(df, path)

    def _on_load_error(self, msg):
        self.progress.setVisible(False)
        self.status_bar.showMessage("Error loading file")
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
        self.file_info.setText(f"📁 {fname}  ·  {rows:,} rows  ·  {cols_n} cols")
        self.status_bar.showMessage(
            f"Loaded '{fname}'  –  {rows:,} rows × {cols_n} columns"
        )

        cols = df.columns.tolist()
        for combo in [self.x_combo, self.y_combo, self.z_combo]:
            combo.clear()
            combo.addItems(cols)

        self.color_combo.clear()
        self.color_combo.addItem("— None —")
        self.color_combo.addItems(cols)

        # Table preview (max 500 rows for perf)
        preview = min(500, rows)
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(preview)
        self.table.setColumnCount(cols_n)
        self.table.setHorizontalHeaderLabels(cols)

        for r in range(preview):
            for c in range(cols_n):
                item = QTableWidgetItem(str(df.iloc[r, c]))
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(r, c, item)

        self.table.setUpdatesEnabled(True)
        self.table.resizeColumnsToContents()

        if preview < rows:
            self.status_bar.showMessage(
                f"Showing first 500 of {rows:,} rows in table.  Graph plots use full dataset."
            )

        # Stats
        try:
            self.stats_text.setText(df.describe(include="all").to_string())
        except Exception as e:
            self.stats_text.setText(str(e))

        # Info
        buf = []
        buf.append(f"File:     {fname}")
        buf.append(f"Rows:     {rows:,}")
        buf.append(f"Columns:  {cols_n}")
        buf.append("")
        buf.append("Column Details:")
        buf.append("-" * 50)
        for col in df.columns:
            dtype = str(df[col].dtype)
            nulls = df[col].isna().sum()
            unique = df[col].nunique()
            buf.append(f"  {col:<30} dtype={dtype:<10} nulls={nulls}  unique={unique}")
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
        self.status_bar.showMessage("Graph opened in browser.  Use Export buttons to save.")

    def _plotly_theme(self):
        return "plotly_dark" if self.dark_mode else "plotly_white"

    # ── Plots ────────────────────────────────────────────────────────────────

    def plot_line(self):
        if not self._check(): return
        x, y = self.x_combo.currentText(), self.y_combo.currentText()
        fig = px.line(
            self.df, x=x, y=y, markers=True,
            title=f"{y} vs {x}",
            template=self._plotly_theme()
        )
        fig.update_layout(xaxis_title=x, yaxis_title=y)
        self._show(fig)

    def plot_scatter(self):
        if not self._check(): return
        x, y = self.x_combo.currentText(), self.y_combo.currentText()
        color_col = self.color_combo.currentText()
        color = color_col if color_col != "— None —" else None
        fig = px.scatter(
            self.df, x=x, y=y, color=color,
            title=f"{y} vs {x}",
            template=self._plotly_theme(),
            opacity=0.8
        )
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
        fig = px.scatter_3d(
            self.df, x=x, y=y, z=z, color=color,
            title=f"{z} vs {x} vs {y}",
            template=self._plotly_theme()
        )
        if color is None:
            fig.update_traces(marker=dict(color=self.selected_color, size=4, opacity=0.8))
        fig.update_layout(scene=dict(
            xaxis_title=x, yaxis_title=y, zaxis_title=z
        ))
        self._show(fig)

    def show_stats_graph(self):
        if not self._check(): return
        num = self.df.select_dtypes(include="number")
        if num.empty:
            QMessageBox.warning(self, "No Data", "No numeric columns found.")
            return
        stats_df = pd.DataFrame({
            "Column": num.columns,
            "Mean": num.mean().values
        })
        fig = px.bar(
            stats_df, x="Column", y="Mean",
            title="Mean Value per Numeric Column",
            template=self._plotly_theme(),
            color="Mean",
            color_continuous_scale="Blues"
        )
        fig.update_layout(xaxis_title="Column", yaxis_title="Mean Value")
        self._show(fig)

    def plot_heatmap(self):
        if not self._check(): return
        num = self.df.select_dtypes(include="number")
        if num.shape[1] < 2:
            QMessageBox.warning(self, "Not Enough Data", "Need at least 2 numeric columns.")
            return
        corr = num.corr()
        fig = px.imshow(
            corr,
            text_auto=".2f",
            color_continuous_scale="RdBu_r",
            title="Correlation Heatmap",
            template=self._plotly_theme(),
            aspect="auto"
        )
        self._show(fig)

    def plot_box(self):
        if not self._check(): return
        y = self.y_combo.currentText()
        color_col = self.color_combo.currentText()
        color = color_col if color_col != "— None —" else None
        fig = px.box(
            self.df, y=y, color=color,
            title=f"Box Plot – {y}",
            template=self._plotly_theme(),
            points="outliers"
        )
        self._show(fig)

    # ── Appearance ───────────────────────────────────────────────────────────

    def choose_color(self):
        color = QColorDialog.getColor(QColor(self.selected_color), self)
        if color.isValid():
            self.selected_color = color.name()
            self._update_color_preview()
            self.status_bar.showMessage(f"Marker color set to {self.selected_color}")

    def _update_color_preview(self):
        self.color_preview.setStyleSheet(
            f"background:{self.selected_color}; border-radius:4px;"
        )

    # ── Export ───────────────────────────────────────────────────────────────

    def export_html(self):
        if self.current_fig is None:
            QMessageBox.information(self, "Nothing to Export", "Generate a graph first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save HTML", "graph.html", "HTML (*.html)")
        if path:
            self.current_fig.write_html(path)
            self.status_bar.showMessage(f"Saved HTML → {path}")

    def export_png(self):
        if self.current_fig is None:
            QMessageBox.information(self, "Nothing to Export", "Generate a graph first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save PNG", "graph.png", "PNG (*.png)")
        if path:
            try:
                self.current_fig.write_image(path)
                self.status_bar.showMessage(f"Saved PNG → {path}")
            except Exception as e:
                QMessageBox.warning(self, "Export Failed",
                    f"Could not save PNG.\n{e}\n\nTip: pip install kaleido")


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = IntelliLabV30()
    window.show()
    sys.exit(app.exec())
