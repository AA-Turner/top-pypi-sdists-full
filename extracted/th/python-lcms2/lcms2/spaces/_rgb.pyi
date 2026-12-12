import numpy as np
from collections.abc import Callable, Sequence
from typing import Any
from ._base import ColorSpace

__all__ = ["RGBSpace", "mat3"]

def mat3(matrix: np.ndarray, values: Any) -> Any: ...

class RGBSpace(ColorSpace):
    n_channels: int
    matrix: np.ndarray
    @staticmethod
    def decode(v: np.ndarray, /) -> np.ndarray: ...
    @staticmethod
    def encode(v: np.ndarray, /) -> np.ndarray: ...
    def __init__(
        self,
        *,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> None: ...
    def to_xyz(self, rgb: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...
