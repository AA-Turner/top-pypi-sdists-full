"""Synchronous, trusted Harness preparation of an isolated raw request."""

from copy import deepcopy
import json
from collections.abc import Mapping
from typing import Callable

from model_proxy.errors import ProxyError
from model_proxy.types.errors import ErrorCode
from model_proxy.types.config import PROTECTED_HEADERS, validate_header
from model_proxy.types.llmcall import LLMCallContext, LLMCallRequest, LLMCallRequestPreparation


LLMCallRequestPreparationHandler = Callable[
    [LLMCallContext, LLMCallRequest], LLMCallRequestPreparation | None,
]


def prepare_request(handler, context: LLMCallContext, request: LLMCallRequest) -> LLMCallRequestPreparation:
    try:
        result = handler(context, deepcopy(dict(request)))
        if result is None:
            return LLMCallRequestPreparation(request)
        if not isinstance(result, LLMCallRequestPreparation) or type(result.count_step) is not bool or not (
            isinstance(result.request, Mapping)
        ):
            raise TypeError("Invalid Harness request preparation.")
        prepared = deepcopy(dict(result.request))
        json.dumps(prepared, allow_nan=False)
        if not isinstance(result.headers, Mapping):
            raise TypeError("Prepared headers must be a mapping")
        headers = dict(result.headers)
        for name, value in headers.items():
            validate_header(name, value)
            if name.lower() in PROTECTED_HEADERS:
                raise ValueError("Invalid or protected prepared header")
        return LLMCallRequestPreparation(
            prepared, result.count_step, {key.lower(): value for key, value in headers.items()})
    except Exception as exc:
        raise ProxyError(ErrorCode.BACKEND_ERROR, "Model request preparation failed.") from exc
