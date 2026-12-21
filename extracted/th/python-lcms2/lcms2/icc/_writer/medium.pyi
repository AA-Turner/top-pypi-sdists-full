import numpy as np
from typing import Any
from _typeshed import Incomplete
from ...spaces import ColorSpace

__all__ = ["PRM_BLACK", "PerceptualMedium"]

PRM_BLACK: Incomplete

class PerceptualMedium:
    space: ColorSpace
    scale: Any

    def __init__(self, space: ColorSpace) -> None: ...
    def __getattr__(self, name: str) -> Any: ...
    def to_xyz(self, device: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...
