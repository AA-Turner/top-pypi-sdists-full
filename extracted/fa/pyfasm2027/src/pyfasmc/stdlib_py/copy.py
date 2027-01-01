"""Minimal pure-FASM `copy` stdlib stub (for unused imports and simple helpers)."""

from __future__ import annotations


def copy_ints(xs: list[int]) -> list[int]:
    return list(xs)


def deepcopy(x: int) -> int:
    return x
