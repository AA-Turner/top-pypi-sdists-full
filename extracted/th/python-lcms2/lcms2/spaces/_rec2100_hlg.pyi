import numpy as np
from ._rgb import RGBSpace

__all__ = ["Rec2100HLGSpace", "rec2100_hlg", "hlg_decode", "hlg_encode"]

def hlg_encode(lin: np.ndarray) -> np.ndarray: ...
def hlg_decode(e: np.ndarray) -> np.ndarray: ...

class Rec2100HLGSpace(RGBSpace):
    name: str
    @staticmethod
    def decode(e: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(lin: np.ndarray) -> np.ndarray: ...

rec2100_hlg: Rec2100HLGSpace
