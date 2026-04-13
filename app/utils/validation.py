"""Input validation helpers for the IAS emulator."""

from __future__ import annotations

from app.utils import bit_utils, constants


class ValidationError(ValueError):
    """Raised when user-supplied IAS data is invalid."""


def ensure_address(address: int) -> int:
    if not 0 <= address < constants.MEMORY_SIZE:
        raise ValidationError(
            f"Address {address} is out of range for IAS memory 0..{constants.MEMORY_SIZE - 1}."
        )
    return address


def ensure_unsigned(value: int, width: int, label: str) -> int:
    if value < 0 or value > bit_utils.mask_for_width(width):
        raise ValidationError(f"{label} must fit in {width} bits.")
    return value


def ensure_signed_word(value: int) -> int:
    if not constants.SIGNED_WORD_MIN <= value <= constants.SIGNED_WORD_MAX:
        raise ValidationError(
            f"Signed IAS data value must be in range {constants.SIGNED_WORD_MIN}..{constants.SIGNED_WORD_MAX}."
        )
    return value


def parse_binary_string(binary: str, width: int, label: str) -> int:
    cleaned = binary.replace(" ", "").replace("_", "")
    if len(cleaned) != width:
        raise ValidationError(f"{label} must contain exactly {width} bits.")
    if any(bit not in {"0", "1"} for bit in cleaned):
        raise ValidationError(f"{label} must be a binary string.")
    return int(cleaned, 2)


def parse_integer(text: str, label: str) -> int:
    cleaned = text.strip().replace("_", "")
    if not cleaned:
        raise ValidationError(f"{label} is required.")
    try:
        return int(cleaned, 0)
    except ValueError as exc:
        raise ValidationError(
            f"{label} must be a decimal number or a base-prefixed value like 0xFF or 0b1010."
        ) from exc
