"""Structured mapping from active micro-operations to diagram highlights."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.state_models import MicroOperation


@dataclass(frozen=True, slots=True)
class DiagramSemantic:
    operation_type: str
    sources: tuple[str, ...]
    destinations: tuple[str, ...]
    active_components: tuple[str, ...]
    path_ids: tuple[str, ...]


def semantic_for_micro_operation(micro_op: MicroOperation | None) -> DiagramSemantic | None:
    if micro_op is None:
        return None

    code = micro_op.code
    mapping = {
        "fetch.mar_from_pc": DiagramSemantic(
            "transfer", ("PC",), ("MAR",), ("PC", "MAR"), ("pc_to_mar",)
        ),
        "fetch.mbr_from_memory": DiagramSemantic(
            "memory_read",
            ("MEMORY", "MAR"),
            ("MBR",),
            ("MEMORY", "MAR", "MBR"),
            ("memory_to_mbr",),
        ),
        "fetch.ibr_from_mbr_right": DiagramSemantic(
            "transfer", ("MBR",), ("IBR",), ("MBR", "IBR"), ("mbr_to_ibr",)
        ),
        "fetch.ir_from_left_opcode": DiagramSemantic(
            "transfer", ("MBR",), ("IR",), ("MBR", "IR"), ("mbr_to_ir",)
        ),
        "fetch.ir_from_right_opcode": DiagramSemantic(
            "transfer", ("MBR",), ("IR",), ("MBR", "IR"), ("mbr_to_ir",)
        ),
        "fetch.mar_from_left_address": DiagramSemantic(
            "transfer", ("MBR",), ("MAR",), ("MBR", "MAR"), ("mbr_to_mar",)
        ),
        "fetch.mar_from_right_address": DiagramSemantic(
            "transfer", ("MBR",), ("MAR",), ("MBR", "MAR"), ("mbr_to_mar",)
        ),
        "fetch.ir_from_ibr_opcode": DiagramSemantic(
            "transfer", ("IBR",), ("IR",), ("IBR", "IR"), ("ibr_to_ir",)
        ),
        "fetch.mar_from_ibr_address": DiagramSemantic(
            "transfer", ("IBR",), ("MAR",), ("IBR", "MAR"), ("ibr_to_mar",)
        ),
        "fetch.pc_increment_after_ibr": DiagramSemantic(
            "increment", ("PC",), ("PC",), ("PC",), ("pc_loop",)
        ),
        "fetch.pc_increment_after_memory_right": DiagramSemantic(
            "increment", ("PC",), ("PC",), ("PC",), ("pc_loop",)
        ),
        "exec.memory_to_mbr": DiagramSemantic(
            "memory_read",
            ("MEMORY", "MAR"),
            ("MBR",),
            ("MEMORY", "MAR", "MBR"),
            ("memory_to_mbr",),
        ),
        "exec.ac_from_mq": DiagramSemantic(
            "transfer", ("MQ",), ("AC",), ("MQ", "AC"), ("mq_to_ac",)
        ),
        "exec.mq_from_mbr": DiagramSemantic(
            "transfer", ("MBR",), ("MQ",), ("MBR", "MQ"), ("mbr_to_mq",)
        ),
        "exec.mbr_from_ac": DiagramSemantic(
            "transfer", ("AC",), ("MBR",), ("AC", "MBR"), ("ac_to_mbr",)
        ),
        "exec.memory_from_mbr": DiagramSemantic(
            "memory_write",
            ("MBR", "MAR"),
            ("MEMORY",),
            ("MBR", "MAR", "MEMORY"),
            ("mbr_to_memory",),
        ),
        "exec.ac_from_mbr": DiagramSemantic(
            "transfer", ("MBR",), ("AC",), ("MBR", "AC"), ("mbr_to_ac",)
        ),
        "exec.ac_from_neg_mbr": DiagramSemantic(
            "alu_unary",
            ("MBR",),
            ("AC",),
            ("MBR", "AC", "ALU"),
            ("mbr_to_alu", "alu_to_ac"),
        ),
        "exec.ac_from_abs_mbr": DiagramSemantic(
            "alu_unary",
            ("MBR",),
            ("AC",),
            ("MBR", "AC", "ALU"),
            ("mbr_to_alu", "alu_to_ac"),
        ),
        "exec.ac_from_neg_abs_mbr": DiagramSemantic(
            "alu_unary",
            ("MBR",),
            ("AC",),
            ("MBR", "AC", "ALU"),
            ("mbr_to_alu", "alu_to_ac"),
        ),
        "exec.ac_add_mbr": DiagramSemantic(
            "alu_binary",
            ("AC", "MBR"),
            ("AC",),
            ("AC", "MBR", "ALU"),
            ("ac_to_alu", "mbr_to_alu", "alu_to_ac"),
        ),
        "exec.ac_add_abs_mbr": DiagramSemantic(
            "alu_binary",
            ("AC", "MBR"),
            ("AC",),
            ("AC", "MBR", "ALU"),
            ("ac_to_alu", "mbr_to_alu", "alu_to_ac"),
        ),
        "exec.ac_sub_mbr": DiagramSemantic(
            "alu_binary",
            ("AC", "MBR"),
            ("AC",),
            ("AC", "MBR", "ALU"),
            ("ac_to_alu", "mbr_to_alu", "alu_to_ac"),
        ),
        "exec.ac_sub_abs_mbr": DiagramSemantic(
            "alu_binary",
            ("AC", "MBR"),
            ("AC",),
            ("AC", "MBR", "ALU"),
            ("ac_to_alu", "mbr_to_alu", "alu_to_ac"),
        ),
        "exec.mul_result_to_ac_mq": DiagramSemantic(
            "alu_binary",
            ("MQ", "MBR"),
            ("AC", "MQ"),
            ("MQ", "MBR", "AC", "ALU"),
            ("mq_to_alu", "mbr_to_alu", "alu_to_ac", "alu_to_mq"),
        ),
        "exec.div_result_to_ac_mq": DiagramSemantic(
            "alu_binary",
            ("AC", "MBR"),
            ("AC", "MQ"),
            ("AC", "MBR", "MQ", "ALU"),
            ("ac_to_alu", "mbr_to_alu", "alu_to_ac", "alu_to_mq"),
        ),
        "exec.ac_lsh": DiagramSemantic(
            "shift", ("AC",), ("AC",), ("AC", "ALU"), ("ac_to_alu", "alu_to_ac")
        ),
        "exec.ac_rsh": DiagramSemantic(
            "shift", ("AC",), ("AC",), ("AC", "ALU"), ("ac_to_alu", "alu_to_ac")
        ),
        "exec.jump_left": DiagramSemantic(
            "branch", ("CONTROL",), ("PC",), ("CONTROL", "PC"), ("control_to_pc",)
        ),
        "exec.jump_right": DiagramSemantic(
            "branch", ("CONTROL",), ("PC",), ("CONTROL", "PC"), ("control_to_pc",)
        ),
        "exec.jump_plus_left.taken": DiagramSemantic(
            "branch",
            ("AC", "CONTROL"),
            ("PC",),
            ("AC", "CONTROL", "PC"),
            ("ac_to_control", "control_to_pc"),
        ),
        "exec.jump_plus_right.taken": DiagramSemantic(
            "branch",
            ("AC", "CONTROL"),
            ("PC",),
            ("AC", "CONTROL", "PC"),
            ("ac_to_control", "control_to_pc"),
        ),
        "exec.jump_plus_left.not_taken": DiagramSemantic(
            "branch_check", ("AC",), (), ("AC", "CONTROL"), ("ac_to_control",)
        ),
        "exec.jump_plus_right.not_taken": DiagramSemantic(
            "branch_check", ("AC",), (), ("AC", "CONTROL"), ("ac_to_control",)
        ),
        "exec.mbr_left_address_from_ac": DiagramSemantic(
            "alu_unary",
            ("AC",),
            ("MBR",),
            ("AC", "MBR", "ALU"),
            ("ac_to_alu", "alu_to_mbr"),
        ),
        "exec.mbr_right_address_from_ac": DiagramSemantic(
            "alu_unary",
            ("AC",),
            ("MBR",),
            ("AC", "MBR", "ALU"),
            ("ac_to_alu", "alu_to_mbr"),
        ),
    }
    return mapping.get(code)
