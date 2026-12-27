import numpy as np
from ._base import ColorSpace

__all__ = ["HWBSpace", "hwb"]

class HWBSpace(ColorSpace):
    name: str

    def to_xyz(self, hwb: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

hwb: HWBSpace
