"""High-level IAS machine facade used by applications."""

from __future__ import annotations

from app.core.decoder import InstructionDecoder
from app.core.encoder import InstructionEncoder
from app.core.execution_engine import ExecutionEngine
from app.core.io_device import IODevice
from app.core.memory import Memory
from app.core.microcode import MicrocodeEngine
from app.core.registers import IASRegisters
from app.core.sample_programs import SampleProgram, all_sample_programs, get_sample_program
from app.core.state_models import DecodedInstruction, DecodedWord, ExecutionSnapshot, MemoryWordType
from app.utils import constants, validation


class IASMachine:
    """Composes all IAS core subsystems behind a single interface."""

    def __init__(self) -> None:
        self.memory = Memory()
        self.registers = IASRegisters()
        self.decoder = InstructionDecoder()
        self.encoder = InstructionEncoder()
        self.io_device = IODevice()
        self.microcode = MicrocodeEngine()
        self.engine = ExecutionEngine(
            registers=self.registers,
            memory=self.memory,
            decoder=self.decoder,
            microcode=self.microcode,
            io_device=self.io_device,
        )

    def reset(self, clear_memory: bool = False, clear_io: bool = False) -> ExecutionSnapshot:
        if clear_memory:
            self.memory.reset()
        if clear_io:
            self.io_device.reset()
        self.engine.reset()
        return self.snapshot()

    def snapshot(self) -> ExecutionSnapshot:
        return self.engine.snapshot()

    def step_micro_operation(self) -> ExecutionSnapshot:
        return self.engine.step_micro_operation()

    def step_instruction(self) -> ExecutionSnapshot:
        return self.engine.step_instruction()

    def run(self, max_steps: int | None = None, by_instruction: bool = False) -> ExecutionSnapshot:
        return self.engine.run(max_steps=max_steps, by_instruction=by_instruction)

    def pause(self) -> ExecutionSnapshot:
        return self.engine.pause()

    def stop(self) -> ExecutionSnapshot:
        return self.engine.stop()

    def read_word(self, address: int) -> int:
        return self.memory.read_word(address)

    def read_signed(self, address: int) -> int:
        return self.memory.read_signed(address)

    def decode_word(self, address: int) -> DecodedWord:
        return self.decoder.decode_memory_state(self.memory.read_state(address))

    def write_word(
        self,
        address: int,
        word: int,
        word_type: MemoryWordType | None = None,
    ) -> None:
        self.memory.write_word(address, word, word_type=word_type)

    def write_data_word(self, address: int, value: int) -> None:
        self.memory.write_signed(address, value)

    def write_instruction_pair(
        self,
        address: int,
        left: tuple[str, int | None] | None = None,
        right: tuple[str, int | None] | None = None,
    ) -> int:
        validation.ensure_address(address)
        encoded_word = self.encoder.encode_instruction_pair(left=left, right=right)
        left_instruction = self.encoder.encode_instruction(*left) if left is not None else 0
        right_instruction = self.encoder.encode_instruction(*right) if right is not None else 0
        self.memory.write_instruction_halves(address, left_instruction, right_instruction)
        return encoded_word

    def load_program(
        self,
        instruction_words: dict[int, tuple[tuple[str, int | None] | None, tuple[str, int | None] | None]],
        data_words: dict[int, int] | None = None,
        start_address: int = 0,
        clear_memory: bool = True,
        clear_io: bool = True,
    ) -> ExecutionSnapshot:
        validation.ensure_address(start_address)
        if clear_memory:
            self.memory.reset()
        if clear_io:
            self.io_device.reset()
        for address, (left, right) in instruction_words.items():
            self.write_instruction_pair(address, left=left, right=right)
        for address, value in (data_words or {}).items():
            self.write_data_word(address, value)
        self.engine.reset()
        self.registers.write("PC", start_address)
        self.io_device.append_output(
            f"Loaded program at M({start_address}) with {len(instruction_words)} instruction word(s)."
        )
        return self.snapshot()

    def load_raw_words(
        self,
        words: dict[int, int],
        start_address: int = 0,
        clear_io: bool = True,
    ) -> ExecutionSnapshot:
        validation.ensure_address(start_address)
        self.memory.reset()
        if clear_io:
            self.io_device.reset()
        self.memory.load_words(words)
        self.engine.reset()
        self.registers.write("PC", start_address)
        return self.snapshot()

    def encode_instruction(self, mnemonic: str, address: int | None = None) -> int:
        return self.encoder.encode_instruction(mnemonic, address)

    def decode_instruction(self, instruction: int, half: str | None = None) -> DecodedInstruction:
        return self.decoder.decode_instruction(instruction, half=half)

    def queue_input(self, value: int) -> None:
        self.io_device.enqueue_input(value)

    def clear_output(self) -> None:
        self.io_device.clear_output()

    def memory_dump(self, start: int = 0, count: int = 8) -> list[DecodedWord]:
        rows: list[DecodedWord] = []
        for address in range(start, min(start + count, constants.MEMORY_SIZE)):
            rows.append(self.decode_word(address))
        return rows

    def available_samples(self) -> tuple[SampleProgram, ...]:
        return all_sample_programs()

    def load_sample_program(self, key: str) -> ExecutionSnapshot:
        sample = get_sample_program(key)
        snapshot = self.load_program(
            sample.instruction_words,
            data_words=sample.data_words,
            start_address=sample.start_address,
        )
        instruction_count = sum(
            1 for entry in sample.memory_entries if entry.word_type in {MemoryWordType.INSTRUCTION, MemoryWordType.EMPTY}
        )
        data_count = len(sample.data_words)
        window_start, window_count = sample.memory_window()
        self.io_device.append_output(
            f"Loaded sample '{sample.title}' with {instruction_count} visible instruction word(s), "
            f"{data_count} visible data word(s), and memory window M({window_start})..M({window_start + window_count - 1})."
        )
        return snapshot

    def load_demo_program(self) -> ExecutionSnapshot:
        return self.load_sample_program("add_store")
