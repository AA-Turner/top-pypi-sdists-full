import numpy as np
from _typeshed import Incomplete
from ._rgb import RGBSpace

__all__ = ["SRGBSpace", "d65_white_matrix", "srgb", "srgb_decode", "srgb_encode"]

D65_TO_D50: Incomplete
SRGB_TO_XYZ_D65: Incomplete

def d65_white_matrix(rgb_to_xyz_d65: np.ndarray) -> np.ndarray: ...
def srgb_decode(v: np.ndarray) -> np.ndarray: ...
def srgb_encode(v: np.ndarray) -> np.ndarray: ...

class SRGBSpace(RGBSpace):
    name: str
    @staticmethod
    def decode(v: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(v: np.ndarray) -> np.ndarray: ...

srgb: SRGBSpace
