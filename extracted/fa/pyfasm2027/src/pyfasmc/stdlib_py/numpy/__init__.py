"""Pure-FASM compiled `numpy` core (SSE2 float64 contiguous NdArray over numpy_fast.inc)."""

from __future__ import annotations

from math import fabs, isnan, sqrt
from math import isfinite as _math_isfinite

from _pyfasmc_native import (
    np_alloc,
    np_cols,
    np_fill,
    np_get,
    np_rows,
    np_set,
    np_set2,
    np_size,
)

from . import linalg as linalg
from ._core import NdArray as NdArray

nan: float = 1e309 - 1e309
inf: float = 1e309


float64: int = 0
float32: int = 1


def zeros(n: int) -> NdArray:
    return NdArray(np_alloc(1, n, 1))


def zeros_like(a: NdArray) -> NdArray:
    rows: int = np_rows(a.handle)
    cols: int = np_cols(a.handle)
    return NdArray(np_alloc(rows if cols > 1 else 1, rows, cols))


def ones(n: int) -> NdArray:
    h: int = np_alloc(1, n, 1)
    np_fill(h, 1.0)
    return NdArray(h)



def full(n: int, value: float) -> NdArray:
    h: int = np_alloc(1, n, 1)
    np_fill(h, value)
    return NdArray(h)



def zeros2d(rows: int, cols: int) -> NdArray:
    return NdArray(np_alloc(2, rows, cols))


def eye(n: int) -> NdArray:
    h: int = np_alloc(2, n, n)
    i: int = 0
    while i < n:
        np_set2(h, i, i, 1.0)
        i += 1
    return NdArray(h)



def array(values: list[float]) -> NdArray:
    n: int = len(values)
    h: int = np_alloc(1, n, 1)
    i: int = 0
    while i < n:
        np_set(h, i, values[i])
        i += 1
    return NdArray(h)



def arange(start: float, stop: float, step: float = 1.0) -> NdArray:
    if step == 0.0:
        raise ValueError("arange() step must not be zero")
    vals: list[float] = []
    cur: float = start
    if step > 0.0:
        while cur < stop:
            vals.append(cur)
            cur += step
    else:
        while cur > stop:
            vals.append(cur)
            cur += step
    return array(vals)


def linspace(start: float, stop: float, num: int, dtype: int = 0) -> NdArray:
    _dt: int = dtype
    if num <= 0:
        return NdArray(np_alloc(1, 0, 1))
    h: int = np_alloc(1, num, 1)
    if num == 1:
        np_set(h, 0, start)
        return NdArray(h)

    step: float = (stop - start) / (num - 1)
    i: int = 0
    while i < num:
        np_set(h, i, start + i * step)
        i += 1
    return NdArray(h)



def add(a: NdArray, b: NdArray) -> NdArray:
    return a.add(b)


def add_out(a: NdArray, b: NdArray, out: NdArray) -> None:
    n: int = np_size(a.handle)
    i: int = 0
    while i < n:
        np_set(out.handle, i, np_get(a.handle, i) + np_get(b.handle, i))
        i += 1


def add_scalar_out(a: NdArray, s: float, out: NdArray) -> None:
    n: int = np_size(a.handle)
    i: int = 0
    while i < n:
        np_set(out.handle, i, np_get(a.handle, i) + s)
        i += 1


def mul_out(a: NdArray, b: NdArray, out: NdArray) -> None:
    n: int = np_size(a.handle)
    i: int = 0
    while i < n:
        np_set(out.handle, i, np_get(a.handle, i) * np_get(b.handle, i))
        i += 1


def mul_scalar_out(s: float, a: NdArray, out: NdArray) -> None:
    n: int = np_size(a.handle)
    i: int = 0
    while i < n:
        np_set(out.handle, i, s * np_get(a.handle, i))
        i += 1


def multiply(a: NdArray, b: NdArray) -> NdArray:
    return a.mul(b)


def sub(a: NdArray, b: NdArray) -> NdArray:
    return a.sub(b)


def mul(a: NdArray, b: NdArray) -> NdArray:
    return a.mul(b)


def div(a: NdArray, b: NdArray) -> NdArray:
    return a.div(b)


def dot(a: NdArray, b: NdArray) -> float:
    return a.dot(b)


def sum(a: NdArray) -> float:
    return a.sum()


def mean(a: NdArray) -> float:
    return a.mean()


def min(a: NdArray) -> float:
    return a.min()


def max(a: NdArray) -> float:
    return a.max()


def norm(a: NdArray) -> float:
    return sqrt(a.dot(a))


def matmul(a: NdArray, b: NdArray) -> NdArray:
    return a.matmul(b)


def transpose(a: NdArray) -> NdArray:
    return a.transpose()


def abs(a: NdArray) -> NdArray:
    """Element-wise absolute value of an `NdArray`."""
    rows: int = np_rows(a.handle)
    cols: int = np_cols(a.handle)
    h: int = np_alloc(2 if cols > 1 else 1, rows, cols)
    n: int = np_size(a.handle)
    i: int = 0
    while i < n:
        np_set(h, i, fabs(np_get(a.handle, i)))
        i += 1
    return NdArray(h)



