"""Shared dataclasses for the IAS emulator core."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class MemoryWordType(str, Enum):
    """Logical interpretation of a 40-bit IAS memory word."""

    EMPTY = "empty"
    INSTRUCTION = "instruction"
    DATA = "data"

    @property
    def label(self) -> str:
        return self.value.title()


@dataclass(frozen=True, slots=True)
class MemoryWordState:
    address: int
    raw_word: int
    word_type: MemoryWordType
    signed_value: int


@dataclass(frozen=True, slots=True)
class DecodedInstruction:
    raw: int
    opcode: int
    opcode_bits: str
    address: int
    address_bits: str
    mnemonic: str
    symbolic: str
    description: str
    category: str
    uses_address: bool
    is_empty: bool = False
    half: str | None = None


@dataclass(frozen=True, slots=True)
class DecodedWord:
    address: int
    raw_word: int
    word_type: MemoryWordType
    signed_value: int
    left: DecodedInstruction | None = None
    right: DecodedInstruction | None = None


@dataclass(frozen=True, slots=True)
class MemoryAccess:
    kind: str
    address: int
    word_type: MemoryWordType
    raw_word: int
    signed_value: int
    description: str


@dataclass(frozen=True, slots=True)
class RegisterState:
    name: str
    width: int
    raw: int
    signed_value: int | None


@dataclass(frozen=True, slots=True)
class MicroOperation:
    phase: str
    description: str
    code: str = ""
    active_components: tuple[str, ...] = ()
    data_paths: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ExecutionSnapshot:
    status: str
    next_source: str
    program_counter: int
    current_word_address: int | None
    current_instruction: DecodedInstruction | None
    registers: dict[str, RegisterState]
    pending_ibr: bool
    last_micro_operation: MicroOperation | None
    cycle_micro_operations: tuple[MicroOperation, ...]
    current_micro_index: int
    pending_micro_count: int
    output_log: tuple[str, ...]
    pending_input_count: int
    input_queue: tuple[int, ...]
    last_memory_access: MemoryAccess | None = None
    recent_memory_accesses: tuple[MemoryAccess, ...] = ()
    message: str | None = None
