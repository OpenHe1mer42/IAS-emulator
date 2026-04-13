"""Execution / visualization page."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.core.state_models import DecodedWord, ExecutionSnapshot
from app.gui.controls_panel import ControlsPanel
from app.gui.decoder_panel import DecoderPanel
from app.gui.execution_trace_panel import ExecutionTracePanel
from app.gui.machine_diagram_panel import MachineDiagramPanel
from app.gui.memory_table_panel import MemoryTablePanel
from app.gui.register_panel import RegisterPanel


class ExecutionPage(QtWidgets.QWidget):
    """Simulation console for stepping and visualizing execution."""

    reset_requested = QtCore.pyqtSignal()
    step_micro_requested = QtCore.pyqtSignal()
    step_instruction_requested = QtCore.pyqtSignal()
    run_requested = QtCore.pyqtSignal()
    pause_requested = QtCore.pyqtSignal()
    stop_requested = QtCore.pyqtSignal()
    selected_address_changed = QtCore.pyqtSignal(int)
    refresh_requested = QtCore.pyqtSignal()
    window_changed = QtCore.pyqtSignal(int, int)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()
        self._connect_signals()

    def _build_ui(self) -> None:
        outer_layout = QtWidgets.QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        page = QtWidgets.QWidget()
        page.setMinimumHeight(1180)
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.controls_panel = ControlsPanel()
        layout.addWidget(self.controls_panel)

        self.register_panel = RegisterPanel()
        self.diagram_panel = MachineDiagramPanel()
        self.trace_panel = ExecutionTracePanel()
        self.decoder_panel = DecoderPanel()
        self.memory_panel = MemoryTablePanel("Memory Viewer")

        self.register_panel.setMinimumHeight(300)
        self.register_panel.setMinimumWidth(420)
        self.diagram_panel.setMinimumHeight(420)
        self.decoder_panel.setMinimumHeight(260)
        self.trace_panel.setMinimumHeight(260)
        self.memory_panel.setMinimumHeight(420)
        self.memory_panel.row_count_spin.setValue(20)

        top_row = QtWidgets.QHBoxLayout()
        top_row.setSpacing(12)
        top_row.addWidget(self.register_panel, 4)
        top_row.addWidget(self.diagram_panel, 8)
        layout.addLayout(top_row)

        middle_row = QtWidgets.QHBoxLayout()
        middle_row.setSpacing(12)
        middle_row.addWidget(self.trace_panel, 5)
        middle_row.addWidget(self.decoder_panel, 7)
        layout.addLayout(middle_row)

        layout.addWidget(self.memory_panel)

        self.scroll_area = QtWidgets.QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.scroll_area.setWidget(page)
        outer_layout.addWidget(self.scroll_area)

    def _connect_signals(self) -> None:
        self.controls_panel.reset_requested.connect(self.reset_requested.emit)
        self.controls_panel.step_micro_requested.connect(self.step_micro_requested.emit)
        self.controls_panel.step_instruction_requested.connect(self.step_instruction_requested.emit)
        self.controls_panel.run_requested.connect(self.run_requested.emit)
        self.controls_panel.pause_requested.connect(self.pause_requested.emit)
        self.controls_panel.stop_requested.connect(self.stop_requested.emit)

        self.memory_panel.selected_address_changed.connect(self.selected_address_changed.emit)
        self.memory_panel.refresh_requested.connect(self.refresh_requested.emit)
        self.memory_panel.window_changed.connect(self.window_changed.emit)

    def memory_window(self) -> tuple[int, int]:
        return self.memory_panel.memory_window()

    def focus_address(self, address: int) -> None:
        self.memory_panel.focus_address(address)

    def set_memory_window(self, start: int, count: int) -> None:
        self.memory_panel.set_memory_window(start, count)

    def update_view(
        self,
        snapshot: ExecutionSnapshot,
        memory_rows: list[DecodedWord],
        selected_address: int,
        selected_word: DecodedWord,
    ) -> None:
        self.memory_panel.update_rows(
            memory_rows,
            selected_address,
            current_word_address=snapshot.current_word_address,
            recent_memory_accesses=snapshot.recent_memory_accesses,
            last_memory_access=snapshot.last_memory_access,
        )
        self.register_panel.update_snapshot(snapshot)
        self.decoder_panel.update_view(snapshot, selected_word)
        self.trace_panel.update_snapshot(snapshot)
        self.diagram_panel.update_snapshot(snapshot)
        self.controls_panel.update_snapshot(snapshot)
