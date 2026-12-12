import numpy as np
from ._rgb import RGBSpace

__all__ = ["Rec2100PQSpace", "rec2100_pq", "pq_decode", "pq_encode"]

def pq_decode(e: np.ndarray) -> np.ndarray: ...
def pq_encode(y: np.ndarray) -> np.ndarray: ...

class Rec2100PQSpace(RGBSpace):
    name: str
    @staticmethod
    def decode(e: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def encode(y: np.ndarray) -> np.ndarray: ...

rec2100_pq: Rec2100PQSpace
