import numpy as np
from ._rgb import RGBSpace

__all__ = ["Rec2020Space", "rec2020"]

class Rec2020Space(RGBSpace):
    name: str
    @staticmethod
    def decode(v: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(v: np.ndarray) -> np.ndarray: ...

rec2020: Rec2020Space
