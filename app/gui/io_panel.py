"""I/O and output log panel."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from app.core.state_models import ExecutionSnapshot


class IOPanel(QtWidgets.QGroupBox):
    """Displays queued input and machine output."""

    queue_input_requested = QtCore.pyqtSignal(str)
    clear_output_requested = QtCore.pyqtSignal()

    def __init__(
        self,
        title: str = "I/O",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(title, parent)
        layout = QtWidgets.QVBoxLayout(self)

        input_row = QtWidgets.QHBoxLayout()
        self.input_field = QtWidgets.QLineEdit()
        self.input_field.setPlaceholderText("Queue integer input")
        self.queue_button = QtWidgets.QPushButton("Queue Input")
        self.queue_button.clicked.connect(self._emit_queue_input)
        input_row.addWidget(self.input_field, 1)
        input_row.addWidget(self.queue_button)
        layout.addLayout(input_row)

        queue_group = QtWidgets.QGroupBox("Pending Input Queue")
        queue_layout = QtWidgets.QVBoxLayout(queue_group)
        self.queue_list = QtWidgets.QListWidget()
        queue_layout.addWidget(self.queue_list)
        layout.addWidget(queue_group)

        output_group = QtWidgets.QGroupBox("Output Log")
        output_layout = QtWidgets.QVBoxLayout(output_group)
        self.output_text = QtWidgets.QPlainTextEdit()
        self.output_text.setReadOnly(True)
        self.clear_output_button = QtWidgets.QPushButton("Clear Output")
        self.clear_output_button.clicked.connect(self.clear_output_requested.emit)
        output_layout.addWidget(self.output_text)
        output_layout.addWidget(self.clear_output_button)
        layout.addWidget(output_group, 1)

    def update_snapshot(self, snapshot: ExecutionSnapshot) -> None:
        self.queue_list.clear()
        for value in snapshot.input_queue:
            self.queue_list.addItem(str(value))
        self.output_text.setPlainText("\n".join(snapshot.output_log))

    def _emit_queue_input(self) -> None:
        self.queue_input_requested.emit(self.input_field.text())
        self.input_field.clear()
