"""Program-builder preview panel."""

from __future__ import annotations

from PyQt6 import QtWidgets

from app.core.sample_programs import SampleProgram
from app.core.state_models import DecodedWord, MemoryWordType
from app.utils import formatting


class ProgramPreviewPanel(QtWidgets.QGroupBox):
    """Shows selected-word previews and validation feedback for the builder."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("Preview", parent)
        layout = QtWidgets.QVBoxLayout(self)

        sample_group = QtWidgets.QGroupBox("Program Notes")
        sample_layout = QtWidgets.QVBoxLayout(sample_group)
        self.sample_title_label = QtWidgets.QLabel("No sample selected.")
        self.sample_title_label.setStyleSheet("font-weight: 700;")
        self.sample_description_label = QtWidgets.QLabel("Choose or edit a program, then review the encoded word here.")
        self.sample_description_label.setWordWrap(True)
        self.sample_memory_label = QtWidgets.QPlainTextEdit()
        self.sample_memory_label.setReadOnly(True)
        self.sample_memory_label.setMinimumHeight(220)
        sample_layout.addWidget(self.sample_title_label)
        sample_layout.addWidget(self.sample_description_label)
        sample_layout.addWidget(self.sample_memory_label)
        layout.addWidget(sample_group)

        word_group = QtWidgets.QGroupBox("Selected Word")
        word_form = QtWidgets.QFormLayout(word_group)
        self.word_address_label = QtWidgets.QLabel("-")
        self.word_type_label = QtWidgets.QLabel("-")
        self.word_bits_label = QtWidgets.QLabel("-")
        self.word_bits_label.setWordWrap(True)
        self.word_hex_label = QtWidgets.QLabel("-")
        self.word_signed_label = QtWidgets.QLabel("-")
        self.left_bits_label = QtWidgets.QLabel("-")
        self.right_bits_label = QtWidgets.QLabel("-")
        self.left_symbol_label = QtWidgets.QLabel("-")
        self.left_symbol_label.setWordWrap(True)
        self.right_symbol_label = QtWidgets.QLabel("-")
        self.right_symbol_label.setWordWrap(True)
        self.left_description_label = QtWidgets.QLabel("-")
        self.left_description_label.setWordWrap(True)
        self.right_description_label = QtWidgets.QLabel("-")
        self.right_description_label.setWordWrap(True)
        word_form.addRow("Address", self.word_address_label)
        word_form.addRow("Word Type", self.word_type_label)
        word_form.addRow("Full Word", self.word_bits_label)
        word_form.addRow("Hex", self.word_hex_label)
        word_form.addRow("Signed Data", self.word_signed_label)
        word_form.addRow("Left Bits", self.left_bits_label)
        word_form.addRow("Right Bits", self.right_bits_label)
        word_form.addRow("Left Decode", self.left_symbol_label)
        word_form.addRow("Left Meaning", self.left_description_label)
        word_form.addRow("Right Decode", self.right_symbol_label)
        word_form.addRow("Right Meaning", self.right_description_label)
        layout.addWidget(word_group)

        status_group = QtWidgets.QGroupBox("Validation")
        status_layout = QtWidgets.QVBoxLayout(status_group)
        self.validation_label = QtWidgets.QLabel("Ready.")
        self.validation_label.setWordWrap(True)
        self.validation_label.setProperty("role", "muted")
        status_layout.addWidget(self.validation_label)
        layout.addWidget(status_group)
        layout.addStretch(1)

    def update_sample(self, sample: SampleProgram) -> None:
        self.sample_title_label.setText(sample.title)
        if sample.notes:
            self.sample_description_label.setText(f"{sample.description}\n\n{sample.notes}")
        else:
            self.sample_description_label.setText(sample.description)
        self.sample_memory_label.setPlainText(self._format_sample_memory(sample))

    def update_word(self, decoded_word: DecodedWord) -> None:
        self.word_address_label.setText(f"M({decoded_word.address})")
        self.word_type_label.setText(decoded_word.word_type.label)
        if decoded_word.word_type is MemoryWordType.INSTRUCTION:
            self.word_bits_label.setText(formatting.format_instruction_word_bits(decoded_word.raw_word))
            self.left_bits_label.setText(formatting.format_instruction_bits(decoded_word.left.raw))
            self.right_bits_label.setText(formatting.format_instruction_bits(decoded_word.right.raw))
            self.left_symbol_label.setText(decoded_word.left.symbolic)
            self.right_symbol_label.setText(decoded_word.right.symbolic)
            self.left_description_label.setText(decoded_word.left.description)
            self.right_description_label.setText(decoded_word.right.description)
        else:
            self.word_bits_label.setText(formatting.format_raw_word_bits(decoded_word.raw_word))
            self.left_bits_label.setText("Not an instruction")
            self.right_bits_label.setText("Not an instruction")
            if decoded_word.word_type is MemoryWordType.DATA:
                self.left_symbol_label.setText("Data word")
                self.right_symbol_label.setText("Data word")
                self.left_description_label.setText("This address stores a signed 40-bit numeric value.")
                self.right_description_label.setText("Use LOAD/ADD/SUB/MUL/DIV to consume the numeric value.")
            else:
                self.left_symbol_label.setText("Empty")
                self.right_symbol_label.setText("Empty")
                self.left_description_label.setText("No instruction or data is stored in this word.")
                self.right_description_label.setText("No instruction or data is stored in this word.")
        self.word_hex_label.setText(formatting.format_hex(decoded_word.raw_word, 40))
        self.word_signed_label.setText(
            str(decoded_word.signed_value) if decoded_word.word_type is MemoryWordType.DATA else "-"
        )

    def set_validation_message(self, message: str, is_error: bool = False) -> None:
        self.validation_label.setText(message)
        self.validation_label.setStyleSheet(
            "color: #8d2d1f; font-weight: 600;" if is_error else "color: #325d52;"
        )

    def _format_sample_memory(self, sample: SampleProgram) -> str:
        start, count = sample.memory_window()
        sections = [
            f"Visible Memory Window: M({start})..M({start + count - 1})",
            "",
            *sample.memory_listing(),
        ]
        return "\n".join(sections)
