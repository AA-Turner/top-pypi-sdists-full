import numpy as np
from ._base import ColorSpace

__all__ = ["CMYKSpace", "cmyk"]

class CMYKSpace(ColorSpace):
    name: str
    n_channels: int
    icc_colour_space_signature: bytes

    def to_xyz(self, cmyk: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

cmyk: CMYKSpace
