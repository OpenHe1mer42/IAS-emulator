"""Dynamic IAS micro-operation expansion."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.core.state_models import DecodedInstruction, MicroOperation


class NextInstructionSource(Enum):
    MEMORY_LEFT = "memory_left"
    IBR_RIGHT = "ibr_right"
    MEMORY_RIGHT = "memory_right"


@dataclass(frozen=True, slots=True)
class PlannedMicroOperation:
    key: str
    operation: MicroOperation


class MicrocodeEngine:
    """Builds fetch and execute micro-operations from live machine context."""

    def build_fetch_plan(
        self,
        source: NextInstructionSource,
        has_right_instruction: bool,
    ) -> list[PlannedMicroOperation]:
        if source is NextInstructionSource.MEMORY_LEFT:
            plan = [
                self._op("fetch.mar_from_pc", "fetch", "MAR <- PC", ("PC", "MAR", "CONTROL"), ("PC -> MAR",)),
                self._op(
                    "fetch.mbr_from_memory",
                    "fetch",
                    "MBR <- M[MAR]",
                    ("MAR", "MBR", "MEMORY", "CONTROL"),
                    ("M[MAR] -> MBR",),
                ),
            ]
            if has_right_instruction:
                plan.append(
                    self._op(
                        "fetch.ibr_from_mbr_right",
                        "fetch",
                        "IBR <- MBR[20:39]",
                        ("MBR", "IBR", "CONTROL"),
                        ("MBR -> IBR",),
                    )
                )
            plan.extend(
                [
                    self._op(
                        "fetch.ir_from_left_opcode",
                        "fetch",
                        "IR <- MBR[0:7]",
                        ("MBR", "IR", "CONTROL"),
                        ("MBR -> IR",),
                    ),
                    self._op(
                        "fetch.mar_from_left_address",
                        "fetch",
                        "MAR <- MBR[8:19]",
                        ("MBR", "MAR", "CONTROL"),
                        ("MBR -> MAR",),
                    ),
                ]
            )
            return plan

        if source is NextInstructionSource.IBR_RIGHT:
            return [
                self._op(
                    "fetch.ir_from_ibr_opcode",
                    "fetch",
                    "IR <- IBR[0:7]",
                    ("IBR", "IR", "CONTROL"),
                    ("IBR -> IR",),
                ),
                self._op(
                    "fetch.mar_from_ibr_address",
                    "fetch",
                    "MAR <- IBR[8:19]",
                    ("IBR", "MAR", "CONTROL"),
                    ("IBR -> MAR",),
                ),
                self._op(
                    "fetch.pc_increment_after_ibr",
                    "fetch",
                    "PC <- PC + 1",
                    ("PC", "CONTROL"),
                    ("PC -> PC+1",),
                ),
            ]

        return [
            self._op("fetch.mar_from_pc", "fetch", "MAR <- PC", ("PC", "MAR", "CONTROL"), ("PC -> MAR",)),
            self._op(
                "fetch.mbr_from_memory",
                "fetch",
                "MBR <- M[MAR]",
                ("MAR", "MBR", "MEMORY", "CONTROL"),
                ("M[MAR] -> MBR",),
            ),
            self._op(
                "fetch.ir_from_right_opcode",
                "fetch",
                "IR <- MBR[20:27]",
                ("MBR", "IR", "CONTROL"),
                ("MBR -> IR",),
            ),
            self._op(
                "fetch.mar_from_right_address",
                "fetch",
                "MAR <- MBR[28:39]",
                ("MBR", "MAR", "CONTROL"),
                ("MBR -> MAR",),
            ),
            self._op(
                "fetch.pc_increment_after_memory_right",
                "fetch",
                "PC <- PC + 1",
                ("PC", "CONTROL"),
                ("PC -> PC+1",),
            ),
        ]

    def build_execute_plan(
        self,
        instruction: DecodedInstruction,
        branch_taken: bool | None = None,
    ) -> list[PlannedMicroOperation]:
        key = instruction.mnemonic
        if key == "LOAD MQ":
            return [self._op("exec.ac_from_mq", "execute", "AC <- MQ", ("MQ", "AC", "ALU"), ("MQ -> AC",))]
        if key == "LOAD MQ,M(X)":
            return self._read_memory_then("exec.mq_from_mbr", "MQ <- MBR", ("MBR", "MQ", "ALU"), ("MBR -> MQ",))
        if key == "STOR M(X)":
            return [
                self._op("exec.mbr_from_ac", "execute", "MBR <- AC", ("AC", "MBR", "ALU"), ("AC -> MBR",)),
                self._op(
                    "exec.memory_from_mbr",
                    "execute",
                    "M[MAR] <- MBR",
                    ("MAR", "MBR", "MEMORY"),
                    ("MBR -> M[MAR]",),
                ),
            ]
        if key == "LOAD M(X)":
            return self._read_memory_then("exec.ac_from_mbr", "AC <- MBR", ("MBR", "AC", "ALU"), ("MBR -> AC",))
        if key == "LOAD -M(X)":
            return self._read_memory_then(
                "exec.ac_from_neg_mbr",
                "AC <- -MBR",
                ("MBR", "AC", "ALU"),
                ("MBR -> AC",),
            )
        if key == "LOAD |M(X)|":
            return self._read_memory_then(
                "exec.ac_from_abs_mbr",
                "AC <- |MBR|",
                ("MBR", "AC", "ALU"),
                ("MBR -> AC",),
            )
        if key == "LOAD -|M(X)|":
            return self._read_memory_then(
                "exec.ac_from_neg_abs_mbr",
                "AC <- -|MBR|",
                ("MBR", "AC", "ALU"),
                ("MBR -> AC",),
            )
        if key == "JUMP M(X,0:19)":
            return [
                self._op(
                    "exec.jump_left",
                    "execute",
                    f"PC <- {instruction.address}; next <- left half",
                    ("PC", "CONTROL"),
                    ("branch -> PC",),
                )
            ]
        if key == "JUMP M(X,20:39)":
            return [
                self._op(
                    "exec.jump_right",
                    "execute",
                    f"PC <- {instruction.address}; next <- right half",
                    ("PC", "CONTROL"),
                    ("branch -> PC",),
                )
            ]
        if key == "JUMP+ M(X,0:19)":
            return [self._conditional_branch_op("exec.jump_plus_left", instruction.address, "left", branch_taken)]
        if key == "JUMP+ M(X,20:39)":
            return [self._conditional_branch_op("exec.jump_plus_right", instruction.address, "right", branch_taken)]
        if key == "ADD M(X)":
            return self._read_memory_then(
                "exec.ac_add_mbr",
                "AC <- AC + MBR",
                ("AC", "MBR", "ALU"),
                ("AC + MBR -> AC",),
            )
        if key == "ADD |M(X)|":
            return self._read_memory_then(
                "exec.ac_add_abs_mbr",
                "AC <- AC + |MBR|",
                ("AC", "MBR", "ALU"),
                ("AC + |MBR| -> AC",),
            )
        if key == "SUB M(X)":
            return self._read_memory_then(
                "exec.ac_sub_mbr",
                "AC <- AC - MBR",
                ("AC", "MBR", "ALU"),
                ("AC - MBR -> AC",),
            )
        if key == "SUB |M(X)|":
            return self._read_memory_then(
                "exec.ac_sub_abs_mbr",
                "AC <- AC - |MBR|",
                ("AC", "MBR", "ALU"),
                ("AC - |MBR| -> AC",),
            )
        if key == "MUL M(X)":
            return self._read_memory_then(
                "exec.mul_result_to_ac_mq",
                "AC:MQ <- MQ * MBR",
                ("MQ", "MBR", "AC", "ALU"),
                ("MQ * MBR -> AC:MQ",),
            )
        if key == "DIV M(X)":
            return self._read_memory_then(
                "exec.div_result_to_ac_mq",
                "AC:MQ <- AC / MBR",
                ("AC", "MBR", "MQ", "ALU"),
                ("AC / MBR -> AC:MQ",),
            )
        if key == "LSH":
            return [self._op("exec.ac_lsh", "execute", "AC <- AC << 1", ("AC", "ALU"), ("AC << 1 -> AC",))]
        if key == "RSH":
            return [self._op("exec.ac_rsh", "execute", "AC <- AC >> 1", ("AC", "ALU"), ("AC >> 1 -> AC",))]
        if key == "STOR M(X,8:19)":
            return [
                self._memory_read_op(),
                self._op(
                    "exec.mbr_left_address_from_ac",
                    "execute",
                    "MBR[8:19] <- AC[28:39]",
                    ("AC", "MBR", "ALU"),
                    ("AC -> MBR",),
                ),
                self._op(
                    "exec.memory_from_mbr",
                    "execute",
                    "M[MAR] <- MBR",
                    ("MAR", "MBR", "MEMORY"),
                    ("MBR -> M[MAR]",),
                ),
            ]
        if key == "STOR M(X,28:39)":
            return [
                self._memory_read_op(),
                self._op(
                    "exec.mbr_right_address_from_ac",
                    "execute",
                    "MBR[28:39] <- AC[28:39]",
                    ("AC", "MBR", "ALU"),
                    ("AC -> MBR",),
                ),
                self._op(
                    "exec.memory_from_mbr",
                    "execute",
                    "M[MAR] <- MBR",
                    ("MAR", "MBR", "MEMORY"),
                    ("MBR -> M[MAR]",),
                ),
            ]
        raise ValueError(f"Microcode not implemented for {instruction.mnemonic}")

    def _memory_read_op(self) -> PlannedMicroOperation:
        return self._op(
            "exec.memory_to_mbr",
            "execute",
            "MBR <- M[MAR]",
            ("MAR", "MBR", "MEMORY"),
            ("M[MAR] -> MBR",),
        )

    def _read_memory_then(
        self,
        follow_key: str,
        follow_description: str,
        components: tuple[str, ...],
        data_paths: tuple[str, ...],
    ) -> list[PlannedMicroOperation]:
        return [
            self._memory_read_op(),
            self._op(follow_key, "execute", follow_description, components, data_paths),
        ]

    def _conditional_branch_op(
        self,
        key_prefix: str,
        address: int,
        target_half: str,
        branch_taken: bool | None,
    ) -> PlannedMicroOperation:
        taken = bool(branch_taken)
        if taken:
            description = f"AC >= 0, PC <- {address}; next <- {target_half} half"
            suffix = "taken"
            data_paths = ("AC check -> branch", "branch -> PC")
        else:
            description = "AC < 0, branch not taken"
            suffix = "not_taken"
            data_paths = ("AC check -> no branch",)
        return self._op(
            f"{key_prefix}.{suffix}",
            "execute",
            description,
            ("AC", "PC", "CONTROL"),
            data_paths,
        )

    def _op(
        self,
        key: str,
        phase: str,
        description: str,
        components: tuple[str, ...],
        data_paths: tuple[str, ...],
    ) -> PlannedMicroOperation:
        return PlannedMicroOperation(
            key=key,
            operation=MicroOperation(
                phase=phase,
                description=description,
                code=key,
                active_components=components,
                data_paths=data_paths,
            ),
        )
