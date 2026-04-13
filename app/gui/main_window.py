"""Main PyQt6 window for the IAS emulator."""

from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets

from app.core.ias_machine import IASMachine
from app.core.sample_programs import get_sample_program
from app.core.state_models import MemoryWordType
from app.gui.execution_page import ExecutionPage
from app.gui.output_page import OutputPage
from app.gui.program_builder_page import ProgramBuilderPage
from app.gui.theme import APP_STYLESHEET
from app.utils import constants, validation


class IASMainWindow(QtWidgets.QMainWindow):
    """Thin GUI shell over the IAS emulator core."""

    def __init__(self, machine: IASMachine | None = None) -> None:
        super().__init__()
        self.machine = machine or IASMachine()
        self.builder_selected_address = 0
        self.execution_selected_address = 0
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._run_tick)
        self.setWindowTitle("IAS Computer Emulator")
        self.resize(1560, 960)
        self.setStyleSheet(APP_STYLESHEET)
        self._build_ui()
        self._install_shortcuts()
        self._connect_signals()
        self.builder_page.set_samples(self.machine.available_samples())
        self.load_sample("add_store")
        self.refresh_all()

    def _build_ui(self) -> None:
        central = QtWidgets.QWidget()
        root_layout = QtWidgets.QVBoxLayout(central)
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(12)

        self.page_tabs = QtWidgets.QTabWidget()
        self.page_tabs.setDocumentMode(True)
        self.builder_page = ProgramBuilderPage()
        self.execution_page = ExecutionPage()
        self.output_page = OutputPage()
        self.page_tabs.addTab(self.builder_page, "Program Builder")
        self.page_tabs.addTab(self.execution_page, "Execution / Visualization")
        self.page_tabs.addTab(self.output_page, "Output")
        root_layout.addWidget(self.page_tabs, 1)

        self.setCentralWidget(central)
        self.setStatusBar(None)

    def _install_shortcuts(self) -> None:
        toggle_shortcut = QtGui.QShortcut(QtGui.QKeySequence("F11"), self)
        toggle_shortcut.activated.connect(self.toggle_fullscreen)
        escape_shortcut = QtGui.QShortcut(QtGui.QKeySequence("Escape"), self)
        escape_shortcut.activated.connect(self.exit_fullscreen)

    def _connect_signals(self) -> None:
        self.builder_page.load_sample_requested.connect(self.load_sample)
        self.builder_page.reset_requested.connect(self.reset_machine)
        self.builder_page.apply_instruction_requested.connect(self.apply_instruction_pair)
        self.builder_page.apply_raw_word_requested.connect(self.apply_raw_word)
        self.builder_page.apply_data_requested.connect(self.apply_data_word)
        self.builder_page.selected_address_changed.connect(self.set_builder_selected_address)
        self.builder_page.refresh_requested.connect(self.refresh_all)
        self.builder_page.window_changed.connect(lambda *_: self.refresh_all())

        self.execution_page.reset_requested.connect(self.reset_machine)
        self.execution_page.step_micro_requested.connect(self.step_micro)
        self.execution_page.step_instruction_requested.connect(self.step_instruction)
        self.execution_page.run_requested.connect(self.start_run)
        self.execution_page.pause_requested.connect(self.pause_run)
        self.execution_page.stop_requested.connect(self.stop_run)
        self.execution_page.selected_address_changed.connect(self.set_execution_selected_address)
        self.execution_page.refresh_requested.connect(self.refresh_all)
        self.execution_page.window_changed.connect(lambda *_: self.refresh_all())

        self.output_page.queue_input_requested.connect(self.queue_input)
        self.output_page.clear_output_requested.connect(self.clear_output)

    def set_builder_selected_address(self, address: int) -> None:
        self.builder_selected_address = address
        self.refresh_all()

    def set_execution_selected_address(self, address: int) -> None:
        self.execution_selected_address = address
        self.refresh_all()

    def load_sample(self, key: str) -> None:
        self._stop_timer()
        self.machine.load_sample_program(key)
        sample = get_sample_program(key)
        window_start, window_count = sample.memory_window()
        self.builder_selected_address = sample.start_address
        self.execution_selected_address = sample.start_address
        self.builder_page.set_memory_window(window_start, window_count)
        self.execution_page.set_memory_window(window_start, window_count)
        self.builder_page.focus_address(sample.start_address)
        self.execution_page.focus_address(sample.start_address)
        self.builder_page.update_sample(sample)
        self.builder_page.set_validation_message(
            f"Loaded sample '{sample.title}'.",
            is_error=False,
        )
        self.refresh_all()

    def reset_machine(self) -> None:
        self._stop_timer()
        self.machine.reset(clear_memory=False, clear_io=False)
        self.builder_page.set_validation_message("Machine state reset; memory preserved.", is_error=False)
        self.refresh_all()

    def step_micro(self) -> None:
        self._stop_timer()
        self.machine.step_micro_operation()
        self.refresh_all()

    def step_instruction(self) -> None:
        self._stop_timer()
        self.machine.step_instruction()
        self.refresh_all()

    def start_run(self) -> None:
        self.timer.start(self.execution_page.controls_panel.interval_ms())
        self.execution_page.controls_panel.set_running(True)

    def pause_run(self) -> None:
        self._stop_timer()
        self.machine.pause()
        self.refresh_all()

    def stop_run(self) -> None:
        self._stop_timer()
        self.machine.stop()
        self.refresh_all()

    def queue_input(self, text: str) -> None:
        try:
            value = validation.parse_integer(text, "Input value")
            self.machine.queue_input(value)
            self.refresh_all()
        except validation.ValidationError as exc:
            self._show_error(str(exc))

    def clear_output(self) -> None:
        self.machine.clear_output()
        self.refresh_all()

    def apply_instruction_pair(
        self,
        address: int,
        left: tuple[str, int | None] | None,
        right: tuple[str, int | None] | None,
    ) -> None:
        try:
            self.machine.write_instruction_pair(address, left=left, right=right)
            self.builder_selected_address = address
            self.execution_selected_address = address
            self.builder_page.focus_address(address)
            self.execution_page.focus_address(address)
            self.builder_page.set_validation_message(
                f"Applied instruction pair at M({address}).",
                is_error=False,
            )
            self.refresh_all()
        except (validation.ValidationError, ValueError) as exc:
            self.builder_page.set_validation_message(str(exc), is_error=True)

    def apply_raw_word(self, address: int, text: str, interpretation: str) -> None:
        try:
            word = self._parse_raw_word(text)
            self.machine.write_word(address, word, word_type=self._raw_word_type(interpretation, word))
            self.builder_selected_address = address
            self.execution_selected_address = address
            self.builder_page.focus_address(address)
            self.execution_page.focus_address(address)
            self.builder_page.set_validation_message(
                f"Applied raw 40-bit word at M({address}) as {self._raw_type_label(interpretation, word)}.",
                is_error=False,
            )
            self.refresh_all()
        except (validation.ValidationError, ValueError) as exc:
            self.builder_page.set_validation_message(str(exc), is_error=True)

    def apply_data_word(self, address: int, text: str) -> None:
        try:
            value = validation.parse_integer(text, "Data value")
            self.machine.write_data_word(address, value)
            self.builder_selected_address = address
            self.execution_selected_address = address
            self.builder_page.focus_address(address)
            self.execution_page.focus_address(address)
            self.builder_page.set_validation_message(
                f"Applied signed data word at M({address}).",
                is_error=False,
            )
            self.refresh_all()
        except (validation.ValidationError, ValueError) as exc:
            self.builder_page.set_validation_message(str(exc), is_error=True)

    def refresh_all(self) -> None:
        snapshot = self.machine.snapshot()
        builder_rows = self._memory_rows_for_page(self.builder_page.memory_window())
        self.builder_selected_address = self._normalize_selected_address(
            self.builder_selected_address,
            builder_rows,
        )
        builder_word = self.machine.decode_word(self.builder_selected_address)
        self.builder_page.update_memory(builder_rows, self.builder_selected_address)
        self.builder_page.update_selected_word(builder_word)

        execution_rows = self._memory_rows_for_page(self.execution_page.memory_window())
        self.execution_selected_address = self._normalize_selected_address(
            self.execution_selected_address,
            execution_rows,
        )
        execution_word = self.machine.decode_word(self.execution_selected_address)
        self.execution_page.controls_panel.set_running(self.timer.isActive())
        self.execution_page.update_view(
            snapshot,
            execution_rows,
            self.execution_selected_address,
            execution_word,
        )
        self.output_page.update_view(snapshot)

    def _memory_rows_for_page(self, window: tuple[int, int]):
        start, count = window
        return self.machine.memory_dump(start, count)

    def _normalize_selected_address(self, selected_address: int, rows):
        if not rows:
            return 0
        start = rows[0].address
        end = rows[-1].address
        if selected_address < start or selected_address > end:
            return start
        return selected_address

    def _run_tick(self) -> None:
        if self.execution_page.controls_panel.run_mode() == "instruction":
            snapshot = self.machine.step_instruction()
        else:
            snapshot = self.machine.step_micro_operation()
        self.refresh_all()
        if snapshot.status in {"halted", "error", "stopped"}:
            self._stop_timer()

    def _stop_timer(self) -> None:
        if self.timer.isActive():
            self.timer.stop()
        self.execution_page.controls_panel.set_running(False)

    def _show_error(self, message: str) -> None:
        QtWidgets.QMessageBox.critical(self, "Invalid Input", message)

    def _parse_raw_word(self, text: str) -> int:
        cleaned = text.strip().replace("_", "").replace(" ", "").replace("|", "")
        if not cleaned:
            raise validation.ValidationError("Raw word is required.")
        if all(bit in {"0", "1"} for bit in cleaned):
            return validation.parse_binary_string(cleaned, constants.WORD_BITS, "Raw word")
        word = validation.parse_integer(text, "Raw word")
        validation.ensure_unsigned(word, constants.WORD_BITS, "Raw word")
        return word

    def _raw_word_type(self, interpretation: str, word: int) -> MemoryWordType | None:
        if interpretation == "instruction":
            return None if word == 0 else MemoryWordType.INSTRUCTION
        if interpretation == "data":
            return MemoryWordType.DATA
        return None

    def _raw_type_label(self, interpretation: str, word: int) -> str:
        if interpretation == "instruction":
            return "Empty" if word == 0 else "Instruction"
        if interpretation == "data":
            return "Data"
        return "Auto"

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()

    def exit_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showMaximized()
