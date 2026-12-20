from typing import Any, TypeAlias
from .tracing import Node

Affine: TypeAlias = tuple[float, dict[tuple, tuple[Node, float]]]

def _node_width(node: Node) -> int | None: ...
def decompose_chain(
    root: Node,
    n_in: int,
    n_out: int,
    max_stages: int = 6,
) -> list[tuple[Any, ...]] | None: ...
