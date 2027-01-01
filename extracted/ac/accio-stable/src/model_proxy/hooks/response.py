"""Canonical LLM response handler exposed to the owning Harness."""

from __future__ import annotations

import copy
import inspect
from typing import Awaitable, Callable, Union

from model_proxy.errors import ProxyError
from model_proxy.types.errors import ErrorCode
from model_proxy.types.llmcall import (
    LLMCallContext,
    LLMCallResponse,
)


LLMCallResponseHandler = Callable[
    [LLMCallContext, LLMCallResponse],
    Union[None, Awaitable[None]],
]


async def notify_response_handler(
    handler: LLMCallResponseHandler,
    context: LLMCallContext,
    response: LLMCallResponse,
) -> None:
    """Notify an observer with an isolated inbound-protocol response or event."""

    try:
        result = handler(context, copy.deepcopy(response))
        if inspect.isawaitable(result):
            result = await result
        if result is not None:
            raise TypeError("response handler must return None")
    except ProxyError:
        raise
    except Exception as exc:
        raise ProxyError(
            ErrorCode.BACKEND_ERROR,
            "Model response handler failed.",
        ) from exc