def argmin(a: NdArray) -> int:
    """Index of the minimum element in an `NdArray`."""
    n: int = np_size(a.handle)
    if n == 0:
        raise ValueError("argmin of empty ndarray")
    best_i: int = 0
    best_v: float = np_get(a.handle, 0)
    i: int = 1
    while i < n:
        v: float = np_get(a.handle, i)
        if v < best_v:
            best_v = v
            best_i = i
        i += 1
    return best_i


def argmax(a: NdArray) -> int:
    """Index of the maximum element in an `NdArray`."""
    n: int = np_size(a.handle)
    if n == 0:
        raise ValueError("argmax of empty ndarray")
    best_i: int = 0
    best_v: float = np_get(a.handle, 0)
    i: int = 1
    while i < n:
        v: float = np_get(a.handle, i)
        if v > best_v:
            best_v = v
            best_i = i
        i += 1
    return best_i


class ndarray(NdArray):
    """Lowercase alias matching `numpy.ndarray`."""


class number:
    """Scalar numeric base marker matching `numpy.number`."""


class floating(number):
    """Floating-point scalar marker matching `numpy.floating`."""


class integer(number):
    """Integer scalar marker matching `numpy.integer`."""


def ascontiguousarray(a: NdArray) -> NdArray:
    """Return a contiguous `NdArray` (already contiguous float64 in pure FASM)."""
    return a


def minimum(a: NdArray, b: NdArray) -> NdArray:
    """Element-wise minimum of two equal-sized `NdArray` objects."""
    n: int = np_size(a.handle)
    if np_size(b.handle) != n:
        raise ValueError("minimum shape mismatch")
    rows: int = np_rows(a.handle)
    cols: int = np_cols(a.handle)
    h: int = np_alloc(2 if cols > 1 else 1, rows, cols)
    i: int = 0
    while i < n:
        va: float = np_get(a.handle, i)
        vb: float = np_get(b.handle, i)
        np_set(h, i, va if va <= vb else vb)
        i += 1
    return NdArray(h)



def maximum(a: NdArray, b: NdArray) -> NdArray:
    """Element-wise maximum of two equal-sized `NdArray` objects."""
    n: int = np_size(a.handle)
    if np_size(b.handle) != n:
        raise ValueError("maximum shape mismatch")
    rows: int = np_rows(a.handle)
    cols: int = np_cols(a.handle)
    h: int = np_alloc(2 if cols > 1 else 1, rows, cols)
    i: int = 0
    while i < n:
        va: float = np_get(a.handle, i)
        vb: float = np_get(b.handle, i)
        np_set(h, i, va if va >= vb else vb)
        i += 1
    return NdArray(h)



def isfinite(x: float) -> bool:
    """Return True if float scalar `x` is finite."""
    return _math_isfinite(x)


def nanmax(a: NdArray) -> float:
    """Return maximum non-NaN element of an `NdArray` (NaN if all elements are NaN)."""
    n: int = np_size(a.handle)
    if n == 0:
        raise ValueError("nanmax of empty ndarray")
    found: bool = False
    best: float = 0.0
    i: int = 0
    while i < n:
        v: float = np_get(a.handle, i)
        if not isnan(v) and (not found or v > best):
            best = v
            found = True
        i += 1
    return best if found else nan


def nanmin(a: NdArray) -> float:
    """Return minimum non-NaN element of an `NdArray` (NaN if all elements are NaN)."""
    n: int = np_size(a.handle)
    if n == 0:
        raise ValueError("nanmin of empty ndarray")
    found: bool = False
    best: float = 0.0
    i: int = 0
    while i < n:
        v: float = np_get(a.handle, i)
        if not isnan(v) and (not found or v < best):
            best = v
            found = True
        i += 1
    return best if found else nan


def cross(a: NdArray, b: NdArray) -> NdArray:
    """Compute 3D right-handed vector cross product `a x b`."""
    if np_size(a.handle) != 3 or np_size(b.handle) != 3:
        raise ValueError("cross expects two 3-element vectors")
    ax: float = np_get(a.handle, 0)
    ay: float = np_get(a.handle, 1)
    az: float = np_get(a.handle, 2)
    bx: float = np_get(b.handle, 0)
    by: float = np_get(b.handle, 1)
    bz: float = np_get(b.handle, 2)
    h: int = np_alloc(1, 3, 1)
    np_set(h, 0, ay * bz - az * by)
    np_set(h, 1, az * bx - ax * bz)
    np_set(h, 2, ax * by - ay * bx)
    return NdArray(h)



def hstack(arrays: list[NdArray]) -> NdArray:
    """Horizontally concatenate 1D/2D `NdArray` objects sharing row count."""
    if len(arrays) == 0:
        raise ValueError("hstack expects at least one array")
    rows: int = np_rows(arrays[0].handle)
    total_cols: int = 0
    for arr in arrays:
        if np_rows(arr.handle) != rows:
            raise ValueError("hstack row count mismatch")
        total_cols += np_cols(arr.handle)
    h: int = np_alloc(2 if rows > 1 or total_cols > 1 else 1, rows, total_cols)
    col_off: int = 0
    for arr in arrays:
        ac: int = np_cols(arr.handle)
        r: int = 0
        while r < rows:
            c: int = 0
            while c < ac:
                np_set(h, r * total_cols + col_off + c, np_get(arr.handle, r * ac + c))
                c += 1
            r += 1
        col_off += ac
    return NdArray(h)
