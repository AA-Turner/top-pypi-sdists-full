import numpy as np
from numpy.typing import ArrayLike

__all__ = ["delta_e"]

def delta_e(
    lab1: ArrayLike,
    lab2: ArrayLike,
    method: str = "2000",
    **params: float,
) -> np.ndarray | np.float64: ...
