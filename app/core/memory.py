"""IAS 40-bit word-addressable memory."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.state_models import MemoryWordState, MemoryWordType
from app.utils import bit_utils, constants, validation


@dataclass(slots=True)
class MemoryCell:
    raw_word: int = 0
    word_type: MemoryWordType = MemoryWordType.EMPTY


class Memory:
    """Stores IAS words plus their instruction/data interpretation."""

    def __init__(self, size: int = constants.MEMORY_SIZE) -> None:
        self.size = size
        self._cells = [MemoryCell() for _ in range(size)]

    def reset(self) -> None:
        self._cells = [MemoryCell() for _ in range(self.size)]

    def read_word(self, address: int) -> int:
        validation.ensure_address(address)
        return self._cells[address].raw_word

    def read_word_type(self, address: int) -> MemoryWordType:
        validation.ensure_address(address)
        return self._cells[address].word_type

    def read_state(self, address: int) -> MemoryWordState:
        validation.ensure_address(address)
        cell = self._cells[address]
        return MemoryWordState(
            address=address,
            raw_word=cell.raw_word,
            word_type=cell.word_type,
            signed_value=bit_utils.unsigned_to_signed(cell.raw_word, constants.WORD_BITS),
        )

    def write_word(
        self,
        address: int,
        word: int,
        word_type: MemoryWordType | None = None,
    ) -> None:
        validation.ensure_address(address)
        validation.ensure_unsigned(word, constants.WORD_BITS, "Memory word")
        normalized_word = bit_utils.wrap_unsigned(word, constants.WORD_BITS)
        if word_type is None:
            if normalized_word == 0:
                word_type = MemoryWordType.EMPTY
            else:
                current_type = self._cells[address].word_type
                word_type = (
                    current_type if current_type is not MemoryWordType.EMPTY else MemoryWordType.INSTRUCTION
                )
        elif word_type is MemoryWordType.EMPTY and normalized_word != 0:
            raise validation.ValidationError("Empty memory words must have a raw value of 0.")

        self._cells[address] = MemoryCell(raw_word=normalized_word, word_type=word_type)

    def read_signed(self, address: int) -> int:
        return bit_utils.unsigned_to_signed(self.read_word(address), constants.WORD_BITS)

    def write_signed(self, address: int, value: int) -> None:
        validation.ensure_address(address)
        validation.ensure_signed_word(value)
        self.write_word(
            address,
            bit_utils.signed_to_unsigned(value, constants.WORD_BITS),
            word_type=MemoryWordType.DATA,
        )

    def write_instruction_halves(
        self,
        address: int,
        left_instruction: int = 0,
        right_instruction: int = 0,
    ) -> None:
        word = bit_utils.compose_word(left_instruction, right_instruction)
        word_type = (
            MemoryWordType.EMPTY
            if left_instruction == 0 and right_instruction == 0
            else MemoryWordType.INSTRUCTION
        )
        self.write_word(address, word, word_type=word_type)

    def read_left_instruction(self, address: int) -> int:
        left, _ = bit_utils.split_word(self.read_word(address))
        return left

    def read_right_instruction(self, address: int) -> int:
        _, right = bit_utils.split_word(self.read_word(address))
        return right

    def write_left_address_field(self, address: int, new_address: int) -> None:
        validation.ensure_address(address)
        validation.ensure_unsigned(new_address, constants.ADDRESS_BITS, "Instruction address")
        left, right = bit_utils.split_word(self.read_word(address))
        opcode, _ = bit_utils.split_instruction(left)
        self.write_instruction_halves(address, bit_utils.compose_instruction(opcode, new_address), right)

    def write_right_address_field(self, address: int, new_address: int) -> None:
        validation.ensure_address(address)
        validation.ensure_unsigned(new_address, constants.ADDRESS_BITS, "Instruction address")
        left, right = bit_utils.split_word(self.read_word(address))
        opcode, _ = bit_utils.split_instruction(right)
        self.write_instruction_halves(address, left, bit_utils.compose_instruction(opcode, new_address))

    def load_words(
        self,
        words: dict[int, int],
        word_types: dict[int, MemoryWordType] | None = None,
    ) -> None:
        for address, word in words.items():
            self.write_word(address, word, word_type=word_types[address] if word_types else None)
