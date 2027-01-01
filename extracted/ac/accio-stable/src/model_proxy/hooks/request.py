"""Canonical LLM request handler exposed to the owning Harness."""

from __future__ import annotations

import copy
import inspect
from typing import Awaitable, Callable, Union

from model_proxy.errors import ProxyError
from model_proxy.types.errors import ErrorCode
from model_proxy.types.llmcall import (
    LLMCallContext,
    LLMCallRequest,
)


LLMCallRequestHandler = Callable[
    [LLMCallContext, LLMCallRequest],
    Union[None, Awaitable[None]],
]


async def notify_request_handler(
    handler: LLMCallRequestHandler,
    context: LLMCallContext,
    request: LLMCallRequest,
) -> None:
    """Notify an observer with an isolated prepared inbound-protocol request."""

    try:
        result = handler(context, copy.deepcopy(dict(request)))
        if inspect.isawaitable(result):
            result = await result
        if result is not None:
            raise TypeError("request handler must return None")
    except ProxyError:
        raise
    except Exception as exc:
        raise ProxyError(
            ErrorCode.BACKEND_ERROR,
            "Model request handler failed.",
        ) from exc
