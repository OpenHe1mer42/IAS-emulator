"""Program Builder page."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.core.sample_programs import SampleProgram
from app.core.state_models import DecodedWord
from app.gui.memory_view import MemoryView
from app.gui.program_preview_panel import ProgramPreviewPanel


class ProgramBuilderPage(QtWidgets.QWidget):
    """Assembler-style workspace for preparing memory words."""

    load_sample_requested = QtCore.pyqtSignal(str)
    reset_requested = QtCore.pyqtSignal()
    apply_instruction_requested = QtCore.pyqtSignal(int, object, object)
    apply_raw_word_requested = QtCore.pyqtSignal(int, str, str)
    apply_data_requested = QtCore.pyqtSignal(int, str)
    selected_address_changed = QtCore.pyqtSignal(int)
    refresh_requested = QtCore.pyqtSignal()
    window_changed = QtCore.pyqtSignal(int, int)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._samples: list[SampleProgram] = []
        self._build_ui()
        self._connect_signals()

    def _build_ui(self) -> None:
        outer_layout = QtWidgets.QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        page = QtWidgets.QWidget()
        page.setMinimumHeight(980)
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        header = QtWidgets.QGroupBox("Program Builder")
        header_layout = QtWidgets.QVBoxLayout(header)

        sample_row = QtWidgets.QHBoxLayout()
        self.sample_combo = QtWidgets.QComboBox()
        self.sample_combo.setMinimumWidth(260)
        self.load_sample_button = QtWidgets.QPushButton("Load Sample")
        self.reset_button = QtWidgets.QPushButton("Reset State")
        sample_row.addWidget(QtWidgets.QLabel("Sample"))
        sample_row.addWidget(self.sample_combo, 1)
        sample_row.addWidget(self.load_sample_button)
        sample_row.addWidget(self.reset_button)
        header_layout.addLayout(sample_row)

        self.builder_summary = QtWidgets.QLabel(
            "Prepare instruction pairs, raw 40-bit words, or signed data words before switching to execution. "
            "Loaded samples keep both code and data inside the visible memory window so instruction, data, and empty rows can be inspected together."
        )
        self.builder_summary.setProperty("role", "muted")
        self.builder_summary.setWordWrap(True)
        header_layout.addWidget(self.builder_summary)
        layout.addWidget(header)

        content_splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        content_splitter.setChildrenCollapsible(False)
        content_splitter.setMinimumHeight(860)
        self.memory_view = MemoryView()
        self.memory_view.setMinimumWidth(840)
        self.memory_view.setMinimumHeight(840)
        self.preview_panel = ProgramPreviewPanel()
        self.preview_panel.setMinimumWidth(360)
        self.preview_panel.setMaximumWidth(460)
        self.preview_panel.setMinimumHeight(760)
        content_splitter.addWidget(self.memory_view)
        content_splitter.addWidget(self.preview_panel)
        content_splitter.setSizes([980, 420])
        layout.addWidget(content_splitter, 1)

        self.scroll_area = QtWidgets.QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.scroll_area.setWidget(page)
        outer_layout.addWidget(self.scroll_area)

    def _connect_signals(self) -> None:
        self.load_sample_button.clicked.connect(self._emit_load_sample)
        self.reset_button.clicked.connect(self.reset_requested.emit)
        self.memory_view.apply_instruction_requested.connect(self.apply_instruction_requested.emit)
        self.memory_view.apply_raw_word_requested.connect(self.apply_raw_word_requested.emit)
        self.memory_view.apply_data_requested.connect(self.apply_data_requested.emit)
        self.memory_view.selected_address_changed.connect(self.selected_address_changed.emit)
        self.memory_view.refresh_requested.connect(self.refresh_requested.emit)
        self.memory_view.window_changed.connect(self.window_changed.emit)

    def set_samples(self, samples: tuple[SampleProgram, ...]) -> None:
        self._samples = list(samples)
        self.sample_combo.clear()
        for sample in samples:
            self.sample_combo.addItem(sample.title, sample.key)

    def select_sample(self, key: str) -> None:
        index = self.sample_combo.findData(key)
        if index >= 0:
            self.sample_combo.setCurrentIndex(index)

    def current_sample_key(self) -> str:
        return str(self.sample_combo.currentData())

    def memory_window(self) -> tuple[int, int]:
        return self.memory_view.memory_window()

    def focus_address(self, address: int) -> None:
        self.memory_view.focus_address(address)

    def set_memory_window(self, start: int, count: int) -> None:
        self.memory_view.set_memory_window(start, count)

    def update_memory(self, rows: list[DecodedWord], selected_address: int) -> None:
        self.memory_view.update_rows(rows, selected_address)

    def update_selected_word(self, decoded_word: DecodedWord) -> None:
        self.preview_panel.update_word(decoded_word)

    def update_sample(self, sample: SampleProgram) -> None:
        self.select_sample(sample.key)
        self.preview_panel.update_sample(sample)

    def set_validation_message(self, message: str, is_error: bool = False) -> None:
        self.preview_panel.set_validation_message(message, is_error=is_error)

    def _emit_load_sample(self) -> None:
        self.load_sample_requested.emit(self.current_sample_key())
