"""Built-in IAS sample programs for the GUI and demos."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.state_models import MemoryWordType
from app.utils import constants, validation


InstructionOperand = tuple[str, int | None] | None

_DATA_REFERENCE_MNEMONICS = {
    "LOAD MQ,M(X)",
    "STOR M(X)",
    "LOAD M(X)",
    "LOAD -M(X)",
    "LOAD |M(X)|",
    "LOAD -|M(X)|",
    "ADD M(X)",
    "ADD |M(X)|",
    "SUB M(X)",
    "SUB |M(X)|",
    "MUL M(X)",
    "DIV M(X)",
}
_INSTRUCTION_REFERENCE_MNEMONICS = {
    "JUMP M(X,0:19)",
    "JUMP M(X,20:39)",
    "JUMP+ M(X,0:19)",
    "JUMP+ M(X,20:39)",
    "STOR M(X,8:19)",
    "STOR M(X,28:39)",
}


@dataclass(frozen=True, slots=True)
class SampleMemoryEntry:
    address: int
    word_type: MemoryWordType
    left: InstructionOperand = None
    right: InstructionOperand = None
    value: int | None = None

    @classmethod
    def instruction(
        cls,
        address: int,
        left: InstructionOperand = None,
        right: InstructionOperand = None,
    ) -> "SampleMemoryEntry":
        return cls(address=address, word_type=MemoryWordType.INSTRUCTION, left=left, right=right)

    @classmethod
    def empty(cls, address: int) -> "SampleMemoryEntry":
        return cls(address=address, word_type=MemoryWordType.EMPTY)

    @classmethod
    def data(cls, address: int, value: int) -> "SampleMemoryEntry":
        return cls(address=address, word_type=MemoryWordType.DATA, value=value)

    def listing_line(self) -> str:
        if self.word_type is MemoryWordType.DATA:
            return f"M({self.address:03}) [Data] {self.value}"
        if self.word_type is MemoryWordType.EMPTY:
            return f"M({self.address:03}) [Empty] EMPTY | EMPTY"
        return (
            f"M({self.address:03}) [Instruction] "
            f"{SampleProgram.format_operand(self.left)} | {SampleProgram.format_operand(self.right)}"
        )


@dataclass(frozen=True, slots=True)
class SampleProgram:
    key: str
    title: str
    description: str
    memory_entries: tuple[SampleMemoryEntry, ...]
    start_address: int = 0
    notes: str | None = None

    def __post_init__(self) -> None:
        validation.ensure_address(self.start_address)

        seen_addresses: set[int] = set()
        instruction_addresses: set[int] = set()
        data_addresses: set[int] = set()
        for entry in self.memory_entries:
            validation.ensure_address(entry.address)
            if entry.address in seen_addresses:
                raise ValueError(f"Duplicate sample memory entry at M({entry.address}) in '{self.key}'.")
            seen_addresses.add(entry.address)

            if entry.word_type is MemoryWordType.DATA:
                if entry.value is None:
                    raise ValueError(f"Data sample entry at M({entry.address}) is missing a numeric value.")
                validation.ensure_signed_word(entry.value)
                if entry.left is not None or entry.right is not None:
                    raise ValueError(f"Data sample entry at M({entry.address}) cannot also define instructions.")
                data_addresses.add(entry.address)
                continue

            if entry.value is not None:
                raise ValueError(f"Instruction/empty sample entry at M({entry.address}) cannot define data.")
            instruction_addresses.add(entry.address)

        for entry in self.memory_entries:
            if entry.word_type is not MemoryWordType.INSTRUCTION:
                continue
            for operand in (entry.left, entry.right):
                if operand is None:
                    continue
                mnemonic, address = operand
                if mnemonic in _DATA_REFERENCE_MNEMONICS:
                    if address not in data_addresses:
                        raise ValueError(
                            f"Sample '{self.key}' references data address M({address}) from '{mnemonic}' "
                            "without a visible data word."
                        )
                elif mnemonic in _INSTRUCTION_REFERENCE_MNEMONICS:
                    if address not in instruction_addresses:
                        raise ValueError(
                            f"Sample '{self.key}' references instruction address M({address}) from '{mnemonic}' "
                            "without a visible instruction word."
                        )

    @property
    def instruction_words(self) -> dict[int, tuple[InstructionOperand, InstructionOperand]]:
        words: dict[int, tuple[InstructionOperand, InstructionOperand]] = {}
        for entry in self.memory_entries:
            if entry.word_type in {MemoryWordType.INSTRUCTION, MemoryWordType.EMPTY}:
                words[entry.address] = (entry.left, entry.right)
        return words

    @property
    def data_words(self) -> dict[int, int]:
        return {
            entry.address: entry.value
            for entry in self.memory_entries
            if entry.word_type is MemoryWordType.DATA and entry.value is not None
        }

    def instruction_listing(self) -> tuple[str, ...]:
        return tuple(
            entry.listing_line()
            for entry in self.memory_entries
            if entry.word_type in {MemoryWordType.INSTRUCTION, MemoryWordType.EMPTY}
        )

    def data_listing(self) -> tuple[str, ...]:
        return tuple(entry.listing_line() for entry in self.memory_entries if entry.word_type is MemoryWordType.DATA)

    def memory_listing(self) -> tuple[str, ...]:
        if not self.memory_entries:
            return ()
        by_address = {entry.address: entry for entry in self.memory_entries}
        start, count = self.memory_window()
        lines: list[str] = []
        for address in range(start, start + count):
            entry = by_address.get(address)
            if entry is None:
                lines.append(f"M({address:03}) [Empty] -")
            else:
                lines.append(entry.listing_line())
        return tuple(lines)

    def used_addresses(self) -> tuple[int, ...]:
        return tuple(sorted(entry.address for entry in self.memory_entries))

    def memory_window(self) -> tuple[int, int]:
        if not self.memory_entries:
            return self.start_address, 4
        addresses = self.used_addresses()
        start = addresses[0]
        count = addresses[-1] - start + 1
        count = max(4, min(count, min(64, constants.MEMORY_SIZE - start)))
        return start, count

    @staticmethod
    def format_operand(operand: InstructionOperand) -> str:
        if operand is None:
            return "EMPTY"
        mnemonic, address = operand
        return mnemonic.replace("X", str(address)) if address is not None else mnemonic


def _i(
    address: int,
    left: InstructionOperand = None,
    right: InstructionOperand = None,
) -> SampleMemoryEntry:
    return SampleMemoryEntry.instruction(address, left=left, right=right)


def _d(address: int, value: int) -> SampleMemoryEntry:
    return SampleMemoryEntry.data(address, value)


def _e(address: int) -> SampleMemoryEntry:
    return SampleMemoryEntry.empty(address)


SAMPLE_PROGRAMS: tuple[SampleProgram, ...] = (
    SampleProgram(
        key="add_store",
        title="Load + Add + Store",
        description="Loads the numeric value in M(16), adds the numeric value in M(17), and stores the result in M(18).",
        memory_entries=(
            _i(0, ("LOAD M(X)", 16), ("ADD M(X)", 17)),
            _i(1, ("STOR M(X)", 18), None),
            _d(16, 10),
            _d(17, 1),
            _d(18, 0),
        ),
        notes="Visible data flow: M(16)=10, M(17)=1, and M(18)=0 before execution. Step the program to watch AC load 10, add 1, then write 11 back to M(18).",
    ),
    SampleProgram(
        key="subtraction",
        title="Subtraction",
        description="Loads one visible data value, subtracts a second one, and stores the difference.",
        memory_entries=(
            _i(0, ("LOAD M(X)", 16), ("SUB M(X)", 17)),
            _i(1, ("STOR M(X)", 18), None),
            _d(16, 20),
            _d(17, 6),
            _d(18, 0),
        ),
    ),
    SampleProgram(
        key="multiplication",
        title="Multiplication",
        description="Loads MQ from visible data memory, multiplies by another visible data value, then stores the low 40-bit product.",
        memory_entries=(
            _i(0, ("LOAD MQ,M(X)", 16), ("MUL M(X)", 17)),
            _i(1, ("LOAD MQ", None), ("STOR M(X)", 18)),
            _d(16, 6),
            _d(17, 7),
            _d(18, 0),
        ),
    ),
    SampleProgram(
        key="jump",
        title="Jump",
        description="Unconditionally jumps to another visible instruction word and skips an earlier store.",
        memory_entries=(
            _i(0, ("JUMP M(X,0:19)", 2), None),
            _i(1, ("LOAD M(X)", 16), ("STOR M(X)", 18)),
            _i(2, ("LOAD M(X)", 17), ("STOR M(X)", 18)),
            _d(16, 99),
            _d(17, 42),
            _d(18, 0),
        ),
    ),
    SampleProgram(
        key="conditional_branch",
        title="Conditional Branch",
        description="Uses JUMP+ to branch when AC is nonnegative, with all visible instruction and data addresses inside the same memory window.",
        memory_entries=(
            _i(0, ("LOAD M(X)", 16), ("JUMP+ M(X,0:19)", 2)),
            _i(1, ("LOAD M(X)", 17), ("STOR M(X)", 19)),
            _i(2, ("LOAD M(X)", 18), ("STOR M(X)", 19)),
            _d(16, 1),
            _d(17, 99),
            _d(18, 7),
            _d(19, 0),
        ),
    ),
    SampleProgram(
        key="looping_accumulator",
        title="Looping Accumulator",
        description="Adds the visible counter M(17) into the running total M(18), increments the counter by M(19), and stops once the counter reaches the limit in M(16).",
        memory_entries=(
            _i(0, ("LOAD M(X)", 18), ("ADD M(X)", 17)),
            _i(1, ("STOR M(X)", 18), ("LOAD M(X)", 17)),
            _i(2, ("SUB M(X)", 16), ("JUMP+ M(X,0:19)", 5)),
            _i(3, ("LOAD M(X)", 17), ("ADD M(X)", 19)),
            _i(4, ("STOR M(X)", 17), ("JUMP M(X,0:19)", 0)),
            _e(5),
            _d(16, 10),
            _d(17, 1),
            _d(18, 0),
            _d(19, 1),
        ),
        notes=(
            "Loop data: M(16)=10 is the limit, M(17)=1 is the counter, M(18)=0 is the running total, "
            "and M(19)=1 is the increment. The machine repeatedly adds the counter into M(18), bumps "
            "the counter, and halts when execution reaches the visible empty word at M(5)."
        ),
    ),
)

_BY_KEY = {program.key: program for program in SAMPLE_PROGRAMS}


def all_sample_programs() -> tuple[SampleProgram, ...]:
    return SAMPLE_PROGRAMS


def get_sample_program(key: str) -> SampleProgram:
    try:
        return _BY_KEY[key]
    except KeyError as exc:
        raise KeyError(f"Unknown sample program: {key}") from exc
