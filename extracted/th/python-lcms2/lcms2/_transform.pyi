import numpy as np
from collections.abc import Sequence
from typing import Any
from numpy.typing import DTypeLike
from ._constants import Intent
from ._profile import Profile

__all__ = ["Transform", "get_alarm_codes", "set_adaptation_state", "set_alarm_codes"]

class Transform:
    profiles: tuple[Profile, ...]
    intent: Any
    proof: Any
    proof_intent: Any
    flags: Any

    def __init__(
        self,
        src: Any,
        *args: Any,
        intent: Any = Intent.RELATIVE_COLORIMETRIC,
        flags: Any = None,
        proof: Any = None,
        proof_intent: Any = Intent.RELATIVE_COLORIMETRIC,
        gamut_check: bool = False,
        bpc: bool | Sequence[bool] = False,
        optimize: bool = True,
        precision: str = 'auto',
        adaptation: Sequence[float] | None = None,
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
    def __repr__(self) -> str: ...

def supported_intents() -> dict[Intent | int, str]: ...

def get_alarm_codes() -> tuple[int, ...]: ...

def set_alarm_codes(codes: Sequence[int]) -> None: ...

def set_adaptation_state(state: float) -> float: ...
