import sys
import pandas as pd
import plotly.express as px

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QPushButton,
    QFileDialog,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem
)


class IntelliLab(QMainWindow):

    def __init__(self):
        super().__init__()

        self.df = None

        self.setWindowTitle("IntelliLab v1.2")
        self.setGeometry(100, 100, 1000, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()

        # Title
        title = QLabel("IntelliLab - R&D Data Analysis Platform")
        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2E86C1;
            padding: 10px;
        """)
        layout.addWidget(title)

        # File Label
        self.file_label = QLabel("No CSV file loaded")
        self.file_label.setStyleSheet("""
            font-size: 12px;
            font-weight: bold;
            color: #34495E;
        """)
        layout.addWidget(self.file_label)

        # Open CSV Button
        self.load_btn = QPushButton("📂 Open CSV")
        self.load_btn.clicked.connect(self.load_csv)
        self.load_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498DB;
                color: white;
                font-size: 14px;
                padding: 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #2980B9;
            }
        """)
        layout.addWidget(self.load_btn)

        # Table Preview
        self.table = QTableWidget()
        layout.addWidget(self.table)

        # Axis Layout
        axis_layout = QHBoxLayout()

        self.x_combo = QComboBox()
        self.y_combo = QComboBox()
        self.z_combo = QComboBox()

        axis_layout.addWidget(QLabel("X Axis"))
        axis_layout.addWidget(self.x_combo)

        axis_layout.addWidget(QLabel("Y Axis"))
        axis_layout.addWidget(self.y_combo)

        axis_layout.addWidget(QLabel("Z Axis"))
        axis_layout.addWidget(self.z_combo)

        layout.addLayout(axis_layout)

        # 2D Graph Button
        self.plot_btn = QPushButton("📈 Plot 2D Graph")
        self.plot_btn.clicked.connect(self.plot_graph)
        self.plot_btn.setStyleSheet("""
            QPushButton {
                background-color: #27AE60;
                color: white;
                font-size: 14px;
                padding: 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        layout.addWidget(self.plot_btn)

        # 3D Graph Button
        self.plot3d_btn = QPushButton("🌐 Plot 3D Graph")
        self.plot3d_btn.clicked.connect(self.plot_3d_graph)
        self.plot3d_btn.setStyleSheet("""
            QPushButton {
                background-color: #E67E22;
                color: white;
                font-size: 14px;
                padding: 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #CA6F1E;
            }
        """)
        layout.addWidget(self.plot3d_btn)

        # Footer
        footer = QLabel("Developed by Shashavali | IntelliLab v1.2")
        footer.setStyleSheet("""
            color: gray;
            font-size: 10px;
            padding-top: 10px;
        """)
        layout.addWidget(footer)

        central_widget.setLayout(layout)

    def load_csv(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open CSV File",
            "",
            "CSV Files (*.csv)"
        )

        if not file_path:
            return

        try:
            self.df = pd.read_csv(file_path)

            self.file_label.setText(f"Loaded File: {file_path}")

            columns = self.df.columns.tolist()

            self.x_combo.clear()
            self.y_combo.clear()
            self.z_combo.clear()

            self.x_combo.addItems(columns)
            self.y_combo.addItems(columns)
            self.z_combo.addItems(columns)

            # Data Preview
            rows_to_show = min(20, len(self.df))

            self.table.setRowCount(rows_to_show)
            self.table.setColumnCount(len(columns))
            self.table.setHorizontalHeaderLabels(columns)

            for row in range(rows_to_show):
                for col in range(len(columns)):
                    self.table.setItem(
                        row,
                        col,
                        QTableWidgetItem(str(self.df.iloc[row, col]))
                    )

            QMessageBox.information(
                self,
                "Success",
                f"CSV Loaded Successfully\n\nRows: {len(self.df)}\nColumns: {len(columns)}"
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                str(e)
            )

    def plot_graph(self):

        if self.df is None:
            QMessageBox.warning(
                self,
                "Warning",
                "Please load a CSV file first."
            )
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()

        fig = px.line(
            self.df,
            x=x_col,
            y=y_col,
            title=f"{y_col} vs {x_col}",
            markers=True
        )

        fig.show()

    def plot_3d_graph(self):

        if self.df is None:
            QMessageBox.warning(
                self,
                "Warning",
                "Please load a CSV file first."
            )
            return

        x_col = self.x_combo.currentText()
        y_col = self.y_combo.currentText()
        z_col = self.z_combo.currentText()

        fig = px.scatter_3d(
            self.df,
            x=x_col,
            y=y_col,
            z=z_col,
            title=f"{z_col} vs {x_col} vs {y_col}"
        )

        fig.show()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = IntelliLab()
    window.show()

    sys.exit(app.exec())