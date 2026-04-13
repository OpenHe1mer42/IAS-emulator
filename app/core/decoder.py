"""Decode IAS instructions and memory words."""

from __future__ import annotations

from app.core import instruction_set
from app.core.state_models import DecodedInstruction, DecodedWord, MemoryWordState, MemoryWordType
from app.utils import bit_utils, constants, formatting, validation


class InstructionDecoder:
    """Decodes 20-bit instructions and 40-bit IAS memory words."""

    def decode_instruction(self, instruction: int, half: str | None = None) -> DecodedInstruction:
        validation.ensure_unsigned(instruction, constants.HALF_WORD_BITS, "Instruction")
        opcode, address = bit_utils.split_instruction(instruction)
        opcode_bits = formatting.format_binary(opcode, constants.OPCODE_BITS)
        address_bits = formatting.format_binary(address, constants.ADDRESS_BITS)

        if instruction == 0:
            return DecodedInstruction(
                raw=instruction,
                opcode=0,
                opcode_bits=opcode_bits,
                address=0,
                address_bits=address_bits,
                mnemonic="EMPTY",
                symbolic="EMPTY",
                description="Empty instruction half-word.",
                category="Empty",
                uses_address=False,
                is_empty=True,
                half=half,
            )

        spec = instruction_set.get_instruction_by_opcode(opcode)
        if spec is None:
            mnemonic = f"UNKNOWN 0x{opcode:02X}"
            return DecodedInstruction(
                raw=instruction,
                opcode=opcode,
                opcode_bits=opcode_bits,
                address=address,
                address_bits=address_bits,
                mnemonic=mnemonic,
                symbolic=f"{mnemonic} ({address})",
                description="Unknown opcode.",
                category="Unknown",
                uses_address=True,
                is_empty=False,
                half=half,
            )

        return DecodedInstruction(
            raw=instruction,
            opcode=opcode,
            opcode_bits=opcode_bits,
            address=address,
            address_bits=address_bits,
            mnemonic=spec.mnemonic,
            symbolic=spec.render_symbolic(address),
            description=spec.description,
            category=spec.category,
            uses_address=spec.uses_address,
            is_empty=False,
            half=half,
        )

    def decode_word(
        self,
        address: int,
        word: int,
        word_type: MemoryWordType = MemoryWordType.INSTRUCTION,
    ) -> DecodedWord:
        validation.ensure_address(address)
        validation.ensure_unsigned(word, constants.WORD_BITS, "Memory word")
        left: DecodedInstruction | None = None
        right: DecodedInstruction | None = None
        if word_type is MemoryWordType.INSTRUCTION:
            left_raw, right_raw = bit_utils.split_word(word)
            left = self.decode_instruction(left_raw, half="left")
            right = self.decode_instruction(right_raw, half="right")
        return DecodedWord(
            address=address,
            raw_word=word,
            word_type=word_type,
            signed_value=bit_utils.unsigned_to_signed(word, constants.WORD_BITS),
            left=left,
            right=right,
        )

    def decode_memory_state(self, state: MemoryWordState) -> DecodedWord:
        return self.decode_word(state.address, state.raw_word, state.word_type)
