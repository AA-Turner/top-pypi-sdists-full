"""Shared pure-FASM `NdArray` core for `numpy` and `numpy.linalg`."""

from __future__ import annotations

from _pyfasmc_native import (
    np_add,
    np_cols,
    np_div,
    np_dot,
    np_get,
    np_get2,
    np_matmul,
    np_max,
    np_min,
    np_mul,
    np_rows,
    np_scale,
    np_set,
    np_set2,
    np_size,
    np_sub,
    np_sum,
    np_transpose,
)


class NdArray:
    """Contiguous IEEE-754 float64 1D/2D array backed by pure-FASM SSE2 kernels."""

    handle: int

    def __init__(self, handle: int) -> None:
        self.handle = handle

    def size(self) -> int:
        return np_size(self.handle)

    def rows(self) -> int:
        return np_rows(self.handle)

    def cols(self) -> int:
        return np_cols(self.handle)

    def get(self, i: int) -> float:
        return np_get(self.handle, i)

    def set(self, i: int, val: float) -> None:
        np_set(self.handle, i, val)

    def get2(self, r: int, c: int) -> float:
        return np_get2(self.handle, r, c)

    def set2(self, r: int, c: int, val: float) -> None:
        np_set2(self.handle, r, c, val)

    def sum(self) -> float:
        return np_sum(self.handle)

    def mean(self) -> float:
        n: int = np_size(self.handle)
        if n == 0:
            raise ValueError("mean of empty ndarray")
        return np_sum(self.handle) / n

    def min(self) -> float:
        return np_min(self.handle)

    def max(self) -> float:
        return np_max(self.handle)

    def dot(self, other: NdArray) -> float:
        return np_dot(self.handle, other.handle)

    def add(self, other: NdArray) -> NdArray:
        return NdArray(np_add(self.handle, other.handle))

    def sub(self, other: NdArray) -> NdArray:
        return NdArray(np_sub(self.handle, other.handle))

    def mul(self, other: NdArray) -> NdArray:
        return NdArray(np_mul(self.handle, other.handle))

    def div(self, other: NdArray) -> NdArray:
        return NdArray(np_div(self.handle, other.handle))

    def scale(self, s: float) -> NdArray:
        return NdArray(np_scale(self.handle, s))

    def matmul(self, other: NdArray) -> NdArray:
        return NdArray(np_matmul(self.handle, other.handle))

    def transpose(self) -> NdArray:
        return NdArray(np_transpose(self.handle))

    def __len__(self) -> int:
        return np_size(self.handle)

    def __getitem__(self, i: int) -> float:
        return np_get(self.handle, i)

    def __setitem__(self, i: int, val: float) -> None:
        np_set(self.handle, i, val)

    def __add__(self, other: NdArray) -> NdArray:
        return self.add(other)

    def __sub__(self, other: NdArray) -> NdArray:
        return self.sub(other)

    def __mul__(self, other: NdArray) -> NdArray:
        return self.mul(other)

    def __rmul__(self, s: float) -> NdArray:
        return self.scale(s)

    def __truediv__(self, other: NdArray) -> NdArray:
        return self.div(other)

    def __matmul__(self, other: NdArray) -> NdArray:
        return self.matmul(other)

    def __neg__(self) -> NdArray:
        return self.scale(-1.0)

    def tolist(self) -> list[float]:
        out: list[float] = []
        n: int = np_size(self.handle)
        i: int = 0
        while i < n:
            out.append(np_get(self.handle, i))
            i += 1
        return out

    def __str__(self) -> str:
        items: list[str] = []
        n: int = np_size(self.handle)
        i: int = 0
        while i < n:
            items.append(str(np_get(self.handle, i)))
            i += 1
        return "[" + ", ".join(items) + "]"
