import numpy as np
from ._base import ColorSpace

__all__ = ["HSVSpace", "hsv", "hsv_to_rgb", "rgb_to_hsv"]

def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray: ...
def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray: ...

class HSVSpace(ColorSpace):
    name: str

    def to_xyz(self, hsv: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

hsv: HSVSpace
