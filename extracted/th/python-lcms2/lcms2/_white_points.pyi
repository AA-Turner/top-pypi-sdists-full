import numpy as np
from numpy.typing import ArrayLike

__all__ = ["illuminant_xyY", "white_xyz"]

def illuminant_xyY(name: str, degrees: int = 2) -> tuple[float, float, float]: ...
def white_xyz(white_point: ArrayLike | str | None, name: str = "white_point") -> np.ndarray: ...
