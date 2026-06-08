
import sys
import pandas as pd
import plotly.express as px

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit, QColorDialog
)

class IntelliLabV23(QMainWindow):
    def __init__(self):
        super().__init__()

        self.df = None
        self.current_fig = None
        self.selected_color = "#3498db"
        self.dark_mode = True

        self.setWindowTitle("IntelliLab v2.3")
        self.resize(1200, 800)

        central = QWidget()
        self.setCentralWidget(central)
        self.main_layout = QVBoxLayout()

        title = QLabel("IntelliLab v2.3 - Data Analysis Platform")
        title.setStyleSheet("font-size:22px;font-weight:bold;")
        self.main_layout.addWidget(title)

        self.file_label = QLabel("No file loaded")
        self.main_layout.addWidget(self.file_label)

        top = QHBoxLayout()

        self.csv_btn = QPushButton("Open CSV")
        self.csv_btn.clicked.connect(self.load_csv)

        self.excel_btn = QPushButton("Open Excel")
        self.excel_btn.clicked.connect(self.load_excel)

        self.export_btn = QPushButton("Export HTML")
        self.export_btn.clicked.connect(self.export_graph)

        self.theme_btn = QPushButton("🌙 Toggle Theme")
        self.theme_btn.clicked.connect(self.toggle_theme)

        for b in [self.csv_btn, self.excel_btn, self.export_btn, self.theme_btn]:
            top.addWidget(b)

        self.main_layout.addLayout(top)

        self.tabs = QTabWidget()
        self.data_tab = QWidget()
        self.stats_tab = QWidget()

        self.tabs.addTab(self.data_tab, "Data")
        self.tabs.addTab(self.stats_tab, "Statistics")

        self.setup_data_tab()
        self.setup_stats_tab()

        self.main_layout.addWidget(self.tabs)

        central.setLayout(self.main_layout)

        self.apply_dark_theme()

    def setup_data_tab(self):
        layout = QVBoxLayout()

        self.table = QTableWidget()
        layout.addWidget(self.table)

        axis = QHBoxLayout()

        self.x_combo = QComboBox()
        self.y_combo = QComboBox()
        self.z_combo = QComboBox()
        self.color_combo = QComboBox()

        for text, combo in [
            ("X", self.x_combo),
            ("Y", self.y_combo),
            ("Z", self.z_combo),
            ("Color By", self.color_combo)
        ]:
            axis.addWidget(QLabel(text))
            axis.addWidget(combo)

        layout.addLayout(axis)

        buttons = QHBoxLayout()

        line_btn = QPushButton("2D Line")
        line_btn.clicked.connect(self.plot_line)

        scatter_btn = QPushButton("2D Scatter")
        scatter_btn.clicked.connect(self.plot_scatter)

        scatter3d_btn = QPushButton("3D Scatter")
        scatter3d_btn.clicked.connect(self.plot_3d)

        color_btn = QPushButton("Choose 3D Color")
        color_btn.clicked.connect(self.choose_color)

        stats_graph_btn = QPushButton("Statistics Graph")
        stats_graph_btn.clicked.connect(self.show_stats_graph)

        for b in [line_btn, scatter_btn, scatter3d_btn, color_btn, stats_graph_btn]:
            buttons.addWidget(b)

        layout.addLayout(buttons)
        self.data_tab.setLayout(layout)

    def setup_stats_tab(self):
        layout = QVBoxLayout()
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        layout.addWidget(self.stats_text)
        self.stats_tab.setLayout(layout)
    def apply_light_theme(self):
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                color: black;
            }

            QLabel {
                color: black;
                font-size: 12px;
                font-weight: bold;
            }

            QTableWidget {
                background-color: white;
                color: black;
            }

            QTextEdit {
                background-color: white;
                color: black;
            }

            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid gray;
                padding: 5px;
            }

            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 8px;
                border-radius: 5px;
            }

            QPushButton:hover {
                background-color: #45a049;
            }
        """)

   

    def apply_light_theme(self):
        self.setStyleSheet("""
        QMainWindow {background:white;}
        QLabel {color:black;}
        QTableWidget,QTextEdit,QComboBox {
            background:white;
            color:black;
        }
        QPushButton {
            background:#4CAF50;
            color:white;
            padding:8px;
            border-radius:5px;
        }
        """)

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        if self.dark_mode:
            self.apply_dark_theme()
        else:
            self.apply_light_theme()

    def load_dataframe(self, df, path):
        self.df = df
        self.file_label.setText(path)

        cols = df.columns.tolist()

        for combo in [self.x_combo, self.y_combo, self.z_combo]:
            combo.clear()
            combo.addItems(cols)

        self.color_combo.clear()
        self.color_combo.addItem("None")
        self.color_combo.addItems(cols)

        rows = min(100, len(df))
        self.table.setRowCount(rows)
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)

        for r in range(rows):
            for c in range(len(cols)):
                self.table.setItem(r, c, QTableWidgetItem(str(df.iloc[r, c])))

        self.table.resizeColumnsToContents()

        try:
            self.stats_text.setText(df.describe(include="all").to_string())
        except:
            self.stats_text.setText("Statistics unavailable")

    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "CSV", "", "CSV Files (*.csv)")
        if path:
            self.load_dataframe(pd.read_csv(path), path)

    def load_excel(self):
        path, _ = QFileDialog.getOpenFileName(self, "Excel", "", "Excel Files (*.xlsx *.xls)")
        if path:
            self.load_dataframe(pd.read_excel(path), path)

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.selected_color = color.name()

    def check_loaded(self):
        if self.df is None:
            QMessageBox.warning(self, "Warning", "Load a file first")
            return False
        return True

    def plot_line(self):
        if not self.check_loaded(): return
        self.current_fig = px.line(self.df, x=self.x_combo.currentText(),
                                   y=self.y_combo.currentText(), markers=True)
        self.current_fig.show()

    def plot_scatter(self):
        if not self.check_loaded(): return
        self.current_fig = px.scatter(self.df, x=self.x_combo.currentText(),
                                      y=self.y_combo.currentText())
        self.current_fig.show()

    def plot_3d(self):
        if not self.check_loaded(): return

        color_col = self.color_combo.currentText()

        fig = px.scatter_3d(
            self.df,
            x=self.x_combo.currentText(),
            y=self.y_combo.currentText(),
            z=self.z_combo.currentText(),
            color=color_col if color_col != "None" else None
        )

        if color_col == "None":
            fig.update_traces(marker=dict(size=8, color=self.selected_color, opacity=0.9))

        self.current_fig = fig
        fig.show()

    def show_stats_graph(self):
        if not self.check_loaded(): return

        numeric = self.df.select_dtypes(include="number")
        if numeric.empty:
            QMessageBox.warning(self, "Warning", "No numeric columns found")
            return

        stats_df = pd.DataFrame({
            "Column": numeric.columns,
            "Mean": numeric.mean().values
        })

        self.current_fig = px.bar(stats_df, x="Column", y="Mean",
                                  title="Mean Value Comparison")
        self.current_fig.show()

    def export_graph(self):
        if self.current_fig is None:
            QMessageBox.warning(self, "Warning", "Create graph first")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Save HTML", "", "HTML Files (*.html)")
        if path:
            self.current_fig.write_html(path)
            QMessageBox.information(self, "Saved", "Graph exported")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = IntelliLabV23()
    window.show()
    sys.exit(app.exec())
