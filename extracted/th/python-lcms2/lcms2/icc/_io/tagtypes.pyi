import numpy as np
from collections.abc import Sequence
from typing import Any
from .curve_tags import CurveDescriptor

def decode_lut8(body: bytes) -> dict[str, Any]: ...

def decode_lut16(body: bytes) -> dict[str, Any]: ...

def encode_lut16(
    in_ch: int,
    out_ch: int,
    grid: int,
    matrix: np.ndarray,
    in_tables: np.ndarray,
    clut: np.ndarray,
    out_tables: np.ndarray,
) -> bytes: ...

def decode_lutAtoB_or_BtoA(body: bytes) -> dict: ...

def encode_lutAtoB_or_BtoA(
    sig4: bytes,
    in_ch: int,
    out_ch: int,
    A_curves: Sequence[CurveDescriptor] | None = None,
    clut: np.ndarray | None = None,
    M_curves: Sequence[CurveDescriptor] | None = None,
    matrix: np.ndarray | None = None,
    matrix_offset: np.ndarray | None = None,
    B_curves: Sequence[CurveDescriptor] | None = None,
) -> bytes: ...
