
# IntelliLab v2.5
# Improvements:
# - Handles large datasets (5000+ rows for plotting)
# - Table preview limited to 500 rows for performance
# - Graph titles show "Y vs X"
# - Axis labels shown on all graphs
# - 3D graph shows X/Y/Z axis names
# - File info shows rows and columns

import sys
import pandas as pd
import plotly.express as px

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit, QColorDialog
)

class IntelliLabV25(QMainWindow):
    def __init__(self):
        super().__init__()

        self.df = None
        self.current_fig = None
        self.selected_color = "#3498db"
        self.dark_mode = True

        self.setWindowTitle("IntelliLab v2.5")
        self.resize(1400, 900)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout()

        title = QLabel("IntelliLab v2.5 - Large Dataset Edition")
        layout.addWidget(title)

        self.file_label = QLabel("No file loaded")
        layout.addWidget(self.file_label)

        top = QHBoxLayout()

        buttons = [
            ("Open CSV", self.load_csv),
            ("Open Excel", self.load_excel),
            ("Export HTML", self.export_graph),
            ("Toggle Theme", self.toggle_theme)
        ]

        for text, func in buttons:
            btn = QPushButton(text)
            btn.clicked.connect(func)
            top.addWidget(btn)

        layout.addLayout(top)

        self.tabs = QTabWidget()

        self.data_tab = QWidget()
        self.stats_tab = QWidget()

        self.tabs.addTab(self.data_tab, "Data")
        self.tabs.addTab(self.stats_tab, "Statistics")

        self.setup_data_tab()
        self.setup_stats_tab()

        layout.addWidget(self.tabs)

        central.setLayout(layout)

        self.apply_dark_theme()

    def setup_data_tab(self):
        layout = QVBoxLayout()

        self.table = QTableWidget()
        layout.addWidget(self.table)

        row = QHBoxLayout()

        self.x_combo = QComboBox()
        self.y_combo = QComboBox()
        self.z_combo = QComboBox()
        self.color_combo = QComboBox()

        for txt, combo in [
            ("X Axis", self.x_combo),
            ("Y Axis", self.y_combo),
            ("Z Axis", self.z_combo),
            ("Color", self.color_combo)
        ]:
            row.addWidget(QLabel(txt))
            row.addWidget(combo)

        layout.addLayout(row)

        row2 = QHBoxLayout()

        actions = [
            ("2D Line", self.plot_line),
            ("2D Scatter", self.plot_scatter),
            ("3D Scatter", self.plot_3d),
            ("3D Color", self.choose_color),
            ("Statistics Graph", self.show_stats_graph)
        ]

        for txt, func in actions:
            b = QPushButton(txt)
            b.clicked.connect(func)
            row2.addWidget(b)

        layout.addLayout(row2)
        self.data_tab.setLayout(layout)

    def setup_stats_tab(self):
        layout = QVBoxLayout()
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        layout.addWidget(self.stats_text)
        self.stats_tab.setLayout(layout)

    def apply_dark_theme(self):
        self.setStyleSheet("""
        QWidget {background:#1e1e1e;color:white;}
        QLabel {color:white;font-weight:bold;}
        QComboBox,QTextEdit,QTableWidget {
            background:#2d2d2d;color:white;
        }
        QPushButton {
            background:#3498db;
            color:white;
            padding:8px;
        }
        """)

    def apply_light_theme(self):
        self.setStyleSheet("""
        QWidget {background:white;color:black;}
        QLabel {color:black;font-weight:bold;}
        QComboBox,QTextEdit,QTableWidget {
            background:white;color:black;
        }
        QPushButton {
            background:#4CAF50;
            color:white;
            padding:8px;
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

        self.file_label.setText(
            f"Loaded: {path} | Rows: {len(df)} | Columns: {len(df.columns)}"
        )

        cols = df.columns.tolist()

        for combo in [self.x_combo, self.y_combo, self.z_combo]:
            combo.clear()
            combo.addItems(cols)

        self.color_combo.clear()
        self.color_combo.addItem("None")
        self.color_combo.addItems(cols)

        preview_rows = min(500, len(df))

        self.table.setUpdatesEnabled(False)

        self.table.setRowCount(preview_rows)
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)

        for r in range(preview_rows):
            for c in range(len(cols)):
                self.table.setItem(
                    r, c,
                    QTableWidgetItem(str(df.iloc[r, c]))
                )

        self.table.setUpdatesEnabled(True)
        self.table.resizeColumnsToContents()

        try:
            self.stats_text.setText(
                df.describe(include="all").to_string()
            )
        except Exception as e:
            self.stats_text.setText(str(e))

    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "CSV", "", "*.csv")
        if path:
            self.load_dataframe(pd.read_csv(path), path)

    def load_excel(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Excel", "", "*.xlsx *.xls"
        )
        if path:
            self.load_dataframe(pd.read_excel(path), path)

    def check_loaded(self):
        if self.df is None:
            QMessageBox.warning(self, "Warning", "Load a file first.")
            return False
        return True

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.selected_color = color.name()

    def plot_line(self):
        if not self.check_loaded():
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()

        fig = px.line(
            self.df,
            x=x_col,
            y=y_col,
            markers=True,
            title=f"{y_col} vs {x_col}"
        )

        fig.update_layout(
            xaxis_title=x_col,
            yaxis_title=y_col
        )

        self.current_fig = fig
        fig.show()

    def plot_scatter(self):
        if not self.check_loaded():
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()

        fig = px.scatter(
            self.df,
            x=x_col,
            y=y_col,
            title=f"{y_col} vs {x_col}"
        )

        fig.update_layout(
            xaxis_title=x_col,
            yaxis_title=y_col
        )

        self.current_fig = fig
        fig.show()

    def plot_3d(self):
        if not self.check_loaded():
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()
        z_col = self.z_combo.currentText()
        color_col = self.color_combo.currentText()

        fig = px.scatter_3d(
            self.df,
            x=x_col,
            y=y_col,
            z=z_col,
            color=color_col if color_col != "None" else None,
            title=f"{z_col} vs {x_col} vs {y_col}"
        )

        if color_col == "None":
            fig.update_traces(
                marker=dict(
                    color=self.selected_color,
                    size=5,
                    opacity=0.8
                )
            )

        fig.update_layout(
            scene=dict(
                xaxis_title=x_col,
                yaxis_title=y_col,
                zaxis_title=z_col
            )
        )

        self.current_fig = fig
        fig.show()

    def show_stats_graph(self):
        if not self.check_loaded():
            return

        num = self.df.select_dtypes(include="number")

        stats_df = pd.DataFrame({
            "Column": num.columns,
            "Mean": num.mean().values
        })

        fig = px.bar(
            stats_df,
            x="Column",
            y="Mean",
            title="Mean Value Comparison"
        )

        self.current_fig = fig
        fig.show()

    def export_graph(self):
        if self.current_fig is None:
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Save HTML", "", "*.html"
        )

        if path:
            self.current_fig.write_html(path)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = IntelliLabV25()
    window.show()
    sys.exit(app.exec())
