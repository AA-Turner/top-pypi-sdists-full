import numpy as np
from numpy.typing import ArrayLike

__all__ = [
    "adapt",
    "adaptation_matrix",
    "lab_to_lch",
    "lab_to_xyz",
    "lch_to_lab",
    "xyy_to_xyz",
    "xyz_to_lab",
    "xyz_to_xyy",
]

def xyz_to_lab(xyz: ArrayLike, white_point: ArrayLike | str | None = None) -> np.ndarray: ...
def lab_to_xyz(lab: ArrayLike, white_point: ArrayLike | str | None = None) -> np.ndarray: ...
def lab_to_lch(lab: ArrayLike) -> np.ndarray: ...
def lch_to_lab(lch: ArrayLike) -> np.ndarray: ...
def xyz_to_xyy(xyz: ArrayLike) -> np.ndarray: ...
def xyy_to_xyz(xyy: ArrayLike) -> np.ndarray: ...
def adaptation_matrix(
    src_white_point: ArrayLike | str,
    dst_white_point: ArrayLike | str,
    method: str = "bradford",
) -> np.ndarray: ...
def adapt(
    xyz: ArrayLike,
    src_white_point: ArrayLike | str,
    dst_white_point: ArrayLike | str,
    method: str = "bradford",
) -> np.ndarray: ...
