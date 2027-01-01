"""Pure-FASM compiled `queue` stdlib module (single-threaded FIFO queue)."""

from __future__ import annotations


class Empty:
    """Compatibility exception marker for `queue.Empty`."""


class Full:
    """Compatibility exception marker for `queue.Full`."""


class Queue:
    """FIFO string queue matching `queue.Queue` basic operations."""

    items: list[str]
    maxsize: int

    def __init__(self, maxsize: int = 0) -> None:
        self.items = []
        self.maxsize = maxsize

    def put(self, item: str) -> None:
        self.items.append(item)

    def put_nowait(self, item: str) -> None:
        self.items.append(item)

    def get_nowait(self) -> str:
        if len(self.items) == 0:
            raise IndexError("queue is empty")
        return self.items.pop(0)

    def get(self) -> str:
        return self.get_nowait()

    def empty(self) -> bool:
        return len(self.items) == 0

    def full(self) -> bool:
        return self.maxsize > 0 and len(self.items) >= self.maxsize

    def qsize(self) -> int:
        return len(self.items)
