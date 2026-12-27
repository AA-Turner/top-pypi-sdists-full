import numpy as np
from ._base import ColorSpace

__all__ = ["OKLChSpace", "oklch"]

class OKLChSpace(ColorSpace):
    name: str

    def to_xyz(self, oklch: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

oklch: OKLChSpace
