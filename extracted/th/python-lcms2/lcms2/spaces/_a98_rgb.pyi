import numpy as np
from ._rgb import RGBSpace

__all__ = ["A98RGBSpace", "a98_rgb"]

class A98RGBSpace(RGBSpace):
    name: str
    @staticmethod
    def decode(v: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(v: np.ndarray) -> np.ndarray: ...

a98_rgb: A98RGBSpace
