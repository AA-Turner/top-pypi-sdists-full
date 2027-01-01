"""Pure-FASM compiled `bisect` stdlib module (int64 specialization)."""

from __future__ import annotations


def bisect_left(a: list[int], x: int) -> int:
    lo: int = 0
    hi: int = len(a)
    while lo < hi:
        mid: int = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def bisect_right(a: list[int], x: int) -> int:
    lo: int = 0
    hi: int = len(a)
    while lo < hi:
        mid: int = (lo + hi) // 2
        if x < a[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo
