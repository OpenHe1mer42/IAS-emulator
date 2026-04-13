"""Centralized IAS opcode metadata."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InstructionSpec:
    opcode: int
    mnemonic: str
    category: str
    description: str
    uses_address: bool
    execution_key: str
    symbolic_template: str

    def render_symbolic(self, address: int) -> str:
        if not self.uses_address:
            return self.symbolic_template
        return self.symbolic_template.format(address=address)


INSTRUCTION_SPECS = (
    InstructionSpec(0x0A, "LOAD MQ", "Data transfer", "Transfer contents of register MQ to the accumulator AC.", False, "load_mq", "LOAD MQ"),
    InstructionSpec(0x09, "LOAD MQ,M(X)", "Data transfer", "Transfer contents of memory location X to MQ.", True, "load_mq_mx", "LOAD MQ,M({address})"),
    InstructionSpec(0x21, "STOR M(X)", "Data transfer", "Transfer contents of the accumulator to memory location X.", True, "stor_mx", "STOR M({address})"),
    InstructionSpec(0x01, "LOAD M(X)", "Data transfer", "Transfer M(X) to the accumulator.", True, "load_mx", "LOAD M({address})"),
    InstructionSpec(0x02, "LOAD -M(X)", "Data transfer", "Transfer -M(X) to the accumulator.", True, "load_neg_mx", "LOAD -M({address})"),
    InstructionSpec(0x03, "LOAD |M(X)|", "Data transfer", "Transfer the absolute value of M(X) to the accumulator.", True, "load_abs_mx", "LOAD |M({address})|"),
    InstructionSpec(0x04, "LOAD -|M(X)|", "Data transfer", "Transfer the negative absolute value of M(X) to the accumulator.", True, "load_neg_abs_mx", "LOAD -|M({address})|"),
    InstructionSpec(0x0D, "JUMP M(X,0:19)", "Unconditional branch", "Take the next instruction from the left half of M(X).", True, "jump_left", "JUMP M({address},0:19)"),
    InstructionSpec(0x0E, "JUMP M(X,20:39)", "Unconditional branch", "Take the next instruction from the right half of M(X).", True, "jump_right", "JUMP M({address},20:39)"),
    InstructionSpec(0x0F, "JUMP+ M(X,0:19)", "Conditional branch", "If AC is nonnegative, take the next instruction from the left half of M(X).", True, "jump_plus_left", "JUMP+ M({address},0:19)"),
    InstructionSpec(0x10, "JUMP+ M(X,20:39)", "Conditional branch", "If AC is nonnegative, take the next instruction from the right half of M(X).", True, "jump_plus_right", "JUMP+ M({address},20:39)"),
    InstructionSpec(0x05, "ADD M(X)", "Arithmetic", "Add M(X) to AC; put the result in AC.", True, "add_mx", "ADD M({address})"),
    InstructionSpec(0x07, "ADD |M(X)|", "Arithmetic", "Add |M(X)| to AC; put the result in AC.", True, "add_abs_mx", "ADD |M({address})|"),
    InstructionSpec(0x06, "SUB M(X)", "Arithmetic", "Subtract M(X) from AC; put the result in AC.", True, "sub_mx", "SUB M({address})"),
    InstructionSpec(0x08, "SUB |M(X)|", "Arithmetic", "Subtract |M(X)| from AC; put the result in AC.", True, "sub_abs_mx", "SUB |M({address})|"),
    InstructionSpec(0x0B, "MUL M(X)", "Arithmetic", "Multiply M(X) by MQ; store the most significant 40 bits in AC and the least significant 40 bits in MQ.", True, "mul_mx", "MUL M({address})"),
    InstructionSpec(0x0C, "DIV M(X)", "Arithmetic", "Divide AC by M(X); store the quotient in MQ and the remainder in AC.", True, "div_mx", "DIV M({address})"),
    InstructionSpec(0x14, "LSH", "Arithmetic", "Multiply the accumulator by 2 by shifting left one bit.", False, "lsh", "LSH"),
    InstructionSpec(0x15, "RSH", "Arithmetic", "Divide the accumulator by 2 by shifting right one bit.", False, "rsh", "RSH"),
    InstructionSpec(0x12, "STOR M(X,8:19)", "Address modify", "Replace the left address field at M(X) by the 12 rightmost bits of AC.", True, "stor_left_address", "STOR M({address},8:19)"),
    InstructionSpec(0x13, "STOR M(X,28:39)", "Address modify", "Replace the right address field at M(X) by the 12 rightmost bits of AC.", True, "stor_right_address", "STOR M({address},28:39)"),
)

_BY_OPCODE = {spec.opcode: spec for spec in INSTRUCTION_SPECS}
_BY_MNEMONIC = {spec.mnemonic.upper(): spec for spec in INSTRUCTION_SPECS}


def all_instruction_specs() -> tuple[InstructionSpec, ...]:
    return INSTRUCTION_SPECS


def get_instruction_by_opcode(opcode: int) -> InstructionSpec | None:
    return _BY_OPCODE.get(opcode)


def get_instruction_by_mnemonic(mnemonic: str) -> InstructionSpec | None:
    return _BY_MNEMONIC.get(mnemonic.strip().upper())
