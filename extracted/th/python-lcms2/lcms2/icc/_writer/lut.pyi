import numpy as np
from collections.abc import Sequence
from . import curves as cv
from .context import Context

def encode_lut(
    major: int,
    n: int,
    is_b2a: bool,
    in_curves: Sequence[cv.CurveFn] | None,
    clut: np.ndarray,
    out_curves: Sequence[cv.CurveFn] | None,
) -> bytes: ...
def pcs_overflow(ctx: Context) -> float: ...
def write_exact_lut(ctx: Context, tags: dict, notes: list) -> bool: ...
