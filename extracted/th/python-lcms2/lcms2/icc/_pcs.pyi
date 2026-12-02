import numpy as np

__all__ = ["decode_lab_pcs", "encode_lab_pcs"]

def decode_lab_pcs(encoded01: np.ndarray, legacy16: bool = False) -> np.ndarray: ...

def encode_lab_pcs(lab: np.ndarray, legacy16: bool = False) -> np.ndarray: ...
