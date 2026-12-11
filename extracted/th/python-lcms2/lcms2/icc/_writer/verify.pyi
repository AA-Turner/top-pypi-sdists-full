import numpy as np
from collections.abc import Callable, Mapping
from numpy.typing import ArrayLike
from .context import Context
from .result import SampledError

VERIFY_RTOL: float
VERIFY_MAX_RTOL: float

def call(fn: Callable[[np.ndarray], ArrayLike], x: np.ndarray) -> np.ndarray: ...
def agrees(
    expected: np.ndarray,
    actual: np.ndarray,
    periods: Mapping[int, float] | None = None,
    rtol: float = ...,
    max_rtol: float = ...,
) -> bool: ...
def encodable(ctx: Context) -> np.ndarray: ...
def measure_sampled(ctx: Context, raw: bytes) -> SampledError: ...
