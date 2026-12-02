from collections.abc import Iterable
from typing import Any
from _typeshed import Incomplete
from numpy.typing import ArrayLike

class Node:
    op: str
    args: tuple[Node, ...]
    meta: dict[str, Any] | dict
    width: int | None

    def __init__(
        self,
        op: str,
        args: tuple[Node, ...],
        meta: dict[str, Any] | None = None,
        width: int | None = None,
    ) -> None: ...
    def __repr__(self) -> str: ...

class TraceAbort(Exception):
    ...

_SUPPORTED_UFUNCS: dict
UNARY_FUNCS: dict
BINARY_FUNCS: dict
COMPARISON_FUNCS: dict

def const_node(value: ArrayLike) -> Node: ...

ELEMENTWISE_OPS: Incomplete

def select_node(node: Node, index: int) -> Node: ...

def per_channel(node: Node) -> Node: ...

def stack_node(nodes: Iterable[Node]) -> Node: ...
