import builtins
import numpy as np
from collections.abc import Callable, Sequence
from typing import Any
from numpy.typing import ArrayLike, DTypeLike
from .._constants import DEFAULT_COPYRIGHT, DEFAULT_ICC_VERSION, DEFAULT_RENDERING_INTENT
from .._profile import Profile
from .._types import ColorSpaceLike, FlagLike, IntentLike, ProfileLike
from ..icc import ICCWriteResult

__all__ = ["ColorSpace"]

class ColorSpace:
    n_channels: int | None
    icc_colour_space_signature: bytes | None
    circular_device_channels: frozenset
    device_domain: tuple | builtins.list
    channel_names: Sequence[str] | None
    name: Any

    def __init__(
        self,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | builtins.list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> None: ...
    def __init_subclass__(cls, **kwargs: Any) -> None: ...
    @classmethod
    def names(cls) -> builtins.list[str]: ...
    @classmethod
    def get(cls, name: str) -> ColorSpace: ...
    @classmethod
    def list(cls) -> builtins.list[str]: ...
    def transform(
        self,
        data: ArrayLike,
        to: ColorSpaceLike | ProfileLike,
        *,
        intent: IntentLike = "relative",
        bpc: bool = False,
        proof: ProfileLike = None,
        gamut_check: bool = False,
        alarm: Any = None,
        optimize: bool = True,
        precision: str = "auto",
        flags: FlagLike | None = None,
        out: np.ndarray | None = None,
        out_dtype: DTypeLike | None = None,
        normalized: bool = False,
    ) -> np.ndarray: ...
    def to_xyz(self, values: Any, /) -> np.ndarray: ...
    def from_xyz(self, xyz: Any, /) -> np.ndarray: ...
    @property
    def profile(self) -> Profile: ...
    def to_icc_profile(
        self,
        path: str | None = None,
        *,
        version: int | tuple = DEFAULT_ICC_VERSION,
        intent: IntentLike = DEFAULT_RENDERING_INTENT,
        grid_size: int | None = None,
        description: str | None = None,
        copyright: str = DEFAULT_COPYRIGHT,
        force_clut: bool = False,
        strict: bool = False,
    ) -> ICCWriteResult: ...
    def __repr__(self) -> str: ...
