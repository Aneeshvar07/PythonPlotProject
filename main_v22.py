
import sys
import pandas as pd
import plotly.express as px

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit, QColorDialog
)


class IntelliLabV22(QMainWindow):
    def __init__(self):
        super().__init__()

        self.df = None
        self.current_fig = None
        self.selected_color = "#3498db"

        self.setWindowTitle("IntelliLab v2.2")
        self.resize(1200, 800)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout()

        title = QLabel("IntelliLab v2.2 - Data Visualization")
        title.setStyleSheet("font-size:24px;font-weight:bold;")
        layout.addWidget(title)

        self.file_label = QLabel("No file loaded")
        layout.addWidget(self.file_label)

        top = QHBoxLayout()

        for text, func in [
            ("Open CSV", self.load_csv),
            ("Open Excel", self.load_excel),
            ("Export HTML", self.export_graph)
        ]:
            b = QPushButton(text)
            b.clicked.connect(func)
            top.addWidget(b)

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

    def setup_data_tab(self):
        layout = QVBoxLayout()

        self.table = QTableWidget()
        layout.addWidget(self.table)

        axis = QHBoxLayout()

        self.x_combo = QComboBox()
        self.y_combo = QComboBox()
        self.z_combo = QComboBox()
        self.color_combo = QComboBox()

        for label, combo in [
            ("X", self.x_combo),
            ("Y", self.y_combo),
            ("Z", self.z_combo),
            ("Color By", self.color_combo)
        ]:
            axis.addWidget(QLabel(label))
            axis.addWidget(combo)

        layout.addLayout(axis)

        btns = QHBoxLayout()

        line_btn = QPushButton("2D Line")
        line_btn.clicked.connect(self.plot_line)

        scatter_btn = QPushButton("2D Scatter")
        scatter_btn.clicked.connect(self.plot_scatter)

        graph3d_btn = QPushButton("3D Scatter")
        graph3d_btn.clicked.connect(self.plot_3d)

        color_btn = QPushButton("Choose 3D Color")
        color_btn.clicked.connect(self.choose_color)

        stats_graph_btn = QPushButton("Statistics Graph")
        stats_graph_btn.clicked.connect(self.show_stats_graph)

        for b in [line_btn, scatter_btn, graph3d_btn,
                  color_btn, stats_graph_btn]:
            btns.addWidget(b)

        layout.addLayout(btns)
        self.data_tab.setLayout(layout)

    def setup_stats_tab(self):
        layout = QVBoxLayout()
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        layout.addWidget(self.stats_text)
        self.stats_tab.setLayout(layout)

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

        rows = min(50, len(df))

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
        except Exception:
            self.stats_text.setText("Statistics unavailable")

    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "CSV", "", "CSV Files (*.csv)"
        )
        if path:
            self.load_dataframe(pd.read_csv(path), path)

    def load_excel(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Excel", "", "Excel Files (*.xlsx *.xls)"
        )
        if path:
            self.load_dataframe(pd.read_excel(path), path)

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.selected_color = color.name()

    def check_loaded(self):
        if self.df is None:
            QMessageBox.warning(self, "Warning", "Load data first")
            return False
        return True

    def plot_line(self):
        if not self.check_loaded():
            return

        fig = px.line(
            self.df,
            x=self.x_combo.currentText(),
            y=self.y_combo.currentText(),
            markers=True,
            title="2D Line Graph"
        )

        self.current_fig = fig
        fig.show()

    def plot_scatter(self):
        if not self.check_loaded():
            return

        fig = px.scatter(
            self.df,
            x=self.x_combo.currentText(),
            y=self.y_combo.currentText(),
            title="2D Scatter Graph"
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
            title="3D Visualization"
        )

        if color_col == "None":
            fig.update_traces(
                marker=dict(
                    size=8,
                    color=self.selected_color,
                    opacity=0.9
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

        numeric = self.df.select_dtypes(include="number")

        if numeric.empty:
            QMessageBox.warning(
                self,
                "Warning",
                "No numeric columns found"
            )
            return

        stats_df = pd.DataFrame({
            "Column": numeric.columns,
            "Mean": numeric.mean().values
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
            QMessageBox.warning(
                self,
                "Warning",
                "Generate a graph first"
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save HTML",
            "",
            "HTML Files (*.html)"
        )

        if path:
            self.current_fig.write_html(path)
            QMessageBox.information(
                self,
                "Saved",
                "Graph exported successfully"
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = IntelliLabV22()
    window.show()
    sys.exit(app.exec())
