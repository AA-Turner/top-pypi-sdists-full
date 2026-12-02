import datetime
import os
import numpy as np
from collections.abc import Sequence
from typing import Any
from numpy.typing import DTypeLike
from ._constants import ColorSpaceSignature, DeviceClass, Intent
from ._profile_data import ProfileData
from .icc import ICCSpace

__all__ = ["Profile"]

class Profile(ProfileData):
    def __init__(
        self,
        source: Any = None,
        *,
        white_point: Any = None,
        degrees: int = 2,
        temperature: float | None = None,
    ) -> None: ...
    @classmethod
    def open(cls, path: str | os.PathLike[str]) -> Profile: ...
    @classmethod
    def from_bytes(cls, data: bytes | bytearray | memoryview) -> Profile: ...
    @classmethod
    def from_space(cls, space: Any, strict: bool = False) -> Profile: ...
    @classmethod
    def builtin(cls, name: str) -> Profile: ...
    @staticmethod
    def builtins() -> list[str]: ...
    @classmethod
    def srgb(cls) -> Profile: ...
    @classmethod
    def lab(
        cls,
        white_point: Any = None,
        *,
        version: int = 4,
        degrees: int = 2,
        temperature: float | None = None,
    ) -> Profile: ...
    @classmethod
    def xyz(cls) -> Profile: ...
    @classmethod
    def rgb(
        cls,
        white_point: Any = 'D65',
        primaries: Sequence[Sequence[float]] = ((0.64, 0.33), (0.3, 0.6), (0.15, 0.06)),
        gamma: Any = 2.2,
        *,
        degrees: int = 2,
        description: str | None = None,
    ) -> Profile: ...
    @classmethod
    def gray(
        cls,
        white_point: Any = 'D50',
        gamma: Any = 2.2,
        *,
        degrees: int = 2,
    ) -> Profile: ...
    @classmethod
    def abstract(
        cls,
        brightness: float = 0.0,
        contrast: float = 1.0,
        hue: float = 0.0,
        saturation: float = 0.0,
        *,
        temp_src: int = 0,
        temp_dst: int = 0,
        lut_points: int = 17,
    ) -> Profile: ...
    @classmethod
    def ink_limiting(cls, limit: float = 300.0, color_space: str = 'CMYK') -> Profile: ...
    @classmethod
    def linearization(cls, curves: Sequence[Any], color_space: str = 'RGB') -> Profile: ...
    @property
    def space(self) -> ICCSpace: ...
    def to_bytes(self) -> bytes: ...
    def save(self, path: str | os.PathLike[str]) -> None: ...
    def __copy__(self) -> Profile: ...
    @property
    def header(self) -> dict[str, Any]: ...
    def set_header(self, **fields: Any) -> None: ...
    @property
    def color_space(self) -> ColorSpaceSignature | str: ...
    @property
    def pcs(self) -> ColorSpaceSignature | str: ...
    @property
    def device_class(self) -> DeviceClass | str: ...
    @device_class.setter
    def device_class(self, value: DeviceClass | str) -> None: ...
    @property
    def version(self) -> float: ...
    @version.setter
    def version(self, value: float) -> None: ...
    @property
    def channels(self) -> int: ...
    @property
    def rendering_intent(self) -> Intent | int: ...
    @rendering_intent.setter
    def rendering_intent(self, value: Intent | int | str) -> None: ...
    @property
    def creation_date(self) -> datetime.datetime | None: ...
    @property
    def profile_id(self) -> bytes: ...
    def compute_id(self) -> bytes: ...
    def transform(
        self,
        data: Any,
        to: Any,
        *,
        intent: Any = 'relative',
        bpc: bool = False,
        proof: Any = None,
        gamut_check: bool = False,
        optimize: bool = True,
        precision: str = 'auto',
        flags: Any = None,
        out: np.ndarray | None = None,
        out_dtype: DTypeLike | None = None,
    ) -> np.ndarray: ...
    def __repr__(self) -> str: ...
