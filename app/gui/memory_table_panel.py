"""Shared memory table widget for builder and execution pages."""

from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets

from app.core.state_models import DecodedWord, MemoryAccess, MemoryWordType
from app.utils import formatting


class MemoryTablePanel(QtWidgets.QGroupBox):
    """Shows a selectable IAS memory window."""

    refresh_requested = QtCore.pyqtSignal()
    selected_address_changed = QtCore.pyqtSignal(int)
    window_changed = QtCore.pyqtSignal(int, int)

    def __init__(
        self,
        title: str = "Memory",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(title, parent)
        self._selected_address = 0
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        window_row = QtWidgets.QHBoxLayout()
        self.start_spin = QtWidgets.QSpinBox()
        self.start_spin.setRange(0, 4095)
        self.start_spin.setValue(0)
        self.row_count_spin = QtWidgets.QSpinBox()
        self.row_count_spin.setRange(4, 64)
        self.row_count_spin.setValue(20)
        self.refresh_button = QtWidgets.QPushButton("Refresh Window")
        self.refresh_button.clicked.connect(self._emit_window_refresh)
        window_row.addWidget(QtWidgets.QLabel("Start Address"))
        window_row.addWidget(self.start_spin)
        window_row.addSpacing(12)
        window_row.addWidget(QtWidgets.QLabel("Rows"))
        window_row.addWidget(self.row_count_spin)
        window_row.addWidget(self.refresh_button)
        window_row.addStretch(1)
        layout.addLayout(window_row)

        self.access_label = QtWidgets.QLabel("No recent memory access.")
        self.access_label.setProperty("role", "muted")
        self.access_label.setWordWrap(True)
        layout.addWidget(self.access_label)

        self.table = QtWidgets.QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Address", "Type", "Raw 40-bit Word", "Left Decode", "Right Decode", "Signed Data"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._handle_selection_changed)
        layout.addWidget(self.table, 1)

    def memory_window(self) -> tuple[int, int]:
        return self.start_spin.value(), self.row_count_spin.value()

    def selected_address(self) -> int:
        return self._selected_address

    def set_memory_window(self, start: int, count: int) -> None:
        self.start_spin.setValue(start)
        self.row_count_spin.setValue(count)

    def focus_address(self, address: int) -> None:
        self._selected_address = address
        start, count = self.memory_window()
        if not (start <= address < start + count):
            self.start_spin.setValue(address)
            self.window_changed.emit(self.start_spin.value(), self.row_count_spin.value())

    def update_rows(
        self,
        rows: list[DecodedWord],
        selected_address: int,
        current_word_address: int | None = None,
        recent_memory_accesses: tuple[MemoryAccess, ...] = (),
        last_memory_access: MemoryAccess | None = None,
    ) -> None:
        self._selected_address = selected_address
        self.access_label.setText(
            last_memory_access.description if last_memory_access else "No recent memory access."
        )
        access_by_address = {access.address: access for access in recent_memory_accesses}
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(rows))
        selected_row = 0
        for row_index, decoded in enumerate(rows):
            if decoded.address == selected_address:
                selected_row = row_index
            values = (
                f"M({decoded.address:03})",
                decoded.word_type.label,
                self._raw_word_text(decoded),
                self._decode_text(decoded, "left"),
                self._decode_text(decoded, "right"),
                self._signed_data_text(decoded),
            )
            for column, value in enumerate(values):
                item = QtWidgets.QTableWidgetItem(value)
                self.table.setItem(row_index, column, item)
            self._style_row(
                row_index,
                decoded,
                access_by_address.get(decoded.address),
                is_current_word=decoded.address == current_word_address,
            )
        if rows:
            self.table.selectRow(selected_row)
        self.table.blockSignals(False)
        self.table.resizeRowsToContents()

    def _raw_word_text(self, decoded: DecodedWord) -> str:
        if decoded.word_type is MemoryWordType.INSTRUCTION:
            return formatting.format_instruction_word_bits(decoded.raw_word)
        return formatting.format_raw_word_bits(decoded.raw_word)

    def _decode_text(self, decoded: DecodedWord, half: str) -> str:
        if decoded.word_type is MemoryWordType.INSTRUCTION:
            instruction = decoded.left if half == "left" else decoded.right
            return instruction.symbolic if instruction is not None else "-"
        if decoded.word_type is MemoryWordType.DATA:
            return "Data word"
        return "Empty"

    def _style_row(
        self,
        row_index: int,
        decoded: DecodedWord,
        access: MemoryAccess | None,
        is_current_word: bool,
    ) -> None:
        background: QtGui.QColor | None = None
        if access is not None:
            background = QtGui.QColor("#fde5c5") if "write" in access.kind else QtGui.QColor("#dff1e6")
        elif is_current_word:
            background = QtGui.QColor("#ddeafb")

        for column in range(self.table.columnCount()):
            item = self.table.item(row_index, column)
            if item is None:
                continue
            if background is not None:
                item.setBackground(background)
            if decoded.word_type is MemoryWordType.EMPTY:
                item.setForeground(QtGui.QBrush(QtGui.QColor("#7f8c8d")))
            if access is not None:
                item.setToolTip(access.description)
            elif is_current_word:
                item.setToolTip(f"Current instruction word: M({decoded.address})")

        if is_current_word:
            address_item = self.table.item(row_index, 0)
            if address_item is not None:
                font = address_item.font()
                font.setBold(True)
                address_item.setFont(font)

        if decoded.word_type is MemoryWordType.DATA:
            signed_item = self.table.item(row_index, 5)
            if signed_item is not None:
                font = signed_item.font()
                font.setBold(True)
                signed_item.setFont(font)

    def _signed_data_text(self, decoded: DecodedWord) -> str:
        if decoded.word_type is MemoryWordType.DATA:
            return str(decoded.signed_value)
        return "-"

    def _emit_window_refresh(self) -> None:
        self.window_changed.emit(self.start_spin.value(), self.row_count_spin.value())
        self.refresh_requested.emit()

    def _handle_selection_changed(self) -> None:
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        item = self.table.item(row, 0)
        if item is None:
            return
        text = item.text().strip()[2:-1]
        self._selected_address = int(text)
        self.selected_address_changed.emit(self._selected_address)
