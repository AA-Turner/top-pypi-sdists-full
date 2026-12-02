import numpy as np
from collections.abc import Callable, Collection
from typing import Any
from ._io.profile import ICCProfile

XYZ_U1F15_SCALE: float

class BuiltTransform:
    to_xyz: Callable[[np.ndarray], np.ndarray]
    from_xyz: Callable[[np.ndarray], np.ndarray]
    kind: str
    n_channels: int

    def __init__(
        self,
        to_xyz: Callable[[np.ndarray], np.ndarray],
        from_xyz: Callable[[np.ndarray], np.ndarray],
        kind: str,
        n_channels: int,
    ) -> None: ...

def build_transform(profile: ICCProfile) -> BuiltTransform: ...

class LutStage:
    is_b2a: bool
    circular: Any
    kind: str
    data: Any
    in_ch: Any
    out_ch: Any
    pcs: bytes
    legacy_lab: Any
    real_valued: Any
    use_matrix: Any

    def __init__(
        self,
        raw: bytes,
        pcs: bytes,
        is_b2a: bool,
        circular: Collection[int],
    ) -> None: ...
    def __call__(self, x: np.ndarray) -> np.ndarray: ...
    def decode_pcs(self, pcs_values: np.ndarray) -> np.ndarray: ...
    def encode_pcs(self, xyz: np.ndarray) -> np.ndarray: ...

def read_circular_channels(profile: ICCProfile) -> frozenset[int]: ...

def read_device_domain(profile: ICCProfile, n_channels: int) -> list[tuple[float, float]] | None: ...
