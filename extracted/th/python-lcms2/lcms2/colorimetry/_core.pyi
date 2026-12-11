import numpy as np
from _typeshed import Incomplete
from numpy.typing import ArrayLike

__all__ = ["D50", "D50_xyY", "D65", "D65_xyY", "as_float_array"]

def as_float_array(x: ArrayLike) -> np.ndarray: ...

D50: Incomplete
D65: Incomplete
D50_xyY: Incomplete
D65_xyY: Incomplete

def _triple(x: ArrayLike, name: str) -> np.ndarray: ...
