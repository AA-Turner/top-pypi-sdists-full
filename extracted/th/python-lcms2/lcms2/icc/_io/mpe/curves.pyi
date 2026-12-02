import numpy as np
from collections.abc import Sequence
from typing import Any

FORMULA_PARAM_COUNTS: dict[int, int]

def eval_formula(
    func_type: int,
    p: Sequence[float],
    x: np.ndarray,
) -> np.ndarray: ...

def constant_segment(value: float) -> tuple[str, int, list[float]]: ...

def encode_segmented_curve(breakpoints: Sequence[float], segments: Sequence[tuple[Any, ...]]) -> bytes: ...

def encode_curveset_element(curves: Sequence[bytes]) -> bytes: ...

def decode_curveset_element(buf: bytes) -> dict: ...

def eval_curveset_channel(curve: dict, x: np.ndarray) -> np.ndarray: ...
