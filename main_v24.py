
import sys
import pandas as pd
import plotly.express as px

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit, QColorDialog
)


class IntelliLabV24(QMainWindow):
    def __init__(self):
        super().__init__()

        self.df = None
        self.current_fig = None
        self.selected_color = "#3498db"
        self.dark_mode = True

        self.setWindowTitle("IntelliLab v2.4")
        self.resize(1300, 850)

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout()

        title = QLabel("IntelliLab v2.4 - Data Analysis Platform")
        title.setStyleSheet("font-size:22px;font-weight:bold;")
        main_layout.addWidget(title)

        self.file_label = QLabel("No file loaded")
        main_layout.addWidget(self.file_label)

        top = QHBoxLayout()

        for text, func in [
            ("Open CSV", self.load_csv),
            ("Open Excel", self.load_excel),
            ("Export HTML", self.export_graph),
            ("🌙 Toggle Theme", self.toggle_theme),
        ]:
            btn = QPushButton(text)
            btn.clicked.connect(func)
            top.addWidget(btn)

        main_layout.addLayout(top)

        self.tabs = QTabWidget()
        self.data_tab = QWidget()
        self.stats_tab = QWidget()

        self.tabs.addTab(self.data_tab, "Data")
        self.tabs.addTab(self.stats_tab, "Statistics")

        self.setup_data_tab()
        self.setup_stats_tab()

        main_layout.addWidget(self.tabs)
        central.setLayout(main_layout)

        self.apply_dark_theme()

    def setup_data_tab(self):
        layout = QVBoxLayout()

        self.table = QTableWidget()
        layout.addWidget(self.table)

        axis_layout = QHBoxLayout()

        self.x_combo = QComboBox()
        self.y_combo = QComboBox()
        self.z_combo = QComboBox()
        self.color_combo = QComboBox()

        for text, combo in [
            ("X Axis", self.x_combo),
            ("Y Axis", self.y_combo),
            ("Z Axis", self.z_combo),
            ("Color By", self.color_combo),
        ]:
            lbl = QLabel(text)
            lbl.setMinimumWidth(70)
            axis_layout.addWidget(lbl)
            axis_layout.addWidget(combo)

        layout.addLayout(axis_layout)

        btn_layout = QHBoxLayout()

        actions = [
            ("2D Line", self.plot_line),
            ("2D Scatter", self.plot_scatter),
            ("3D Scatter", self.plot_3d),
            ("Choose 3D Color", self.choose_color),
            ("Statistics Graph", self.show_stats_graph),
        ]

        for text, func in actions:
            btn = QPushButton(text)
            btn.clicked.connect(func)
            btn_layout.addWidget(btn)

        layout.addLayout(btn_layout)
        self.data_tab.setLayout(layout)

    def setup_stats_tab(self):
        layout = QVBoxLayout()
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        layout.addWidget(self.stats_text)
        self.stats_tab.setLayout(layout)

    def apply_dark_theme(self):
        self.setStyleSheet("""
        QWidget {
            background-color:#1e1e1e;
            color:white;
        }

        QLabel {
            color:white;
            font-weight:bold;
        }

        QTableWidget,QTextEdit {
            background-color:#2d2d2d;
            color:white;
        }

        QComboBox {
            background-color:#2d2d2d;
            color:white;
            border:1px solid #555;
            padding:5px;
        }

        QPushButton {
            background-color:#3498db;
            color:white;
            padding:8px;
            border-radius:5px;
        }

        QPushButton:hover {
            background-color:#2980b9;
        }
        """)

    def apply_light_theme(self):
        self.setStyleSheet("""
        QWidget {
            background:white;
            color:black;
        }

        QLabel {
            color:black;
            font-weight:bold;
        }

        QTableWidget,QTextEdit,QComboBox {
            background:white;
            color:black;
        }

        QPushButton {
            background-color:#4CAF50;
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
        self.file_label.setText(f"Loaded: {path}")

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
                self.table.setItem(
                    r, c,
                    QTableWidgetItem(str(df.iloc[r, c]))
                )

        self.table.resizeColumnsToContents()

        try:
            self.stats_text.setText(
                df.describe(include="all").to_string()
            )
        except Exception as e:
            self.stats_text.setText(str(e))

    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open CSV", "", "CSV Files (*.csv)"
        )
        if path:
            self.load_dataframe(pd.read_csv(path), path)

    def load_excel(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Excel", "", "Excel Files (*.xlsx *.xls)"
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

        self.current_fig = px.line(
            self.df,
            x=self.x_combo.currentText(),
            y=self.y_combo.currentText(),
            markers=True,
            title="2D Line Graph"
        )
        self.current_fig.show()

    def plot_scatter(self):
        if not self.check_loaded():
            return

        self.current_fig = px.scatter(
            self.df,
            x=self.x_combo.currentText(),
            y=self.y_combo.currentText(),
            title="2D Scatter Graph"
        )
        self.current_fig.show()

    def plot_3d(self):
        if not self.check_loaded():
            return

        color_col = self.color_combo.currentText()

        fig = px.scatter_3d(
            self.df,
            x=self.x_combo.currentText(),
            y=self.y_combo.currentText(),
            z=self.z_combo.currentText(),
            color=color_col if color_col != "None" else None,
            title="3D Visualization"
        )

        if color_col == "None":
            fig.update_traces(
                marker=dict(
                    size=8,
                    color=self.selected_color,
                    opacity=0.85
                )
            )

        self.current_fig = fig
        fig.show()

    def show_stats_graph(self):
        if not self.check_loaded():
            return

        numeric = self.df.select_dtypes(include="number")

        if numeric.empty:
            QMessageBox.warning(
                self, "Warning", "No numeric columns found."
            )
            return

        stats_df = pd.DataFrame({
            "Column": numeric.columns,
            "Mean": numeric.mean().values
        })

        self.current_fig = px.bar(
            stats_df,
            x="Column",
            y="Mean",
            title="Mean Value Comparison"
        )
        self.current_fig.show()

    def export_graph(self):
        if self.current_fig is None:
            QMessageBox.warning(
                self, "Warning", "Generate a graph first."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Graph",
            "",
            "HTML Files (*.html)"
        )

        if path:
            self.current_fig.write_html(path)
            QMessageBox.information(
                self,
                "Success",
                "Graph exported successfully."
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = IntelliLabV24()
    window.show()
    sys.exit(app.exec())
