import numpy as np
from ..colorimetry import lab_to_lch as lab_to_lch, lch_to_lab as lch_to_lab
from ._base import ColorSpace

__all__ = ["LChSpace", "lch", "lab_to_lch", "lch_to_lab"]

class LChSpace(ColorSpace):
    name: str
    icc_colour_space_signature: bytes
    channel_names: tuple[str, str, str]
    device_domain: list[tuple[float, float]]

    def to_xyz(self, lch: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

lch: LChSpace
