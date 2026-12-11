import numpy as np
from ._base import ColorSpace

__all__ = ["HWBSpace", "hwb"]

class HWBSpace(ColorSpace):
    name: str
    n_channels: int
    icc_colour_space_signature: bytes
    channel_names: tuple[str, str, str]
    device_domain: list[tuple[float, float]]

    def to_xyz(self, hwb: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

hwb: HWBSpace
