"""Dedicated output and I/O page."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.core.state_models import ExecutionSnapshot
from app.gui.io_panel import IOPanel


class OutputPage(QtWidgets.QWidget):
    """Shows emulator output, queued input, and recent machine activity."""

    queue_input_requested = QtCore.pyqtSignal(str)
    clear_output_requested = QtCore.pyqtSignal()

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()
        self._connect_signals()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        summary_group = QtWidgets.QGroupBox("Computer Output")
        summary_layout = QtWidgets.QFormLayout(summary_group)
        self.status_label = QtWidgets.QLabel("Idle")
        self.status_label.setWordWrap(True)
        self.recent_event_label = QtWidgets.QLabel("No recent machine output.")
        self.recent_event_label.setProperty("role", "muted")
        self.recent_event_label.setWordWrap(True)
        summary_layout.addRow("Machine Status", self.status_label)
        summary_layout.addRow("Latest Event", self.recent_event_label)
        layout.addWidget(summary_group)

        self.io_panel = IOPanel("Output Log")
        layout.addWidget(self.io_panel, 1)

    def _connect_signals(self) -> None:
        self.io_panel.queue_input_requested.connect(self.queue_input_requested.emit)
        self.io_panel.clear_output_requested.connect(self.clear_output_requested.emit)

    def update_view(self, snapshot: ExecutionSnapshot) -> None:
        current_instruction = (
            snapshot.current_instruction.symbolic if snapshot.current_instruction is not None else "None"
        )
        self.status_label.setText(
            f"{snapshot.status.title()} | PC={snapshot.program_counter} | current={current_instruction}"
        )
        self.recent_event_label.setText(
            snapshot.last_memory_access.description
            if snapshot.last_memory_access is not None
            else (snapshot.message or "No recent machine output.")
        )
        self.io_panel.update_snapshot(snapshot)
