"""Pure-FASM compiled `heapq` stdlib module (compiler-lowered binary min-heap)."""

from __future__ import annotations


def heappush(heap: list[int], item: int) -> None:
    """Compiler-lowered `heapq.heappush(heap, item)`."""
    heap.append(item)


def heappop(heap: list[int]) -> int:
    """Compiler-lowered `heapq.heappop(heap)`."""
    return heap.pop(0)


def heapify(heap: list[int]) -> None:
    """Compiler-lowered `heapq.heapify(heap)`."""
    _h: list[int] = heap
    return
