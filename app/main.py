"""Application entrypoint for the IAS emulator."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6 import QtWidgets

from app.core.ias_machine import IASMachine
from app.core.state_models import MemoryWordType
from app.gui.main_window import IASMainWindow
from app.gui.theme import build_app_font
from app.utils import formatting


def run_cli_demo() -> None:
    machine = IASMachine()
    machine.load_demo_program()

    print("IAS emulator core demo")
    print("=====================")
    print("Program words:")
    for row in machine.memory_dump(0, 20):
        raw_bits = (
            formatting.format_instruction_word_bits(row.raw_word)
            if row.word_type is MemoryWordType.INSTRUCTION
            else formatting.format_raw_word_bits(row.raw_word)
        )
        left = row.left.symbolic if row.left is not None else row.word_type.label
        right = row.right.symbolic if row.right is not None else row.word_type.label
        print(
            f"M({row.address:03}) [{row.word_type.label}] {raw_bits}"
            f" | left={left}"
            f" | right={right}"
        )

    print("\nData words:")
    for address in (16, 17, 18):
        raw = machine.read_word(address)
        print(
            f"M({address}) raw={formatting.format_hex(raw, 40)}"
            f" signed={machine.read_signed(address)}"
        )

    print("\nStepping by instruction:")
    for step in range(1, 4):
        snapshot = machine.step_instruction()
        current = snapshot.current_instruction.symbolic if snapshot.current_instruction else "None"
        ac = snapshot.registers["AC"]
        mq = snapshot.registers["MQ"]
        print(
            f"Step {step}: status={snapshot.status} current={current}"
            f" PC={snapshot.program_counter}"
            f" AC={ac.signed_value} MQ={mq.signed_value}"
        )
        if snapshot.status in {"halted", "error"}:
            break

    result = machine.read_signed(18)
    print(f"\nStored result at M(18): {result}")
    print("\nLast micro-op cycle:")
    for index, micro_op in enumerate(snapshot.cycle_micro_operations, start=1):
        marker = "*" if index - 1 == snapshot.current_micro_index else " "
        print(f"{marker} [{micro_op.phase}] {micro_op.description}")


def main() -> int:
    if "--cli" in sys.argv:
        run_cli_demo()
        return 0

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("IAS Computer Emulator")
    app.setFont(build_app_font())
    window = IASMainWindow()
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
