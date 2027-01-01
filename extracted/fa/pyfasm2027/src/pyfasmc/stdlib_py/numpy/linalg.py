"""Pure-FASM compiled `numpy.linalg` module (SSE2 float64 vector/matrix helpers)."""

from __future__ import annotations

from math import fabs, sqrt

from _pyfasmc_native import np_alloc, np_cols, np_dot, np_get2, np_rows, np_set2, np_size

from ._core import NdArray


def norm(a: NdArray) -> float:
    """Compute Euclidean (L2) norm of an `NdArray`."""
    return sqrt(np_dot(a.handle, a.handle))


def norm_handle(handle: int) -> float:
    """Compute Euclidean (L2) norm of a raw `NdArray` handle."""
    return sqrt(np_dot(handle, handle))


def is_empty_handle(handle: int) -> bool:
    return np_size(handle) == 0


def inv(a: NdArray) -> NdArray:
    """Invert a square matrix via Gauss-Jordan elimination with partial pivoting."""
    n: int = np_rows(a.handle)
    cols: int = np_cols(a.handle)
    if n != cols or n <= 0:
        raise ValueError("inv expects a non-empty square matrix")
    aug: list[float] = [0.0] * (n * n * 2)
    r: int = 0
    while r < n:
        c: int = 0
        while c < n:
            aug[r * (2 * n) + c] = np_get2(a.handle, r, c)
            aug[r * (2 * n) + n + c] = 1.0 if r == c else 0.0
            c += 1
        r += 1
    col: int = 0
    while col < n:
        piv_r: int = col
        piv_v: float = fabs(aug[col * (2 * n) + col])
        rr: int = col + 1
        while rr < n:
            cand: float = fabs(aug[rr * (2 * n) + col])
            if cand > piv_v:
                piv_v = cand
                piv_r = rr
            rr += 1
        if piv_v < 1e-15:
            raise ValueError("Singular matrix")
        if piv_r != col:
            k: int = 0
            while k < 2 * n:
                tmp: float = aug[col * (2 * n) + k]
                aug[col * (2 * n) + k] = aug[piv_r * (2 * n) + k]
                aug[piv_r * (2 * n) + k] = tmp
                k += 1
        diag: float = aug[col * (2 * n) + col]
        k = 0
        while k < 2 * n:
            aug[col * (2 * n) + k] = aug[col * (2 * n) + k] / diag
            k += 1
        rr = 0
        while rr < n:
            if rr != col:
                factor: float = aug[rr * (2 * n) + col]
                if factor != 0.0:
                    k = 0
                    while k < 2 * n:
                        aug[rr * (2 * n) + k] -= factor * aug[col * (2 * n) + k]
                        k += 1
            rr += 1
        col += 1
    h: int = np_alloc(2, n, n)
    r = 0
    while r < n:
        c = 0
        while c < n:
            np_set2(h, r, c, aug[r * (2 * n) + n + c])
            c += 1
        r += 1
    return NdArray(h)
