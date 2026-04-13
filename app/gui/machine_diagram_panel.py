"""Simplified IAS structure diagram with live highlights."""

from __future__ import annotations

import math

from PyQt6 import QtCore, QtGui, QtWidgets

from app.core.state_models import ExecutionSnapshot
from app.gui.diagram_mapping import semantic_for_micro_operation


class MachineDiagramPanel(QtWidgets.QGroupBox):
    """Custom painted IAS diagram driven by real micro-operation state."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__("IAS Structure", parent)
        layout = QtWidgets.QVBoxLayout(self)
        self.canvas = _DiagramCanvas()
        layout.addWidget(self.canvas, 1)

    def update_snapshot(self, snapshot: ExecutionSnapshot) -> None:
        self.canvas.update_snapshot(snapshot)


class _DiagramCanvas(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._snapshot: ExecutionSnapshot | None = None
        self.setMinimumHeight(500)

    def update_snapshot(self, snapshot: ExecutionSnapshot) -> None:
        self._snapshot = snapshot
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(16, 12, -16, -12)

        memory = QtCore.QRectF(rect.left() + 18, rect.top() + 136, 92, rect.height() - 232)
        io_rect = QtCore.QRectF(rect.right() - 106, rect.top() + 144, 88, 128)
        cpu = QtCore.QRectF(rect.left() + 132, rect.top() + 18, rect.width() - 244, rect.height() - 92)
        alu = QtCore.QRectF(cpu.left() + 20, cpu.top() + 18, cpu.width() - 40, cpu.height() * 0.42)
        control = QtCore.QRectF(cpu.left() + 20, cpu.top() + cpu.height() * 0.52, cpu.width() - 40, cpu.height() * 0.38)

        regs = {
            "AC": QtCore.QRectF(alu.left() + 35, alu.top() + 40, 74, 32),
            "MQ": QtCore.QRectF(alu.right() - 109, alu.top() + 40, 74, 32),
            "MBR": QtCore.QRectF(alu.center().x() - 37, alu.bottom() - 58, 74, 34),
            "PC": QtCore.QRectF(control.left() + 45, control.top() + 38, 74, 32),
            "MAR": QtCore.QRectF(control.left() + 45, control.bottom() - 60, 74, 32),
            "IBR": QtCore.QRectF(control.right() - 119, control.top() + 38, 74, 32),
            "IR": QtCore.QRectF(control.right() - 119, control.bottom() - 60, 74, 32),
        }

        active = set()
        current_paths: tuple[str, ...] = ()
        description = "No active micro-operation."
        semantic = None
        if self._snapshot and self._snapshot.last_micro_operation:
            semantic = semantic_for_micro_operation(self._snapshot.last_micro_operation)
            description = self._snapshot.last_micro_operation.description
            if semantic is not None:
                active = set(semantic.active_components)
                current_paths = semantic.path_ids
            else:
                active = set()
                current_paths = ()

        if active.intersection({"AC", "MQ", "MBR", "PC", "MAR", "IR", "IBR", "ALU", "CONTROL"}):
            active.add("CPU")
        if "MEMORY" in active:
            active.add("MEMORY")
        if "IO" in active:
            active.add("IO")

        self._draw_cpu_outline(painter, cpu, "CPU", "CPU" in active)
        self._draw_box(painter, memory, "Main\nMemory", "MEMORY" in active, fill="#dfe7e3")
        self._draw_box(painter, io_rect, "Input /\nOutput", "IO" in active, fill="#dfe4ea")
        self._draw_box(painter, alu, "Arithmetic-Logic Unit", "ALU" in active, fill="#efe4d3")
        self._draw_box(painter, control, "Program Control Unit", "CONTROL" in active, fill="#ece2cf")
        for key, reg_rect in regs.items():
            self._draw_box(painter, reg_rect, key, key in active, fill="#fffef9")

        paths = self._build_paths(memory, io_rect, alu, control, regs)
        self._draw_paths(painter, paths, set(current_paths))

        info_rect = QtCore.QRectF(rect.left(), rect.bottom() - 50, rect.width(), 42)
        painter.setPen(QtGui.QColor("#17342c"))
        painter.drawText(
            info_rect,
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            f"Active micro-op: {description}",
        )

    def _draw_cpu_outline(
        self,
        painter: QtGui.QPainter,
        rect: QtCore.QRectF,
        text: str,
        active: bool,
    ) -> None:
        pen = QtGui.QPen(QtGui.QColor("#2f5f55" if active else "#7b877d"), 2)
        pen.setStyle(QtCore.Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(QtGui.QColor(0, 0, 0, 0))
        painter.drawRoundedRect(rect, 16, 16)
        painter.drawText(
            rect.adjusted(12, 8, -12, 0),
            QtCore.Qt.AlignmentFlag.AlignTop | QtCore.Qt.AlignmentFlag.AlignHCenter,
            text,
        )

    def _draw_box(
        self,
        painter: QtGui.QPainter,
        rect: QtCore.QRectF,
        text: str,
        active: bool,
        fill: str,
    ) -> None:
        painter.setPen(QtGui.QPen(QtGui.QColor("#325d52"), 2 if active else 1))
        painter.setBrush(QtGui.QColor("#c8e0d6" if active else fill))
        painter.drawRoundedRect(rect, 12, 12)
        painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, text)

    def _draw_paths(
        self,
        painter: QtGui.QPainter,
        paths: dict[str, tuple[QtCore.QPointF, ...]],
        active_paths: set[str],
    ) -> None:
        active_pen = QtGui.QPen(QtGui.QColor("#bb4d36"), 3)
        painter.setPen(active_pen)
        for label in active_paths:
            polyline = paths.get(label)
            if not polyline or len(polyline) < 2:
                continue
            for start, end in zip(polyline, polyline[1:]):
                painter.drawLine(start, end)
            self._draw_arrow_head(painter, polyline[-2], polyline[-1])

    def _draw_arrow_head(
        self,
        painter: QtGui.QPainter,
        start: QtCore.QPointF,
        end: QtCore.QPointF,
    ) -> None:
        angle = QtCore.QLineF(start, end).angle()
        angle_rad_1 = math.radians(angle - 25)
        angle_rad_2 = math.radians(angle + 25)
        p1 = QtCore.QPointF(
            end.x() + 8 * math.cos(angle_rad_1),
            end.y() - 8 * math.sin(angle_rad_1),
        )
        p2 = QtCore.QPointF(
            end.x() + 8 * math.cos(angle_rad_2),
            end.y() - 8 * math.sin(angle_rad_2),
        )
        painter.drawLine(end, p1)
        painter.drawLine(end, p2)

    def _build_paths(
        self,
        memory: QtCore.QRectF,
        io_rect: QtCore.QRectF,
        alu: QtCore.QRectF,
        control: QtCore.QRectF,
        regs: dict[str, QtCore.QRectF],
    ) -> dict[str, tuple[QtCore.QPointF, ...]]:
        alu_center = self._anchor(alu, "center")
        control_center = self._anchor(control, "center")
        mbr_top = self._anchor(regs["MBR"], "top")
        mbr_bottom = self._anchor(regs["MBR"], "bottom")
        mbr_left = self._anchor(regs["MBR"], "left")
        mbr_right = self._anchor(regs["MBR"], "right")
        return {
            "pc_to_mar": (
                self._anchor(regs["PC"], "bottom"),
                self._anchor(regs["MAR"], "top"),
            ),
            "memory_to_mbr": (
                self._anchor(memory, "right"),
                QtCore.QPointF(memory.right() + 18, mbr_left.y()),
                mbr_left,
            ),
            "mbr_to_ir": (
                mbr_bottom,
                QtCore.QPointF(mbr_bottom.x(), self._anchor(regs["IR"], "top").y() - 18),
                self._anchor(regs["IR"], "top"),
            ),
            "mbr_to_ibr": (
                mbr_right,
                QtCore.QPointF(self._anchor(regs["IBR"], "left").x() - 18, mbr_right.y()),
                self._anchor(regs["IBR"], "left"),
            ),
            "mbr_to_mar": (
                mbr_left,
                QtCore.QPointF(self._anchor(regs["MAR"], "right").x() + 16, mbr_left.y()),
                self._anchor(regs["MAR"], "right"),
            ),
            "ibr_to_ir": (
                self._anchor(regs["IBR"], "bottom"),
                self._anchor(regs["IR"], "top"),
            ),
            "ibr_to_mar": (
                self._anchor(regs["IBR"], "left"),
                QtCore.QPointF(self._anchor(regs["MAR"], "right").x() + 20, self._anchor(regs["IBR"], "left").y()),
                self._anchor(regs["MAR"], "right"),
            ),
            "mq_to_ac": (
                self._anchor(regs["MQ"], "left"),
                self._anchor(regs["AC"], "right"),
            ),
            "mbr_to_mq": (
                mbr_top,
                QtCore.QPointF(self._anchor(regs["MQ"], "bottom").x(), mbr_top.y() - 20),
                self._anchor(regs["MQ"], "bottom"),
            ),
            "mbr_to_ac": (
                mbr_top,
                QtCore.QPointF(self._anchor(regs["AC"], "bottom").x(), mbr_top.y() - 20),
                self._anchor(regs["AC"], "bottom"),
            ),
            "ac_to_mbr": (
                self._anchor(regs["AC"], "bottom"),
                QtCore.QPointF(self._anchor(regs["AC"], "bottom").x(), mbr_top.y() - 18),
                mbr_top,
            ),
            "mbr_to_memory": (
                mbr_left,
                QtCore.QPointF(memory.right() + 18, mbr_left.y()),
                self._anchor(memory, "right"),
            ),
            "ac_to_alu": (
                self._anchor(regs["AC"], "bottom"),
                QtCore.QPointF(self._anchor(regs["AC"], "bottom").x(), alu_center.y()),
                alu_center,
            ),
            "mbr_to_alu": (
                mbr_top,
                QtCore.QPointF(mbr_top.x(), alu_center.y() + 16),
                alu_center,
            ),
            "mq_to_alu": (
                self._anchor(regs["MQ"], "bottom"),
                QtCore.QPointF(self._anchor(regs["MQ"], "bottom").x(), alu_center.y()),
                alu_center,
            ),
            "alu_to_ac": (
                alu_center,
                QtCore.QPointF(self._anchor(regs["AC"], "bottom").x(), alu_center.y()),
                self._anchor(regs["AC"], "bottom"),
            ),
            "alu_to_mq": (
                alu_center,
                QtCore.QPointF(self._anchor(regs["MQ"], "bottom").x(), alu_center.y()),
                self._anchor(regs["MQ"], "bottom"),
            ),
            "alu_to_mbr": (
                alu_center,
                QtCore.QPointF(mbr_top.x(), alu_center.y() + 18),
                mbr_top,
            ),
            "ac_to_control": (
                self._anchor(regs["AC"], "bottom"),
                QtCore.QPointF(self._anchor(regs["AC"], "bottom").x(), control_center.y() - 12),
                control_center,
            ),
            "control_to_pc": (
                control_center,
                QtCore.QPointF(self._anchor(regs["PC"], "right").x() + 16, control_center.y()),
                self._anchor(regs["PC"], "right"),
            ),
            "pc_loop": (
                self._anchor(regs["PC"], "left"),
                QtCore.QPointF(regs["PC"].left() - 18, regs["PC"].top() - 12),
                QtCore.QPointF(regs["PC"].right() + 18, regs["PC"].top() - 12),
                self._anchor(regs["PC"], "right"),
            ),
            "mbr_to_io": (
                mbr_right,
                QtCore.QPointF(io_rect.left() - 16, mbr_right.y()),
                self._anchor(io_rect, "left"),
            ),
        }

    def _anchor(self, rect: QtCore.QRectF, side: str) -> QtCore.QPointF:
        if side == "left":
            return QtCore.QPointF(rect.left(), rect.center().y())
        if side == "right":
            return QtCore.QPointF(rect.right(), rect.center().y())
        if side == "top":
            return QtCore.QPointF(rect.center().x(), rect.top())
        if side == "bottom":
            return QtCore.QPointF(rect.center().x(), rect.bottom())
        return rect.center()
