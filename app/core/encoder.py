"""Encode symbolic IAS instructions into machine words."""

from __future__ import annotations

from app.core import instruction_set
from app.utils import bit_utils, constants, validation


class InstructionEncoder:
    """Encodes IAS mnemonic/address pairs into machine code."""

    def encode_instruction(self, mnemonic: str, address: int | None = None) -> int:
        spec = instruction_set.get_instruction_by_mnemonic(mnemonic)
        if spec is None:
            raise validation.ValidationError(f"Unknown mnemonic: {mnemonic}")

        encoded_address = 0
        if spec.uses_address:
            if address is None:
                raise validation.ValidationError(
                    f"Instruction {spec.mnemonic} requires a 12-bit memory address."
                )
            validation.ensure_address(address)
            encoded_address = address
        elif address not in (None, 0):
            validation.ensure_unsigned(address, constants.ADDRESS_BITS, "Instruction address")
            encoded_address = address

        return bit_utils.compose_instruction(spec.opcode, encoded_address)

    def encode_word(self, left_instruction: int = 0, right_instruction: int = 0) -> int:
        validation.ensure_unsigned(left_instruction, constants.HALF_WORD_BITS, "Left instruction")
        validation.ensure_unsigned(
            right_instruction,
            constants.HALF_WORD_BITS,
            "Right instruction",
        )
        return bit_utils.compose_word(left_instruction, right_instruction)

    def encode_instruction_pair(
        self,
        left: tuple[str, int | None] | None = None,
        right: tuple[str, int | None] | None = None,
    ) -> int:
        left_instruction = self.encode_instruction(*left) if left is not None else 0
        right_instruction = self.encode_instruction(*right) if right is not None else 0
        return self.encode_word(left_instruction, right_instruction)
