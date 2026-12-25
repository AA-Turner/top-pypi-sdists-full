from __future__ import annotations

import contextlib
import sys
from collections.abc import Iterator
from typing import Any

from bitfab.constants import _replay_context, _seed_context

FUNCTION_RUNNING_KEY = "function_running"


def _open_span_around() -> bool:
    from_client = sys.modules.get("bitfab.client")
    stack = from_client._span_stack.get() if from_client is not None else None
    return any(not span.get("returned") for span in stack or ())


def traced_function_is_running() -> bool:
    context = _replay_context.get() or _seed_context.get() or {}
    return bool(context.get(FUNCTION_RUNNING_KEY)) or _open_span_around()


@contextlib.contextmanager
def while_function_runs(context: dict[str, Any]) -> Iterator[None]:
    context[FUNCTION_RUNNING_KEY] = True
    try:
        yield
    finally:
        context[FUNCTION_RUNNING_KEY] = False
