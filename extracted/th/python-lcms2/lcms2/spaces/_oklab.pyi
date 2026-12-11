import numpy as np
from ._base import ColorSpace

__all__ = ["OKLabSpace", "oklab"]

class OKLabSpace(ColorSpace):
    name: str
    icc_colour_space_signature: bytes
    channel_names: tuple[str, str, str]
    device_domain: list[tuple[float, float]]

    def to_xyz(self, oklab: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

oklab: OKLabSpace
