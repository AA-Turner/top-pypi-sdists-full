import numpy as np
from .structure import Chain

XYZ_SCALE: float

def encode_chain(
    chain: Chain,
    is_b2a: bool,
    n: int,
    version_major: int,
    samples: np.ndarray,
) -> bytes | None: ...
