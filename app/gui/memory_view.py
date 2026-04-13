"""Program-builder memory editor view."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.core.instruction_set import all_instruction_specs
from app.core.state_models import DecodedWord
from app.gui.memory_table_panel import MemoryTablePanel


class MemoryView(QtWidgets.QGroupBox):
    """Builder-oriented memory editor with instruction/raw/data forms."""

    apply_instruction_requested = QtCore.pyqtSignal(int, object, object)
    apply_raw_word_requested = QtCore.pyqtSignal(int, str, str)
    apply_data_requested = QtCore.pyqtSignal(int, str)
    refresh_requested = QtCore.pyqtSignal()
    selected_address_changed = QtCore.pyqtSignal(int)
    window_changed = QtCore.pyqtSignal(int, int)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("Program Editing Workspace", parent)
        self._selected_address = 0
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        self.tabs = QtWidgets.QTabWidget()
        self.tabs.addTab(self._build_instruction_tab(), "Instruction Pair")
        self.tabs.addTab(self._build_raw_tab(), "Raw Word")
        self.tabs.addTab(self._build_data_tab(), "Data Word")
        layout.addWidget(self.tabs)
        self.memory_table = MemoryTablePanel("Program Memory")
        self.memory_table.row_count_spin.setValue(20)
        layout.addWidget(self.memory_table, 1)

        self.memory_table.selected_address_changed.connect(self._handle_selected_address_changed)
        self.memory_table.refresh_requested.connect(self.refresh_requested.emit)
        self.memory_table.window_changed.connect(self.window_changed.emit)

    def _build_instruction_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(widget)
        self.pair_address_spin = QtWidgets.QSpinBox()
        self.pair_address_spin.setRange(0, 4095)
        self.left_combo = self._build_instruction_combo()
        self.left_address_spin = self._build_address_spin()
        self.right_combo = self._build_instruction_combo()
        self.right_address_spin = self._build_address_spin()
        self.left_combo.currentIndexChanged.connect(
            lambda: self._sync_address_enabled(self.left_combo, self.left_address_spin)
        )
        self.right_combo.currentIndexChanged.connect(
            lambda: self._sync_address_enabled(self.right_combo, self.right_address_spin)
        )
        self._sync_address_enabled(self.left_combo, self.left_address_spin)
        self._sync_address_enabled(self.right_combo, self.right_address_spin)

        left_row = QtWidgets.QHBoxLayout()
        left_row.addWidget(self.left_combo, 2)
        left_row.addWidget(self.left_address_spin, 1)
        left_widget = QtWidgets.QWidget()
        left_widget.setLayout(left_row)
        right_row = QtWidgets.QHBoxLayout()
        right_row.addWidget(self.right_combo, 2)
        right_row.addWidget(self.right_address_spin, 1)
        right_widget = QtWidgets.QWidget()
        right_widget.setLayout(right_row)

        apply_button = QtWidgets.QPushButton("Apply Instruction Pair")
        apply_button.clicked.connect(self._emit_instruction_apply)
        form.addRow("Address", self.pair_address_spin)
        form.addRow("Left Half", left_widget)
        form.addRow("Right Half", right_widget)
        form.addRow("", apply_button)
        return widget

    def _build_raw_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(widget)
        self.raw_address_spin = QtWidgets.QSpinBox()
        self.raw_address_spin.setRange(0, 4095)
        self.raw_word_field = QtWidgets.QLineEdit()
        self.raw_word_field.setPlaceholderText("40-bit binary, 0x..., or decimal")
        self.raw_type_combo = QtWidgets.QComboBox()
        self.raw_type_combo.addItem("Auto (0 => Empty, nonzero => Instruction)", "auto")
        self.raw_type_combo.addItem("Instruction Word", "instruction")
        self.raw_type_combo.addItem("Data Word", "data")
        apply_button = QtWidgets.QPushButton("Apply Raw Word")
        apply_button.clicked.connect(
            lambda: self.apply_raw_word_requested.emit(
                self.raw_address_spin.value(),
                self.raw_word_field.text(),
                str(self.raw_type_combo.currentData()),
            )
        )
        form.addRow("Address", self.raw_address_spin)
        form.addRow("Interpret As", self.raw_type_combo)
        form.addRow("Word", self.raw_word_field)
        form.addRow("", apply_button)
        return widget

    def _build_data_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(widget)
        self.data_address_spin = QtWidgets.QSpinBox()
        self.data_address_spin.setRange(0, 4095)
        self.data_value_field = QtWidgets.QLineEdit()
        self.data_value_field.setPlaceholderText("Signed integer, 0x..., or 0b...")
        self.data_hint_label = QtWidgets.QLabel(
            "Applying here stores a signed 40-bit numeric value and marks the address as a Data word."
        )
        self.data_hint_label.setProperty("role", "muted")
        self.data_hint_label.setWordWrap(True)
        apply_button = QtWidgets.QPushButton("Apply Data Word")
        apply_button.clicked.connect(
            lambda: self.apply_data_requested.emit(
                self.data_address_spin.value(), self.data_value_field.text()
            )
        )
        form.addRow("Address", self.data_address_spin)
        form.addRow("Value", self.data_value_field)
        form.addRow("", self.data_hint_label)
        form.addRow("", apply_button)
        return widget

    def _build_instruction_combo(self) -> QtWidgets.QComboBox:
        combo = QtWidgets.QComboBox()
        combo.addItem("EMPTY", None)
        for spec in all_instruction_specs():
            combo.addItem(spec.mnemonic, (spec.mnemonic, spec.uses_address))
        return combo

    def _build_address_spin(self) -> QtWidgets.QSpinBox:
        spin = QtWidgets.QSpinBox()
        spin.setRange(0, 4095)
        return spin

    def _sync_address_enabled(
        self,
        combo: QtWidgets.QComboBox,
        spin: QtWidgets.QSpinBox,
    ) -> None:
        data = combo.currentData()
        spin.setEnabled(bool(data and data[1]))

    def memory_window(self) -> tuple[int, int]:
        return self.memory_table.memory_window()

    def selected_address(self) -> int:
        return self._selected_address

    def focus_address(self, address: int) -> None:
        self._selected_address = address
        self._sync_editor_addresses(address)
        self.memory_table.focus_address(address)

    def set_memory_window(self, start: int, count: int) -> None:
        self.memory_table.set_memory_window(start, count)

    def update_rows(self, rows: list[DecodedWord], selected_address: int) -> None:
        self._selected_address = selected_address
        self._sync_editor_addresses(selected_address)
        self.memory_table.update_rows(rows, selected_address)

    def _emit_instruction_apply(self) -> None:
        self.apply_instruction_requested.emit(
            self.pair_address_spin.value(),
            self._operand_from_controls(self.left_combo, self.left_address_spin),
            self._operand_from_controls(self.right_combo, self.right_address_spin),
        )

    def _operand_from_controls(
        self,
        combo: QtWidgets.QComboBox,
        spin: QtWidgets.QSpinBox,
    ) -> tuple[str, int | None] | None:
        data = combo.currentData()
        if data is None:
            return None
        mnemonic, uses_address = data
        return (mnemonic, spin.value() if uses_address else None)

    def _sync_editor_addresses(self, address: int) -> None:
        for spin in (self.pair_address_spin, self.raw_address_spin, self.data_address_spin):
            spin.blockSignals(True)
            spin.setValue(address)
            spin.blockSignals(False)

    def _handle_selected_address_changed(self, address: int) -> None:
        self._selected_address = address
        self._sync_editor_addresses(address)
        self.selected_address_changed.emit(address)
