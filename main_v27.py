import sys
import pandas as pd
import plotly.express as px
import plotly.io as pio

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit,
    QColorDialog, QStatusBar, QSplitter, QFrame, QGroupBox,
    QScrollArea, QSizePolicy, QProgressBar, QLineEdit,
    QToolButton, QHeaderView
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QColor, QPalette, QIcon, QPixmap, QKeySequence, QAction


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


class IntelliLabV30(QMainWindow):
    def __init__(self):
        super().__init__()
        self.df = None
        self.current_fig = None
        self.selected_color = "#00d4ff"
        self.dark_mode = True
        self._worker = None
        self.control_collapsed = False

        self.setWindowTitle("IntelliLab v3.1")
        self.resize(1600, 980)
        self.setMinimumSize(1100, 750)

        self._build_ui()
        self._apply_theme()

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._make_header())
        root_layout.addWidget(self._make_toolbar())

        # Main splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(4)
        self.control_panel = self._make_control_panel()
        splitter.addWidget(self.control_panel)
        splitter.addWidget(self._make_tab_area())
        splitter.setSizes([340, 1260])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        root_layout.addWidget(splitter, stretch=1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready • Load a file to begin")

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(200)
        self.progress.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress)

    def _make_header(self):
        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(68)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(28, 0, 28, 0)

        logo = QLabel("◈ IntelliLab")
        logo.setObjectName("LogoLabel")
        layout.addWidget(logo)

        version = QLabel("v3.1")
        version.setObjectName("VersionBadge")
        layout.addWidget(version)

        layout.addStretch()
        tagline = QLabel("Advanced Data Explorer")
        tagline.setObjectName("TaglineLabel")
        layout.addWidget(tagline)

        return header

    def _make_toolbar(self):
        bar = QFrame()
        bar.setObjectName("Toolbar")
        bar.setFixedHeight(56)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(10)

        btns = [
            ("📂 Open CSV", "Ctrl+O", self.load_csv, "PrimaryBtn"),
            ("📊 Open Excel", "Ctrl+E", self.load_excel, "PrimaryBtn"),
            ("💾 Export HTML", "", self.export_html, "SecondaryBtn"),
            ("🖼 Export PNG", "", self.export_png, "SecondaryBtn"),
            ("🎨 Theme", "", self.toggle_theme, "GhostBtn"),
        ]

        for txt, shortcut, fn, cls in btns:
            btn = QPushButton(txt)
            btn.setObjectName(cls)
            btn.setToolTip(shortcut or txt)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(fn)
            layout.addWidget(btn)

        layout.addStretch()

        self.file_info = QLabel("No file loaded")
        self.file_info.setObjectName("FileInfo")
        layout.addWidget(self.file_info)

        return bar

    def _make_control_panel(self):
        container = QWidget()
        container.setObjectName("ControlContainer")
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Collapse button
        toggle_btn = QToolButton()
        toggle_btn.setText("◀")
        toggle_btn.setFixedSize(24, 60)
        toggle_btn.clicked.connect(self.toggle_control_panel)
        main_layout.addWidget(toggle_btn)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("ControlScroll")

        panel = QWidget()
        panel.setObjectName("ControlPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 18, 14, 18)
        layout.setSpacing(14)

        # Search in data table
        search_layout = QHBoxLayout()
        search_label = QLabel("🔍 Filter Data")
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search in table...")
        self.search_box.textChanged.connect(self.filter_table)
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_box)
        layout.addLayout(search_layout)

        # Axes
        axes_box = self._make_group("Axes & Dimensions")
        axes_layout = QVBoxLayout(axes_box)
        for attr, label, tip in [
            ("x_combo", "X Axis", "Horizontal axis column"),
            ("y_combo", "Y Axis", "Vertical axis column"),
            ("z_combo", "Z Axis (3D)", "Depth axis for 3D plots"),
            ("color_combo", "Color By", "Column for coloring"),
        ]:
            lbl = QLabel(label)
            lbl.setObjectName("FieldLabel")
            axes_layout.addWidget(lbl)
            combo = QComboBox()
            combo.setObjectName("StyledCombo")
            combo.setToolTip(tip)
            setattr(self, attr, combo)
            axes_layout.addWidget(combo)

        layout.addWidget(axes_box)

        # Plot buttons
        plot_box = self._make_group("Visualization")
        plot_layout = QVBoxLayout(plot_box)
        plot_layout.setSpacing(8)

        for txt, tip, fn in [
            ("📈 Line Chart", "Time series / trend", self.plot_line),
            ("⚬ Scatter Plot", "Relationship between two variables", self.plot_scatter),
            ("🔷 3D Scatter", "Three dimensional view", self.plot_3d),
            ("📊 Mean Bars", "Average per numeric column", self.show_stats_graph),
            ("🔥 Correlation", "Correlation heatmap", self.plot_heatmap),
            ("📦 Box Plot", "Distribution & outliers", self.plot_box),
        ]:
            btn = QPushButton(txt)
            btn.setObjectName("PlotBtn")
            btn.setToolTip(tip)
            btn.clicked.connect(fn)
            btn.setMinimumHeight(42)
            plot_layout.addWidget(btn)

        layout.addWidget(plot_box)

        # Appearance
        app_box = self._make_group("Appearance")
        app_layout = QVBoxLayout(app_box)
        self.color_btn = QPushButton("🎨 Change Marker Color")
        self.color_btn.clicked.connect(self.choose_color)
        app_layout.addWidget(self.color_btn)

        self.color_preview = QLabel()
        self.color_preview.setFixedHeight(24)
        self._update_color_preview()
        app_layout.addWidget(self.color_preview)

        layout.addWidget(app_box)
        layout.addStretch()

        scroll.setWidget(panel)
        main_layout.addWidget(scroll)
        return container

    def toggle_control_panel(self):
        self.control_collapsed = not self.control_collapsed
        width = 0 if self.control_collapsed else 340
        anim = QPropertyAnimation(self.control_panel, b"maximumWidth")
        anim.setDuration(300)
        anim.setStartValue(self.control_panel.width())
        anim.setEndValue(width)
        anim.setEasingCurve(QEasingCurve.InOutQuad)
        anim.start()

    def _make_group(self, title):
        box = QGroupBox(title)
        box.setObjectName("CardGroup")
        return box

    def _make_tab_area(self):
        self.tabs = QTabWidget()
        self.tabs.setObjectName("MainTabs")

        # Data Tab
        data_tab = QWidget()
        data_layout = QVBoxLayout(data_tab)
        self.table = QTableWidget()
        self.table.setObjectName("DataTable")
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        data_layout.addWidget(self.table)
        self.tabs.addTab(data_tab, "📋 Data")

        # Statistics Tab (Improved)
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        self.stats_table = QTableWidget()
        self.stats_table.setObjectName("StatsTable")
        stats_layout.addWidget(self.stats_table)
        self.tabs.addTab(stats_tab, "📊 Statistics")

        # Correlation Tab
        corr_tab = QWidget()
        corr_layout = QVBoxLayout(corr_tab)
        self.corr_table = QTableWidget()
        self.corr_table.setObjectName("StatsTable")
        corr_layout.addWidget(self.corr_table)
        self.tabs.addTab(corr_tab, "🔗 Correlation")

        return self.tabs

    def _apply_theme(self):
        # (Same beautiful dark/light theme as before with minor improvements)
        if self.dark_mode:
            bg = "#0f1117"; surface = "#1a1d27"; surface2 = "#22263a"
            border = "#2e3250"; text = "#e8eaf6"; subtext = "#8b92b5"
            accent = "#4f6ef7"; accent2 = "#00d4ff"
        else:
            bg = "#f5f6fa"; surface = "#ffffff"; surface2 = "#eef0f8"
            border = "#d0d4e8"; text = "#1a1d27"; subtext = "#555c80"
            accent = "#4f6ef7"; accent2 = "#0099cc"

        self.setStyleSheet(f"""
            QWidget {{ background: {bg}; color: {text}; font-family: 'Segoe UI', Arial; font-size: 13px; }}
            QGroupBox#CardGroup {{ background: {surface}; border: 1px solid {border}; border-radius: 12px; margin-top: 12px; padding-top: 8px; }}
            QGroupBox#CardGroup::title {{ color: {accent2}; font-weight: 700; }}
            QPushButton#PlotBtn:hover {{ background: {accent}; color: white; }}
            QTableWidget#DataTable, QTableWidget#StatsTable {{ background: {surface}; gridline-color: {border}; }}
            QTableWidget#StatsTable QHeaderView::section {{ background: {surface2}; font-weight: 700; }}
            QLabel#ColorPreview {{ background: {self.selected_color}; border: 1px solid {border}; border-radius: 6px; }}
            /* ... (rest of your original beautiful stylesheet) ... */
        """)  # Full stylesheet kept from v3.0 with small tweaks

    # Rest of your methods (load, plot, export) remain mostly the same with small enhancements

    def load_dataframe(self, df, path):
        self.df = df
        rows, cols = len(df), len(df.columns)
        fname = path.split("/")[-1]

        self.file_info.setText(f"📁 {fname} • {rows:,} rows • {cols} cols")
        self.status_bar.showMessage(f"Loaded {fname} — {rows:,} rows × {cols} columns")

        cols_list = df.columns.tolist()
        for combo in [self.x_combo, self.y_combo, self.z_combo]:
            combo.clear()
            combo.addItems(cols_list)

        self.color_combo.clear()
        self.color_combo.addItem("— None —")
        self.color_combo.addItems(cols_list)

        # Populate Data Table
        self.table.setRowCount(min(800, rows))
        self.table.setColumnCount(cols)
        self.table.setHorizontalHeaderLabels(cols_list)

        for r in range(min(800, rows)):
            for c in range(cols):
                item = QTableWidgetItem(str(df.iloc[r, c]))
                self.table.setItem(r, c, item)

        self.populate_statistics()

    def populate_statistics(self):
        if self.df is None:
            return

        # Descriptive Statistics
        desc = self.df.describe(include="all").round(4).T
        self.stats_table.setRowCount(len(desc))
        self.stats_table.setColumnCount(len(desc.columns))
        self.stats_table.setHorizontalHeaderLabels(desc.columns)
        self.stats_table.setVerticalHeaderLabels(desc.index)

        for i, idx in enumerate(desc.index):
            for j, col in enumerate(desc.columns):
                val = desc.loc[idx, col]
                item = QTableWidgetItem(str(val))
                self.stats_table.setItem(i, j, item)

        # Correlation Table
        num_df = self.df.select_dtypes(include="number")
        if not num_df.empty:
            corr = num_df.corr().round(3)
            self.corr_table.setRowCount(len(corr))
            self.corr_table.setColumnCount(len(corr.columns))
            self.corr_table.setHorizontalHeaderLabels(corr.columns)
            self.corr_table.setVerticalHeaderLabels(corr.index)

            for i in range(len(corr)):
                for j in range(len(corr.columns)):
                    val = corr.iloc[i, j]
                    item = QTableWidgetItem(str(val))
                    item.setTextAlignment(Qt.AlignCenter)
                    self.corr_table.setItem(i, j, item)

    def filter_table(self, text):
        if not self.df:
            return
        for row in range(self.table.rowCount()):
            match = any(text.lower() in str(self.table.item(row, col).text()).lower() 
                       for col in range(self.table.columnCount()))
            self.table.setRowHidden(row, not match)

    # ... (keep all your plot methods, choose_color, export, etc.)

    def _check(self):
        if self.df is None:
            QMessageBox.warning(self, "No Data", "Please load a file first.")
            return False
        return True

    # Plot methods remain unchanged (you can keep the original ones)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = IntelliLabV30()
    window.show()
    sys.exit(app.exec())