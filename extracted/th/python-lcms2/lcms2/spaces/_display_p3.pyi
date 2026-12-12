import numpy as np
from ._rgb import RGBSpace

__all__ = ["DisplayP3Space", "display_p3"]

class DisplayP3Space(RGBSpace):
    name: str
    @staticmethod
    def decode(v: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(v: np.ndarray) -> np.ndarray: ...

display_p3: DisplayP3Space
