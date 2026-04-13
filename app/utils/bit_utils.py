"""Bit-width helpers and IAS word/instruction packing utilities."""

from __future__ import annotations

from app.utils import constants


def mask_for_width(width: int) -> int:
    return (1 << width) - 1


def wrap_unsigned(value: int, width: int) -> int:
    return value & mask_for_width(width)


def signed_to_unsigned(value: int, width: int) -> int:
    return value & mask_for_width(width)


def unsigned_to_signed(value: int, width: int) -> int:
    value = wrap_unsigned(value, width)
    sign_bit = 1 << (width - 1)
    return value - (1 << width) if value & sign_bit else value


def compose_instruction(opcode: int, address: int = 0) -> int:
    return ((opcode & constants.OPCODE_MASK) << constants.ADDRESS_BITS) | (
        address & constants.ADDRESS_MASK
    )


def split_instruction(instruction: int) -> tuple[int, int]:
    instruction = wrap_unsigned(instruction, constants.HALF_WORD_BITS)
    opcode = (instruction >> constants.ADDRESS_BITS) & constants.OPCODE_MASK
    address = instruction & constants.ADDRESS_MASK
    return opcode, address


def compose_word(left_instruction: int = 0, right_instruction: int = 0) -> int:
    left = wrap_unsigned(left_instruction, constants.HALF_WORD_BITS)
    right = wrap_unsigned(right_instruction, constants.HALF_WORD_BITS)
    return ((left & constants.HALF_WORD_MASK) << constants.HALF_WORD_BITS) | right


def split_word(word: int) -> tuple[int, int]:
    word = wrap_unsigned(word, constants.WORD_BITS)
    left = (word >> constants.HALF_WORD_BITS) & constants.HALF_WORD_MASK
    right = word & constants.HALF_WORD_MASK
    return left, right


def high_word(value: int, total_width: int, part_width: int) -> int:
    shift = total_width - part_width
    return wrap_unsigned(value >> shift, part_width)


def low_word(value: int, part_width: int) -> int:
    return wrap_unsigned(value, part_width)
