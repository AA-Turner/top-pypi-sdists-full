import numpy as np
from collections.abc import Iterable, Sequence

__all__ = [
    "decode_XYZType",
    "encode_XYZType",
    "decode_sf32",
    "encode_sf32",
    "decode_text",
    "encode_text",
    "decode_desc_v2",
    "encode_desc_v2",
    "decode_mluc",
    "encode_mluc",
]

def decode_XYZType(body: bytes) -> list[tuple[float, float, float]]: ...

def encode_XYZType(xyz_list: Iterable[Sequence[float]]) -> bytes: ...

def decode_sf32(body: bytes) -> np.ndarray: ...

def encode_sf32(values: np.ndarray) -> bytes: ...

def decode_text(body: bytes) -> str: ...

def encode_text(s: str) -> bytes: ...

def decode_desc_v2(body: bytes) -> str: ...

def encode_desc_v2(s: str) -> bytes: ...

def decode_mluc(body: bytes) -> dict: ...

def encode_mluc(strings: dict) -> bytes: ...
