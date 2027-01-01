"""Ordered, event-loop-confined LLM call handler registrations."""

from __future__ import annotations

from model_proxy.types.config import PROTECTED_HEADERS
from model_proxy.hooks.disposable import Disposable
from model_proxy.hooks.preparation import LLMCallRequestPreparationHandler, prepare_request
from model_proxy.hooks.request import LLMCallRequestHandler, notify_request_handler
from model_proxy.hooks.response import LLMCallResponseHandler, notify_response_handler
from model_proxy.types.llmcall import (
    LLMCallContext,
    LLMCallRequest,
    LLMCallRequestPreparation,
    LLMCallResponse,
)


class ModelProxyHooks:
    """Own request and response registrations for one Model Proxy instance."""

    def __init__(self) -> None:
        self._request_handlers: list[LLMCallRequestHandler] = []
        self._response_handlers: list[LLMCallResponseHandler] = []
        self._upstream_request_handlers: list[LLMCallRequestHandler] = []
        self._upstream_response_handlers: list[LLMCallResponseHandler] = []
        self._preparation_handler: LLMCallRequestPreparationHandler | None = None
        self.defers_step = False
        self.request_headers: frozenset[str] = frozenset()

    @property
    def has_request_preparation(self) -> bool:
        return self._preparation_handler is not None

    def register_llmcall_request_preparation(
        self, handler: LLMCallRequestPreparationHandler, *, request_headers: tuple[str, ...] = (),
        can_skip_step: bool = True,
    ) -> Disposable:
        if not callable(handler):
            raise TypeError("request preparation must be callable")
        if self._preparation_handler is not None:
            raise RuntimeError("Model Proxy already has an owning request preparation")
        headers = frozenset(name.lower() for name in request_headers)
        if headers & PROTECTED_HEADERS:
            raise ValueError("Preparation cannot observe protected headers")
        self._preparation_handler = handler
        self.defers_step = can_skip_step
        self.request_headers = headers

        def remove() -> None:
            self._preparation_handler = None
            self.defers_step = False
            self.request_headers = frozenset()

        return Disposable(remove)

    def prepare_request(self, context: LLMCallContext, request: LLMCallRequest) -> LLMCallRequestPreparation:
        if self._preparation_handler is None:
            return LLMCallRequestPreparation(request)
        return prepare_request(self._preparation_handler, context, request)

    @staticmethod
    def _registration(handlers: list, handler) -> Disposable:
        handlers.append(handler)

        def remove() -> None:
            try:
                handlers.remove(handler)
            except ValueError:
                pass

        return Disposable(remove)

    def register_llmcall_request_handler(self, handler: LLMCallRequestHandler, *, upstream=False) -> Disposable:
        if not callable(handler):
            raise TypeError("request handler must be callable")
        return self._registration(self._upstream_request_handlers if upstream else self._request_handlers, handler)

    def register_llmcall_response_handler(self, handler: LLMCallResponseHandler, *, upstream=False) -> Disposable:
        if not callable(handler):
            raise TypeError("response handler must be callable")
        return self._registration(self._upstream_response_handlers if upstream else self._response_handlers, handler)

    async def notify_request(
        self,
        context: LLMCallContext,
        request: LLMCallRequest,
        *, upstream=False,
    ) -> None:
        for handler in tuple(self._upstream_request_handlers if upstream else self._request_handlers):
            await notify_request_handler(handler, context, request)

    async def notify_response(
        self,
        context: LLMCallContext,
        response: LLMCallResponse,
        *, upstream=False,
    ) -> None:
        for handler in tuple(self._upstream_response_handlers if upstream else self._response_handlers):
            await notify_response_handler(handler, context, response)
