import numpy as np
from collections.abc import Callable
from typing import TypeAlias
from .tracing import Node

__all__ = [
    "compile_scalar_expr",
    "find_unique_select",
    "node_width",
    "peel_curveset",
    "peel_vectorized_curveset",
]

_Curve: TypeAlias = Callable[[np.ndarray], np.ndarray]

def peel_curveset(node: Node) -> tuple[Node, list[_Curve], list[int]] | None: ...
def node_width(node: Node) -> int | None: ...
def find_unique_select(node: Node) -> Node | None: ...
def compile_scalar_expr(node: Node, select_node: Node) -> _Curve: ...
def peel_vectorized_curveset(node: Node, expected_ch: int) -> tuple[Node, list[_Curve]] | None: ...
