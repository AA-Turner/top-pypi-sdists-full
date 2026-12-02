from collections.abc import Callable
from typing import Any
from .graph import Node

def trace_function(fn: Callable[[Any], Any], n_channels: int) -> tuple[Node, int]: ...
