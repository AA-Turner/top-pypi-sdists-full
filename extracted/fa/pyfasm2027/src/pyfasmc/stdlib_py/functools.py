"""Pure-FASM compiled `functools` stdlib module."""

from __future__ import annotations


def lru_cache(maxsize: int = 128) -> int:
    """Marker for compiler-recognized `@lru_cache` decorator."""
    return maxsize


def partial(func_id: int, arg: str = "") -> tuple[int, str]:
    """Lightweight typed partial descriptor `(func_id, bound_arg)`."""
    return func_id, arg


def cached_property(func_id: int = 0) -> int:
    """Marker for `@cached_property` decorator imports."""
    return func_id


def reduce(acc: int, xs: list[int], op: str = "+") -> int:
    """Typed integer fold helper (`+`, `*`, `min`, `max`)."""
    out: int = acc
    for x in xs:
        if op == "*":
            out *= x
        elif op == "min":
            if x < out:
                out = x
        elif op == "max":
            if x > out:
                out = x
        else:
            out += x
    return out
