"""Micro-operation trace panel."""

from __future__ import annotations

from PyQt6 import QtGui, QtWidgets

from app.core.state_models import ExecutionSnapshot


class ExecutionTracePanel(QtWidgets.QGroupBox):
    """Shows the current fetch/execute micro-operation cycle."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("Micro-Operations", parent)
        layout = QtWidgets.QVBoxLayout(self)
        self.phase_label = QtWidgets.QLabel("No cycle active.")
        self.phase_label.setProperty("role", "muted")
        self.memory_access_label = QtWidgets.QLabel("No recent memory access.")
        self.memory_access_label.setProperty("role", "muted")
        self.memory_access_label.setWordWrap(True)
        self.trace_list = QtWidgets.QListWidget()
        self.trace_list.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection)
        layout.addWidget(self.phase_label)
        layout.addWidget(self.memory_access_label)
        layout.addWidget(self.trace_list)

    def update_snapshot(self, snapshot: ExecutionSnapshot) -> None:
        self.trace_list.clear()
        self.memory_access_label.setText(
            snapshot.last_memory_access.description
            if snapshot.last_memory_access
            else "No recent memory access."
        )
        if not snapshot.cycle_micro_operations:
            self.phase_label.setText("No cycle active.")
            return

        current_index = snapshot.current_micro_index
        current_phase = (
            snapshot.cycle_micro_operations[current_index].phase
            if 0 <= current_index < len(snapshot.cycle_micro_operations)
            else "pending"
        )
        self.phase_label.setText(
            f"Cycle length: {len(snapshot.cycle_micro_operations)} | active phase: {current_phase}"
        )

        for index, micro_op in enumerate(snapshot.cycle_micro_operations):
            item = QtWidgets.QListWidgetItem(f"[{micro_op.phase}] {micro_op.description}")
            if index == current_index:
                item.setBackground(QtGui.QColor("#d6eadf"))
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            self.trace_list.addItem(item)
        if current_index >= 0:
            self.trace_list.scrollToItem(
                self.trace_list.item(current_index),
                QtWidgets.QAbstractItemView.ScrollHint.PositionAtCenter,
            )
