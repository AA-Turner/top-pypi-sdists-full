import os
import numpy as np
from pathlib import Path
from typing import Any
from numpy.typing import DTypeLike
from ._profile_builders import ProfileBuilders
from ._profile_data import ProfileData
from ._profile_header import ProfileHeader
from ._types import ProfileLike, WhitePointLike
from .icc import ICCSpace

__all__ = ["Profile"]

class Profile(ProfileBuilders, ProfileData, ProfileHeader):
    _handle: Any

    def __init__(
        self,
        source: ProfileLike = None,
        *,
        white_point: WhitePointLike | None = None,
        degrees: int = 2,
        temperature: float | None = None,
    ) -> None: ...
    @classmethod
    def _from_handle(
        cls,
        handle: Any,
        description: str | None = None,
        source_bytes: bytes | None = None,
    ) -> Profile: ...
    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> Profile: ...
    @classmethod
    def from_cube(cls, source: str | os.PathLike[str] | bytes | bytearray | memoryview) -> Profile: ...
    @classmethod
    def open(cls, path: str | os.PathLike[str]) -> Profile: ...
    @classmethod
    def from_bytes(cls, data: bytes | bytearray | memoryview) -> Profile: ...
    @classmethod
    def from_space(cls, space: Any, strict: bool = False) -> Profile: ...
    @classmethod
    def get(cls, name: str) -> Profile: ...
    @classmethod
    def names(cls) -> list[str]: ...
    @classmethod
    def builtin(cls, name: str) -> Profile: ...
    @classmethod
    def builtins(cls) -> list[str]: ...
    @property
    def space(self) -> ICCSpace: ...
    def to_bytes(self) -> bytes: ...
    def save(self, path: str | os.PathLike[str]) -> Path: ...
    def __reduce__(self) -> tuple[Any, ...]: ...
    def __copy__(self) -> Profile: ...
    def transform(
        self,
        data: Any,
        to: Any,
        *,
        intent: Any = "relative",
        bpc: bool = False,
        proof: Any = None,
        gamut_check: bool = False,
        alarm: Any = None,
        optimize: bool = True,
        precision: str = "auto",
        flags: Any = None,
        out: np.ndarray | None = None,
        out_dtype: DTypeLike | None = None,
        normalized: bool = False,
    ) -> np.ndarray: ...
    def __repr__(self) -> str: ...
