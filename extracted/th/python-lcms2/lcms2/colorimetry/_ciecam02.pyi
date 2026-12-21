import numpy as np
from typing import Any
from numpy.typing import ArrayLike

__all__ = ["CIECAM02"]

class CIECAM02:
    white_point: Any
    adapting_luminance: Any
    background: Any
    surround: Any
    degree: Any

    def __init__(
        self,
        white_point: ArrayLike | str,
        adapting_luminance: float = 64.0,
        background: float = 20.0,
        surround: str = "average",
        degree: float | str = "auto",
    ) -> None: ...
    def forward(self, xyz: ArrayLike) -> np.ndarray: ...
    def reverse(self, jch: ArrayLike) -> np.ndarray: ...
    def __repr__(self) -> str: ...
