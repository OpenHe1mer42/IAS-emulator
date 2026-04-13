"""Visual theme helpers for the IAS emulator GUI."""

from __future__ import annotations

from PyQt6 import QtGui


APP_STYLESHEET = """
QWidget {
    background: #f3efe4;
    color: #17342c;
    font-size: 12px;
}
QMainWindow {
    background: #ebe4d2;
}
QGroupBox {
    border: 1px solid #b8b09d;
    border-radius: 12px;
    margin-top: 14px;
    padding: 10px;
    background: #fbf8f0;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #3b5d52;
}
QPushButton {
    background: #325d52;
    color: #fdfbf6;
    border: none;
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background: #3d7265;
}
QPushButton:disabled {
    background: #9fa79e;
    color: #f3efe4;
}
QLineEdit, QComboBox, QSpinBox, QSlider, QPlainTextEdit, QListWidget, QTableWidget, QTabWidget::pane {
    background: #fffdf8;
    border: 1px solid #cfc6b2;
    border-radius: 8px;
}
QLineEdit, QComboBox, QSpinBox {
    padding: 6px 8px;
}
QHeaderView::section {
    background: #d8d0be;
    color: #17342c;
    border: none;
    padding: 6px;
    font-weight: 700;
}
QTableWidget {
    gridline-color: #ddd4c2;
}
QTabBar::tab {
    background: #e0d7c4;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 16px;
    margin-right: 4px;
    min-width: 150px;
    font-weight: 700;
}
QTabBar::tab:selected {
    background: #fffdf8;
}
QLabel[role="title"] {
    font-size: 18px;
    font-weight: 700;
    color: #2b4d43;
}
QLabel[role="muted"] {
    color: #5d716a;
}
"""


def build_app_font() -> QtGui.QFont:
    font = QtGui.QFont("DejaVu Sans")
    font.setPointSize(10)
    return font
