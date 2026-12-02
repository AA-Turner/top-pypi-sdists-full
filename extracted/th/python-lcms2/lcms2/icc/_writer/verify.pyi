import numpy as np
from collections.abc import Callable, Mapping
from numpy.typing import ArrayLike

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
