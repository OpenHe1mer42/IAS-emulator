"""Decode and symbolic instruction view panel."""

from __future__ import annotations

from PyQt6 import QtWidgets

from app.core.state_models import DecodedWord, ExecutionSnapshot, MemoryWordType
from app.utils import formatting


class DecoderPanel(QtWidgets.QGroupBox):
    """Shows the current instruction and the selected word decode."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("Decoder", parent)
        layout = QtWidgets.QVBoxLayout(self)

        current_group = QtWidgets.QGroupBox("Current Execution")
        current_form = QtWidgets.QFormLayout(current_group)
        self.current_word_label = QtWidgets.QLabel("-")
        self.current_instruction_label = QtWidgets.QLabel("-")
        self.current_instruction_label.setWordWrap(True)
        self.current_opcode_label = QtWidgets.QLabel("-")
        self.current_address_label = QtWidgets.QLabel("-")
        self.current_description_label = QtWidgets.QLabel("-")
        self.current_description_label.setWordWrap(True)
        current_form.addRow("Current Word", self.current_word_label)
        current_form.addRow("Current Instruction", self.current_instruction_label)
        current_form.addRow("Opcode Bits", self.current_opcode_label)
        current_form.addRow("Address Bits", self.current_address_label)
        current_form.addRow("Description", self.current_description_label)
        layout.addWidget(current_group)

        selected_group = QtWidgets.QGroupBox("Selected Word")
        selected_form = QtWidgets.QFormLayout(selected_group)
        self.selected_address_label = QtWidgets.QLabel("-")
        self.selected_type_label = QtWidgets.QLabel("-")
        self.selected_raw_label = QtWidgets.QLabel("-")
        self.selected_raw_label.setWordWrap(True)
        self.selected_left_label = QtWidgets.QLabel("-")
        self.selected_left_label.setWordWrap(True)
        self.selected_right_label = QtWidgets.QLabel("-")
        self.selected_right_label.setWordWrap(True)
        self.selected_signed_label = QtWidgets.QLabel("-")
        selected_form.addRow("Address", self.selected_address_label)
        selected_form.addRow("Word Type", self.selected_type_label)
        selected_form.addRow("Raw 40-bit", self.selected_raw_label)
        selected_form.addRow("Left Half", self.selected_left_label)
        selected_form.addRow("Right Half", self.selected_right_label)
        selected_form.addRow("Signed Data", self.selected_signed_label)
        layout.addWidget(selected_group)

    def update_view(self, snapshot: ExecutionSnapshot, selected_word: DecodedWord) -> None:
        current = snapshot.current_instruction
        if current is None:
            self.current_word_label.setText("-")
            self.current_instruction_label.setText("-")
            self.current_opcode_label.setText("-")
            self.current_address_label.setText("-")
            self.current_description_label.setText(snapshot.message or "No instruction fetched yet.")
        else:
            self.current_word_label.setText(
                f"M({snapshot.current_word_address}) | next source: {snapshot.next_source}"
            )
            self.current_instruction_label.setText(current.symbolic)
            self.current_opcode_label.setText(current.opcode_bits)
            self.current_address_label.setText(current.address_bits)
            self.current_description_label.setText(current.description)

        self.selected_address_label.setText(f"M({selected_word.address})")
        self.selected_type_label.setText(selected_word.word_type.label)
        self.selected_raw_label.setText(
            formatting.format_instruction_word_bits(selected_word.raw_word)
            if selected_word.word_type is MemoryWordType.INSTRUCTION
            else formatting.format_raw_word_bits(selected_word.raw_word)
        )
        if selected_word.word_type is MemoryWordType.INSTRUCTION:
            self.selected_left_label.setText(selected_word.left.symbolic)
            self.selected_right_label.setText(selected_word.right.symbolic)
        elif selected_word.word_type is MemoryWordType.DATA:
            self.selected_left_label.setText("Data word")
            self.selected_right_label.setText("Data word")
        else:
            self.selected_left_label.setText("Empty")
            self.selected_right_label.setText("Empty")
        self.selected_signed_label.setText(str(selected_word.signed_value))
