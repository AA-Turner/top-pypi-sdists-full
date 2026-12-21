import numpy as np
from .tracing import Node

__all__ = ["lift_affine", "peel_implicit_linear_stack", "peel_matrix"]

def peel_matrix(node: Node) -> tuple[Node, np.ndarray, np.ndarray] | None: ...
def peel_implicit_linear_stack(
    node: Node,
    expected_ch: int,
) -> tuple[Node, np.ndarray, np.ndarray] | None: ...
def lift_affine(node: Node, expected_ch: int) -> Node | tuple[Node, np.ndarray, np.ndarray] | None: ...
