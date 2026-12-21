import os
import numpy as np
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from numpy.typing import DTypeLike
from ._constants import Intent
from ._profile import Profile
from ._types import FlagLike, IntentLike, ProfileLike

__all__ = ["Transform"]

class Transform:
    normalized: bool
    profiles: tuple[Profile, ...]
    intent: Any
    flags: Any
    proof: Any
    proof_intent: Any

    def __init__(
        self,
        src: ProfileLike,
        *args: ProfileLike,
        intent: IntentLike | Sequence[IntentLike] = Intent.RELATIVE_COLORIMETRIC,
        flags: FlagLike | None = None,
        proof: ProfileLike = None,
        proof_intent: IntentLike = Intent.RELATIVE_COLORIMETRIC,
        gamut_check: bool = False,
        bpc: bool | Sequence[bool] = False,
        optimize: bool = True,
        precision: str = "auto",
        adaptation: Sequence[float] | None = None,
        normalized: bool = False,
        alarm: Sequence[float] | None = None,
        preserve_black: bool | str = False,
    ) -> None: ...
    @property
    def input_profile(self) -> Profile: ...
    @property
    def output_profile(self) -> Profile: ...
    @property
    def input_format(self) -> str | None: ...
    @property
    def output_format(self) -> str | None: ...
    def apply(
        self,
        data: Any,
        out: np.ndarray | None = None,
        *,
        out_dtype: DTypeLike | None = None,
    ) -> np.ndarray: ...
    def to_device_link(self, version: float = 4.3, flags: Any = None) -> Profile: ...
    def to_cube(
        self,
        path: str | os.PathLike[str] | None = None,
        size: int = 33,
        *,
        title: str | None = None,
    ) -> Path | str: ...
    def __repr__(self) -> str: ...
    def __call__(
        self,
        data: Any,
        out: np.ndarray | None = None,
        *,
        out_dtype: DTypeLike | None = None,
    ) -> np.ndarray: ...
