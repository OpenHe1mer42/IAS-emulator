"""Formatting helpers for IAS values."""

from __future__ import annotations

from app.utils import bit_utils, constants


def group_bit_string(bit_string: str, group_sizes: tuple[int, ...]) -> str:
    pieces: list[str] = []
    index = 0
    for size in group_sizes:
        pieces.append(bit_string[index : index + size])
        index += size
    return " ".join(piece for piece in pieces if piece)


def format_binary(value: int, width: int) -> str:
    return f"{bit_utils.wrap_unsigned(value, width):0{width}b}"


def format_instruction_bits(instruction: int) -> str:
    bits = format_binary(instruction, constants.HALF_WORD_BITS)
    return group_bit_string(bits, (constants.OPCODE_BITS, constants.ADDRESS_BITS))


def format_instruction_word_bits(word: int) -> str:
    left, right = bit_utils.split_word(word)
    return f"{format_instruction_bits(left)} | {format_instruction_bits(right)}"


def format_raw_word_bits(word: int) -> str:
    bits = format_binary(word, constants.WORD_BITS)
    return group_bit_string(bits, (8, 8, 8, 8, 8))


def format_word_bits(word: int) -> str:
    return format_instruction_word_bits(word)


def format_hex(value: int, width: int) -> str:
    digits = (width + 3) // 4
    return f"0x{bit_utils.wrap_unsigned(value, width):0{digits}X}"


def format_signed(value: int, width: int) -> str:
    return str(bit_utils.unsigned_to_signed(value, width))
