"""IAS register models and typed register bank."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.state_models import RegisterState
from app.utils import bit_utils, constants


@dataclass(slots=True)
class Register:
    name: str
    width: int
    signed: bool = False
    raw: int = 0

    def reset(self) -> None:
        self.raw = 0

    def set_raw(self, value: int) -> None:
        self.raw = bit_utils.wrap_unsigned(value, self.width)

    def get_raw(self) -> int:
        return self.raw

    def set_signed(self, value: int) -> None:
        self.raw = bit_utils.signed_to_unsigned(value, self.width)

    def get_signed(self) -> int:
        return bit_utils.unsigned_to_signed(self.raw, self.width)

    def snapshot(self) -> RegisterState:
        signed_value = self.get_signed() if self.signed else None
        return RegisterState(
            name=self.name,
            width=self.width,
            raw=self.raw,
            signed_value=signed_value,
        )


class IASRegisters:
    """Container for all IAS registers."""

    def __init__(self) -> None:
        self._registers = {
            name: Register(
                name=name,
                width=width,
                signed=name in constants.SIGNED_REGISTERS,
            )
            for name, width in constants.REGISTER_WIDTHS.items()
        }

    def reset(self) -> None:
        for register in self._registers.values():
            register.reset()

    def register(self, name: str) -> Register:
        return self._registers[name]

    def read(self, name: str) -> int:
        return self.register(name).get_raw()

    def read_signed(self, name: str) -> int:
        return self.register(name).get_signed()

    def write(self, name: str, value: int) -> None:
        self.register(name).set_raw(value)

    def write_signed(self, name: str, value: int) -> None:
        self.register(name).set_signed(value)

    def increment_pc(self, amount: int = 1) -> None:
        current = self.read("PC")
        self.write("PC", current + amount)

    def snapshot(self) -> dict[str, RegisterState]:
        return {name: register.snapshot() for name, register in self._registers.items()}
