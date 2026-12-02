import numpy as np
from collections.abc import Callable
from typing import TypeAlias
from .._io.curve_tags import CurveDescriptor

CurveFn: TypeAlias = Callable[[np.ndarray], np.ndarray]
TRC_SAMPLES: int

def evaluate(fn: CurveFn, x: np.ndarray) -> np.ndarray: ...

def detect_power_law(
    fn: CurveFn,
    lo: float,
    hi: float,
) -> float | None: ...

def detect_signed_power_law(
    fn: CurveFn,
    lo: float,
    hi: float,
) -> float | None: ...

def finite_range(
    fn: CurveFn,
    lo: float,
    hi: float,
    inner_lo: float,
    inner_hi: float,
) -> tuple[float, float] | None: ...

def adaptive_segments(
    fn: CurveFn,
    lo: float,
    hi: float,
    n_first: int = 4096,
    rel_tol: float = 1e-07,
) -> list[tuple[float, float, np.ndarray]]: ...

def power_curve(g: float, signed: bool = False) -> bytes: ...

def v5_curve(
    fn: CurveFn,
    lo: float,
    hi: float,
) -> bytes: ...

def trc_tag(
    fn: CurveFn,
    version_major: int,
    n: int = ...,
) -> bytes: ...

def sampled_curve(fn: CurveFn, n: int = ...) -> CurveDescriptor: ...

def identity_curve() -> CurveDescriptor: ...
