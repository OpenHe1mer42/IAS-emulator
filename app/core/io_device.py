"""Simple simulated I/O device state for the IAS machine."""

from __future__ import annotations

from collections import deque


class IODevice:
    """Stores user input values and machine output messages."""

    def __init__(self) -> None:
        self._input_queue: deque[int] = deque()
        self._output_log: list[str] = []

    def reset(self) -> None:
        self._input_queue.clear()
        self._output_log.clear()

    def enqueue_input(self, value: int) -> None:
        self._input_queue.append(value)

    def dequeue_input(self) -> int:
        return self._input_queue.popleft()

    def append_output(self, message: str) -> None:
        self._output_log.append(message)

    def clear_output(self) -> None:
        self._output_log.clear()

    def output_log(self) -> tuple[str, ...]:
        return tuple(self._output_log)

    def pending_input_count(self) -> int:
        return len(self._input_queue)

    def input_queue(self) -> tuple[int, ...]:
        return tuple(self._input_queue)
