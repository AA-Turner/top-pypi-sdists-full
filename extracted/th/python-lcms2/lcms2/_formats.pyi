import numpy as np
from typing import Any, NamedTuple

__all__ = ["FORMATS", "FormatInfo", "as_array", "dtype_spec", "format_info", "parse_format"]

FORMATS: dict[str, tuple[int, str, int, int, bool]]

class FormatInfo(NamedTuple):
    dtype: np.dtype
    channels: int
    extra: int
    planar: bool

def format_info(fmt: int) -> FormatInfo: ...

def format_name(fmt: int) -> str: ...

def parse_format(fmt: str | int) -> int: ...

def is_format_name(value: Any) -> bool: ...

def dtype_spec(dtype: Any) -> tuple[int, bool]: ...

def as_array(data: Any, dtype: Any = None) -> np.ndarray: ...
