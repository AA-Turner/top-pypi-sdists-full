import numpy as np
from collections.abc import Sequence
from typing import TypeAlias

__all__ = [
    "decode_curv",
    "encode_curv",
    "decode_para",
    "encode_para",
    "eval_para",
    "invert_para",
    "eval_curve",
    "invert_curve_numeric",
]

CurveDescriptor: TypeAlias = tuple[str, np.ndarray | tuple[int, Sequence[float]]]

def decode_curv(body: bytes) -> np.ndarray: ...

def encode_curv(samples: np.ndarray) -> bytes: ...

def decode_para(body: bytes) -> tuple[int, list[float]]: ...

def encode_para(func_type: int, params: Sequence[float]) -> bytes: ...

def eval_para(
    func_type: int,
    params: Sequence[float],
    x: np.ndarray,
) -> np.ndarray: ...

def invert_para(
    func_type: int,
    params: Sequence[float],
    y: np.ndarray,
) -> np.ndarray: ...

def eval_curve(curve: CurveDescriptor, x: np.ndarray) -> np.ndarray: ...

def invert_curve_numeric(
    curve: CurveDescriptor,
    y: np.ndarray,
    lo: float = 0.0,
    hi: float = 1.0,
    iters: int = 40,
) -> np.ndarray: ...
