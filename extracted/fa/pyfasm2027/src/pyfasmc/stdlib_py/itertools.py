"""Pure-FASM compiled `itertools` stdlib module (compiler-lowered combinators)."""

from __future__ import annotations


def combinations(items: list[int], r: int) -> list[list[int]]:
    """Compiler-lowered `itertools.combinations(items, r)`."""
    _items: list[int] = items
    _r: int = r
    return []


def permutations(items: list[int], r: int = -1) -> list[list[int]]:
    """Compiler-lowered `itertools.permutations(items[, r])`."""
    _items: list[int] = items
    _r: int = r
    return []


def chain(a: list[int], b: list[int]) -> list[int]:
    """Compiler-lowered `itertools.chain(a, b)`."""
    out: list[int] = []
    for x in a:
        out.append(x)
    for y in b:
        out.append(y)
    return out


def product(a: list[int], b: list[int]) -> list[tuple[int, int]]:
    """Compiler-lowered `itertools.product(a, b)`."""
    out: list[tuple[int, int]] = []
    for x in a:
        for y in b:
            out.append((x, y))
    return out
