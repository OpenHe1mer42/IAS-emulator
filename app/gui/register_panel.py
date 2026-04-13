"""Register view panel."""

from __future__ import annotations

from PyQt6 import QtGui, QtWidgets

from app.core.state_models import ExecutionSnapshot
from app.utils import formatting


REGISTER_ORDER = ("AC", "MQ", "MBR", "MAR", "IR", "IBR", "PC")


class RegisterPanel(QtWidgets.QGroupBox):
    """Displays IAS register values in multiple formats."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("Registers", parent)
        layout = QtWidgets.QVBoxLayout(self)
        self.table = QtWidgets.QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Register", "Binary", "Hex", "Unsigned", "Signed"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(
            1, QtWidgets.QHeaderView.ResizeMode.Stretch
        )
        layout.addWidget(self.table)

    def update_snapshot(self, snapshot: ExecutionSnapshot) -> None:
        active = set(snapshot.last_micro_operation.active_components) if snapshot.last_micro_operation else set()
        self.table.setRowCount(len(REGISTER_ORDER))
        for row_index, name in enumerate(REGISTER_ORDER):
            state = snapshot.registers[name]
            signed_text = "" if state.signed_value is None else str(state.signed_value)
            values = (
                name,
                formatting.format_binary(state.raw, state.width),
                formatting.format_hex(state.raw, state.width),
                str(state.raw),
                signed_text,
            )
            for column, value in enumerate(values):
                item = QtWidgets.QTableWidgetItem(value)
                if column == 0:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                if name in active:
                    item.setBackground(QtGui.QColor("#d6eadf"))
                self.table.setItem(row_index, column, item)
        self.table.resizeRowsToContents()
