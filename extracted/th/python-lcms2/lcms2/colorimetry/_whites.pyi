import numpy as np
from numpy.typing import ArrayLike

__all__ = ["temperature_from_white_point", "white_point_from_temperature"]

def white_point_from_temperature(kelvin: ArrayLike) -> np.ndarray: ...

def temperature_from_white_point(
    xyy: ArrayLike,
    *,
    space: str = 'xyY',
) -> np.ndarray: ...
