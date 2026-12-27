import numpy as np
from ._base import ColorSpace

__all__ = ["OKLabSpace", "oklab"]

class OKLabSpace(ColorSpace):
    name: str

    def to_xyz(self, oklab: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

oklab: OKLabSpace
