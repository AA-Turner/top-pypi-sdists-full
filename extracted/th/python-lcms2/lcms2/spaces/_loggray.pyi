import numpy as np
from collections.abc import Callable, Sequence
from typing import Any
from ._base import ColorSpace

__all__ = ["LogGraySpace", "loggray"]

class LogGraySpace(ColorSpace):
    name: str
    n_channels: int
    black: Any
    white: Any

    def __init__(
        self,
        black: float = 0.001,
        white: Any = None,
        *,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> None: ...
    def to_xyz(self, gray: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

loggray: LogGraySpace
