"""Execution controls for the IAS emulator GUI."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.core.state_models import ExecutionSnapshot


class ControlsPanel(QtWidgets.QGroupBox):
    """Execution-only control surface."""

    reset_requested = QtCore.pyqtSignal()
    step_micro_requested = QtCore.pyqtSignal()
    step_instruction_requested = QtCore.pyqtSignal()
    run_requested = QtCore.pyqtSignal()
    pause_requested = QtCore.pyqtSignal()
    stop_requested = QtCore.pyqtSignal()

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("Execution Controls", parent)
        self._running = False
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        button_row = QtWidgets.QHBoxLayout()
        self.reset_button = QtWidgets.QPushButton("Reset")
        self.step_micro_button = QtWidgets.QPushButton("Step Micro-Op")
        self.step_instruction_button = QtWidgets.QPushButton("Step Instruction")
        self.run_button = QtWidgets.QPushButton("Run")
        self.pause_button = QtWidgets.QPushButton("Pause")
        self.stop_button = QtWidgets.QPushButton("Stop")

        for button, signal in (
            (self.reset_button, self.reset_requested),
            (self.step_micro_button, self.step_micro_requested),
            (self.step_instruction_button, self.step_instruction_requested),
            (self.run_button, self.run_requested),
            (self.pause_button, self.pause_requested),
            (self.stop_button, self.stop_requested),
        ):
            button.clicked.connect(signal.emit)
            button_row.addWidget(button)
        layout.addLayout(button_row)

        speed_row = QtWidgets.QHBoxLayout()
        self.run_mode_combo = QtWidgets.QComboBox()
        self.run_mode_combo.addItem("Run by Instruction", "instruction")
        self.run_mode_combo.addItem("Run by Micro-Op", "micro")
        self.speed_slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.speed_slider.setRange(50, 1000)
        self.speed_slider.setValue(300)
        self.speed_label = QtWidgets.QLabel()
        self.speed_slider.valueChanged.connect(self._update_speed_label)
        self._update_speed_label()
        speed_row.addWidget(QtWidgets.QLabel("Run Mode"))
        speed_row.addWidget(self.run_mode_combo)
        speed_row.addSpacing(16)
        speed_row.addWidget(QtWidgets.QLabel("Tick Speed"))
        speed_row.addWidget(self.speed_slider, 1)
        speed_row.addWidget(self.speed_label)
        layout.addLayout(speed_row)

        self.set_running(False)

    def run_mode(self) -> str:
        return str(self.run_mode_combo.currentData())

    def interval_ms(self) -> int:
        return int(self.speed_slider.value())

    def update_snapshot(self, snapshot: ExecutionSnapshot) -> None:
        del snapshot

    def set_running(self, running: bool) -> None:
        self._running = running
        self.run_button.setEnabled(not running)
        self.pause_button.setEnabled(running)
        self.step_micro_button.setEnabled(not running)
        self.step_instruction_button.setEnabled(not running)
        self.reset_button.setEnabled(not running)

    def _update_speed_label(self) -> None:
        self.speed_label.setText(f"{self.speed_slider.value()} ms")
