import numpy as np
from numpy.typing import ArrayLike

__all__ = ["D50", "D50_xyY", "D65", "D65_xyY", "as_float_array"]

def as_float_array(x: ArrayLike) -> np.ndarray: ...

D50: np.ndarray
D65: np.ndarray
D50_xyY: np.ndarray
D65_xyY: np.ndarray

def _triple(x: ArrayLike, name: str) -> np.ndarray: ...
