"""Pure-FASM compiled `collections` stdlib module."""

from __future__ import annotations


def deque(maxlen: int = -1) -> list[int]:
    """Compiler-lowered `collections.deque` entry point backed by a typed list."""
    _m: int = maxlen
    return []


def defaultdict() -> dict[str, list[float]]:
    """Compiler-lowered `collections.defaultdict` marker (lowered in compat mode)."""
    return {}


class Counter:
    """Pure-FASM frequency counter backed by `dict[str, int]`."""

    counts: dict[str, int]

    def __init__(self, items: list[str] | None = None) -> None:
        self.counts = {}
        if items is not None:
            self.update(items)

    def update(self, items: list[str]) -> None:
        for item in items:
            self.counts[item] = self.counts.get(item, 0) + 1

    def get(self, key: str, default: int = 0) -> int:
        return self.counts.get(key, default)

    def __getitem__(self, key: str) -> int:
        return self.counts.get(key, 0)

    def __setitem__(self, key: str, value: int) -> None:
        self.counts[key] = value

    def __contains__(self, key: str) -> bool:
        return key in self.counts

    def __len__(self) -> int:
        return len(self.counts)

    def total(self) -> int:
        acc: int = 0
        for _, v in self.counts.items():
            acc += v
        return acc

    def keys(self) -> list[str]:
        return [k for k in self.counts]

    def values(self) -> list[int]:
        return [v for _, v in self.counts.items()]

    def items(self) -> list[tuple[str, int]]:
        return [(k, v) for k, v in self.counts.items()]

    def clear(self) -> None:
        self.counts.clear()

    def most_common(self, n: int = 0) -> list[tuple[str, int]]:
        pairs: list[tuple[str, int]] = [(k, v) for k, v in self.counts.items()]
        # Stable descending insertion sort by count (no lambda key needed).
        i: int = 1
        while i < len(pairs):
            cur: tuple[str, int] = pairs[i]
            j: int = i - 1
            while j >= 0 and pairs[j][1] < cur[1]:
                pairs[j + 1] = pairs[j]
                j -= 1
            pairs[j + 1] = cur
            i += 1
        if n > 0 and n < len(pairs):
            return pairs[:n]
        return pairs
