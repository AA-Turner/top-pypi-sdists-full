from collections.abc import Sequence
from typing import TypeAlias

CalcOps: TypeAlias = Sequence[tuple[str, float | tuple[int, int]]]

def encode_calc_element(
    in_ch: int,
    out_ch: int,
    ops: CalcOps,
) -> bytes: ...

def decode_calc_element(buf: bytes) -> dict: ...

def validate_calc_element(
    decoded: dict,
    in_ch: int,
    out_ch: int,
) -> None: ...
