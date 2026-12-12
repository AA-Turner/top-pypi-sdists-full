import numpy as np
from ._rgb import RGBSpace

__all__ = ["ProPhotoRGBSpace", "prophoto_rgb"]

class ProPhotoRGBSpace(RGBSpace):
    name: str
    @staticmethod
    def decode(v: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(v: np.ndarray) -> np.ndarray: ...

prophoto_rgb: ProPhotoRGBSpace
