"""IAS fetch/decode/execute scheduling and state flow."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable

from app.core.decoder import InstructionDecoder
from app.core.io_device import IODevice
from app.core.memory import Memory
from app.core.microcode import MicrocodeEngine, NextInstructionSource, PlannedMicroOperation
from app.core.registers import IASRegisters
from app.core.state_models import (
    DecodedInstruction,
    ExecutionSnapshot,
    MemoryAccess,
    MemoryWordState,
    MemoryWordType,
    MicroOperation,
)
from app.utils import bit_utils, constants, validation


ADDRESS_MODIFY_MNEMONICS = {"STOR M(X,8:19)", "STOR M(X,28:39)"}


@dataclass(slots=True)
class CycleContext:
    source: NextInstructionSource
    word_address: int
    instruction: DecodedInstruction
    raw_word: int | None
    right_instruction_raw: int


@dataclass(slots=True)
class ScheduledMicroOperation:
    operation: MicroOperation
    callback: Callable[[], None]


class ExecutionEngine:
    """Executes IAS instructions as micro-operations."""

    def __init__(
        self,
        registers: IASRegisters,
        memory: Memory,
        decoder: InstructionDecoder,
        microcode: MicrocodeEngine,
        io_device: IODevice,
    ) -> None:
        self.registers = registers
        self.memory = memory
        self.decoder = decoder
        self.microcode = microcode
        self.io_device = io_device
        self.reset()

    def reset(self) -> None:
        self.registers.reset()
        self._scheduled_micro_ops: deque[ScheduledMicroOperation] = deque()
        self._recent_memory_accesses: deque[MemoryAccess] = deque(maxlen=8)
        self.pending_ibr = False
        self.next_source = NextInstructionSource.MEMORY_LEFT
        self.status = "idle"
        self.current_instruction: DecodedInstruction | None = None
        self.current_word_address: int | None = None
        self.last_micro_operation: MicroOperation | None = None
        self.last_memory_access: MemoryAccess | None = None
        self.cycle_micro_operations: tuple[MicroOperation, ...] = ()
        self.current_micro_index = -1
        self.message: str | None = None
        self._current_cycle_source: NextInstructionSource | None = None
        self._branch_taken = False
        self._branch_source: NextInstructionSource | None = None

    def snapshot(self) -> ExecutionSnapshot:
        return ExecutionSnapshot(
            status=self.status,
            next_source=self.next_source.value,
            program_counter=self.registers.read("PC"),
            current_word_address=self.current_word_address,
            current_instruction=self.current_instruction,
            registers=self.registers.snapshot(),
            pending_ibr=self.pending_ibr,
            last_micro_operation=self.last_micro_operation,
            cycle_micro_operations=self.cycle_micro_operations,
            current_micro_index=self.current_micro_index,
            pending_micro_count=len(self._scheduled_micro_ops),
            output_log=self.io_device.output_log(),
            pending_input_count=self.io_device.pending_input_count(),
            input_queue=self.io_device.input_queue(),
            last_memory_access=self.last_memory_access,
            recent_memory_accesses=tuple(self._recent_memory_accesses),
            message=self.message,
        )

    def pause(self) -> ExecutionSnapshot:
        self.status = "paused"
        return self.snapshot()

    def stop(self) -> ExecutionSnapshot:
        self.status = "stopped"
        return self.snapshot()

    def run(
        self,
        max_steps: int | None = None,
        by_instruction: bool = False,
    ) -> ExecutionSnapshot:
        self.status = "running"
        steps = 0
        while self.status == "running":
            if max_steps is not None and steps >= max_steps:
                self.status = "paused"
                break
            snapshot = self.step_instruction() if by_instruction else self.step_micro_operation()
            steps += 1
            if snapshot.status in {"halted", "error"}:
                return snapshot
        return self.snapshot()

    def step_instruction(self) -> ExecutionSnapshot:
        executed_any = False
        while True:
            before_pending = len(self._scheduled_micro_ops)
            snapshot = self.step_micro_operation()
            after_pending = snapshot.pending_micro_count
            if snapshot.status in {"halted", "error"}:
                return snapshot
            if before_pending or after_pending:
                executed_any = True
            if executed_any and after_pending == 0:
                return snapshot

    def step_micro_operation(self) -> ExecutionSnapshot:
        if self.status in {"halted", "error"} and not self._scheduled_micro_ops:
            return self.snapshot()

        if not self._scheduled_micro_ops:
            if not self._queue_next_instruction_cycle():
                return self.snapshot()

        scheduled = self._scheduled_micro_ops.popleft()
        try:
            scheduled.callback()
        except Exception as exc:
            self.status = "error"
            self.message = str(exc)
            self.io_device.append_output(f"ERROR: {exc}")
            return self.snapshot()

        self.last_micro_operation = scheduled.operation
        self.current_micro_index += 1
        if self.status not in {"running", "halted", "error"}:
            self.status = "paused"

        if not self._scheduled_micro_ops:
            self._finish_instruction_cycle()

        return self.snapshot()

    def _queue_next_instruction_cycle(self) -> bool:
        context = self._build_cycle_context()
        if context is None:
            return False

        instruction = context.instruction
        if instruction.is_empty:
            self.status = "halted"
            self.message = (
                f"Encountered empty {instruction.half or 'instruction'} half at M({context.word_address})."
            )
            self.io_device.append_output(self.message)
            return False
        if instruction.category == "Unknown":
            self.status = "error"
            self.message = (
                f"Unknown opcode {instruction.opcode_bits} at M({context.word_address}) {instruction.half or ''}."
            )
            self.io_device.append_output(self.message)
            return False

        branch_taken = None
        if instruction.mnemonic.startswith("JUMP+"):
            branch_taken = self.registers.read_signed("AC") >= 0

        fetch_plan = self.microcode.build_fetch_plan(
            context.source,
            has_right_instruction=context.right_instruction_raw != 0,
        )
        execute_plan = self.microcode.build_execute_plan(instruction, branch_taken=branch_taken)

        self._scheduled_micro_ops = deque(
            self._materialize_plan(context, fetch_plan + execute_plan)
        )
        self._current_cycle_source = context.source
        self.current_instruction = instruction
        self.current_word_address = context.word_address
        self.cycle_micro_operations = tuple(item.operation for item in fetch_plan + execute_plan)
        self.current_micro_index = -1
        self.last_micro_operation = None
        self.message = None
        self._branch_taken = False
        self._branch_source = None
        return True

    def _build_cycle_context(self) -> CycleContext | None:
        source = self.next_source
        pc = self.registers.read("PC")
        if source is NextInstructionSource.IBR_RIGHT:
            instruction_raw = self.registers.read("IBR")
            instruction = self.decoder.decode_instruction(instruction_raw, half="right")
            return CycleContext(
                source=source,
                word_address=pc,
                instruction=instruction,
                raw_word=None,
                right_instruction_raw=0,
            )

        raw_word = self.memory.read_word(pc)
        left_raw, right_raw = bit_utils.split_word(raw_word)
        if source is NextInstructionSource.MEMORY_LEFT:
            instruction = self.decoder.decode_instruction(left_raw, half="left")
            return CycleContext(
                source=source,
                word_address=pc,
                instruction=instruction,
                raw_word=raw_word,
                right_instruction_raw=right_raw,
            )

        instruction = self.decoder.decode_instruction(right_raw, half="right")
        return CycleContext(
            source=source,
            word_address=pc,
            instruction=instruction,
            raw_word=raw_word,
            right_instruction_raw=0,
        )

    def _materialize_plan(
        self,
        context: CycleContext,
        plan: list[PlannedMicroOperation],
    ) -> list[ScheduledMicroOperation]:
        scheduled: list[ScheduledMicroOperation] = []
        for item in plan:
            scheduled.append(
                ScheduledMicroOperation(
                    operation=item.operation,
                    callback=self._make_callback(item.key, context),
                )
            )
        return scheduled

    def _make_callback(self, key: str, context: CycleContext) -> Callable[[], None]:
        def callback() -> None:
            if key.startswith("fetch."):
                self._execute_fetch_micro_op(key, context)
                return
            self._execute_execute_micro_op(key, context)

        return callback

    def _execute_fetch_micro_op(self, key: str, context: CycleContext) -> None:
        if key == "fetch.mar_from_pc":
            self.registers.write("MAR", self.registers.read("PC"))
            return
        if key == "fetch.mbr_from_memory":
            state = self.memory.read_state(self.registers.read("MAR"))
            self.registers.write("MBR", state.raw_word)
            self._record_memory_access(
                "instruction_fetch",
                state,
                self._describe_instruction_fetch(state),
            )
            return
        if key == "fetch.ibr_from_mbr_right":
            self.registers.write("IBR", context.right_instruction_raw)
            self.pending_ibr = context.right_instruction_raw != 0
            return
        if key in {"fetch.ir_from_left_opcode", "fetch.ir_from_right_opcode", "fetch.ir_from_ibr_opcode"}:
            self.registers.write("IR", context.instruction.opcode)
            return
        if key in {
            "fetch.mar_from_left_address",
            "fetch.mar_from_right_address",
            "fetch.mar_from_ibr_address",
        }:
            self.registers.write("MAR", context.instruction.address)
            return
        if key == "fetch.pc_increment_after_ibr":
            self.registers.increment_pc()
            self.registers.write("IBR", 0)
            self.pending_ibr = False
            return
        if key == "fetch.pc_increment_after_memory_right":
            self.registers.increment_pc()
            return
        raise RuntimeError(f"Unhandled fetch micro-operation: {key}")

    def _execute_execute_micro_op(self, key: str, context: CycleContext) -> None:
        if key == "exec.memory_to_mbr":
            state = self.memory.read_state(self.registers.read("MAR"))
            self.registers.write("MBR", state.raw_word)
            self._record_memory_access(
                "instruction_read" if context.instruction.mnemonic in ADDRESS_MODIFY_MNEMONICS else "data_read",
                state,
                self._describe_execute_read(context.instruction, state),
            )
            return
        if key == "exec.ac_from_mq":
            self.registers.write("AC", self.registers.read("MQ"))
            return
        if key == "exec.mq_from_mbr":
            self.registers.write("MQ", self.registers.read("MBR"))
            return
        if key == "exec.mbr_from_ac":
            self.registers.write("MBR", self.registers.read("AC"))
            return
        if key == "exec.memory_from_mbr":
            address = self.registers.read("MAR")
            raw_word = self.registers.read("MBR")
            if context.instruction.mnemonic == "STOR M(X)":
                self.memory.write_word(address, raw_word, word_type=MemoryWordType.DATA)
                state = self.memory.read_state(address)
                description = f"Wrote data to M({address}): {state.signed_value}"
                kind = "data_write"
            else:
                word_type = MemoryWordType.EMPTY if raw_word == 0 else MemoryWordType.INSTRUCTION
                self.memory.write_word(address, raw_word, word_type=word_type)
                state = self.memory.read_state(address)
                description = f"Wrote instruction word to M({address}): {self._instruction_pair_text(raw_word)}"
                kind = "instruction_write"
            self._record_memory_access(kind, state, description)
            return
        if key == "exec.ac_from_mbr":
            self.registers.write("AC", self.registers.read("MBR"))
            return
        if key == "exec.ac_from_neg_mbr":
            self.registers.write_signed("AC", -self.registers.read_signed("MBR"))
            return
        if key == "exec.ac_from_abs_mbr":
            self.registers.write_signed("AC", abs(self.registers.read_signed("MBR")))
            return
        if key == "exec.ac_from_neg_abs_mbr":
            self.registers.write_signed("AC", -abs(self.registers.read_signed("MBR")))
            return
        if key == "exec.ac_add_mbr":
            self.registers.write_signed(
                "AC",
                self.registers.read_signed("AC") + self.registers.read_signed("MBR"),
            )
            return
        if key == "exec.ac_add_abs_mbr":
            self.registers.write_signed(
                "AC",
                self.registers.read_signed("AC") + abs(self.registers.read_signed("MBR")),
            )
            return
        if key == "exec.ac_sub_mbr":
            self.registers.write_signed(
                "AC",
                self.registers.read_signed("AC") - self.registers.read_signed("MBR"),
            )
            return
        if key == "exec.ac_sub_abs_mbr":
            self.registers.write_signed(
                "AC",
                self.registers.read_signed("AC") - abs(self.registers.read_signed("MBR")),
            )
            return
        if key == "exec.mul_result_to_ac_mq":
            product = self.registers.read_signed("MQ") * self.registers.read_signed("MBR")
            raw_product = bit_utils.signed_to_unsigned(product, constants.WORD_BITS * 2)
            ac_value = bit_utils.high_word(raw_product, constants.WORD_BITS * 2, constants.WORD_BITS)
            mq_value = bit_utils.low_word(raw_product, constants.WORD_BITS)
            self.registers.write("AC", ac_value)
            self.registers.write("MQ", mq_value)
            return
        if key == "exec.div_result_to_ac_mq":
            dividend = self.registers.read_signed("AC")
            divisor = self.registers.read_signed("MBR")
            if divisor == 0:
                raise ZeroDivisionError("Division by zero in DIV M(X).")
            quotient_sign = -1 if (dividend < 0) ^ (divisor < 0) else 1
            quotient = quotient_sign * (abs(dividend) // abs(divisor))
            remainder = dividend - (quotient * divisor)
            self.registers.write_signed("MQ", quotient)
            self.registers.write_signed("AC", remainder)
            return
        if key == "exec.ac_lsh":
            self.registers.write("AC", self.registers.read("AC") << 1)
            return
        if key == "exec.ac_rsh":
            self.registers.write_signed("AC", self.registers.read_signed("AC") >> 1)
            return
        if key == "exec.jump_left":
            self._apply_branch(context.instruction.address, NextInstructionSource.MEMORY_LEFT)
            return
        if key == "exec.jump_right":
            self._apply_branch(context.instruction.address, NextInstructionSource.MEMORY_RIGHT)
            return
        if key == "exec.jump_plus_left.taken":
            self._apply_branch(context.instruction.address, NextInstructionSource.MEMORY_LEFT)
            return
        if key == "exec.jump_plus_right.taken":
            self._apply_branch(context.instruction.address, NextInstructionSource.MEMORY_RIGHT)
            return
        if key in {"exec.jump_plus_left.not_taken", "exec.jump_plus_right.not_taken"}:
            return
        if key == "exec.mbr_left_address_from_ac":
            address_bits = self.registers.read("AC") & constants.ADDRESS_MASK
            mbr_word = self.registers.read("MBR")
            left_instruction, right_instruction = bit_utils.split_word(mbr_word)
            opcode, _ = bit_utils.split_instruction(left_instruction)
            updated_left = bit_utils.compose_instruction(opcode, address_bits)
            self.registers.write("MBR", bit_utils.compose_word(updated_left, right_instruction))
            return
        if key == "exec.mbr_right_address_from_ac":
            address_bits = self.registers.read("AC") & constants.ADDRESS_MASK
            mbr_word = self.registers.read("MBR")
            left_instruction, right_instruction = bit_utils.split_word(mbr_word)
            opcode, _ = bit_utils.split_instruction(right_instruction)
            updated_right = bit_utils.compose_instruction(opcode, address_bits)
            self.registers.write("MBR", bit_utils.compose_word(left_instruction, updated_right))
            return
        raise RuntimeError(f"Unhandled execute micro-operation: {key}")

    def _apply_branch(self, address: int, next_source: NextInstructionSource) -> None:
        validation.ensure_address(address)
        self.registers.write("PC", address)
        self.registers.write("IBR", 0)
        self.pending_ibr = False
        self._branch_taken = True
        self._branch_source = next_source

    def _finish_instruction_cycle(self) -> None:
        source = self._current_cycle_source
        if source is None:
            return

        if self._branch_taken and self._branch_source is not None:
            self.next_source = self._branch_source
        elif source is NextInstructionSource.MEMORY_LEFT:
            if self.pending_ibr:
                self.next_source = NextInstructionSource.IBR_RIGHT
            else:
                self.registers.increment_pc()
                self.next_source = NextInstructionSource.MEMORY_LEFT
        else:
            self.next_source = NextInstructionSource.MEMORY_LEFT

        self._current_cycle_source = None

    def _record_memory_access(
        self,
        kind: str,
        state: MemoryWordState,
        description: str,
    ) -> None:
        access = MemoryAccess(
            kind=kind,
            address=state.address,
            word_type=state.word_type,
            raw_word=state.raw_word,
            signed_value=state.signed_value,
            description=description,
        )
        self.last_memory_access = access
        self._recent_memory_accesses.append(access)
        if kind in {"data_read", "data_write"}:
            self.io_device.append_output(description)

    def _describe_instruction_fetch(self, state: MemoryWordState) -> str:
        if state.word_type is MemoryWordType.INSTRUCTION:
            return f"Fetched instruction word from M({state.address}): {self._instruction_pair_text(state.raw_word)}"
        if state.word_type is MemoryWordType.DATA:
            return f"Fetched data word from M({state.address}) as an instruction source: {state.signed_value}"
        return f"Fetched empty word from M({state.address})."

    def _describe_execute_read(
        self,
        instruction: DecodedInstruction,
        state: MemoryWordState,
    ) -> str:
        if instruction.mnemonic in ADDRESS_MODIFY_MNEMONICS:
            if state.word_type is MemoryWordType.INSTRUCTION:
                return (
                    f"Read instruction word from M({state.address}) for address update: "
                    f"{self._instruction_pair_text(state.raw_word)}"
                )
            if state.word_type is MemoryWordType.DATA:
                return f"Read data word from M({state.address}) for address update: {state.signed_value}"
            return f"Read empty word from M({state.address}) for address update."

        if state.word_type is MemoryWordType.DATA:
            return f"Read data from M({state.address}): {state.signed_value}"
        if state.word_type is MemoryWordType.EMPTY:
            return f"Read empty word from M({state.address}) as data: 0"
        return f"Read instruction word from M({state.address}) as data: {state.signed_value}"

    def _instruction_pair_text(self, raw_word: int) -> str:
        left_raw, right_raw = bit_utils.split_word(raw_word)
        left = self.decoder.decode_instruction(left_raw, half="left").symbolic
        right = self.decoder.decode_instruction(right_raw, half="right").symbolic
        return f"{left} | {right}"
