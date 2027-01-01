"""Data models shared by protocol conversion and LLM-call hooks.

Protocol codecs and hook consumers must import their request, response, and
correlation types from this module instead of defining parallel contracts.
"""

from dataclasses import dataclass, field
from typing import Any, Mapping, TypeAlias, Union

from openai.types.chat import (
    ChatCompletion,
    ChatCompletionChunk,
    CompletionCreateParams,
)

from model_proxy.types.protocol import LLMCallProtocol


RETRY_OF_HEADER = "x-model-proxy-retry-of"


OpenAIChatCompletionsRequest: TypeAlias = CompletionCreateParams
OpenAIChatCompletionsResponse: TypeAlias = Union[
    ChatCompletion,
    ChatCompletionChunk,
]
LLMCallRequest: TypeAlias = Mapping[str, Any]
LLMCallResponse: TypeAlias = Union[ChatCompletion, ChatCompletionChunk, dict[str, Any]]


@dataclass(frozen=True)
class LLMCallRequestPreparation:
    """The sole Harness request-editing result, before validation and step allocation."""

    request: LLMCallRequest
    count_step: bool = True
    headers: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class LLMCallContext:
    """Immutable correlation context for one LLM call through Model Proxy.

    Model Proxy creates this context for every admitted model request and passes
    the same correlation facts to the request hook and all subsequent response
    hooks. The context describes identity, ownership, and transport shape only.
    Model inputs such as ``messages`` and ``tools`` belong to the hook request
    argument and are not stored here.

    Attributes:
        session_id:
            Public Session identity bound to Model Proxy. It comes from
            ``ModelProxyConfig.session_id`` and is established by Create
            Session. It is not the native Agent ``resume_session_id`` owned by
            a Harness. All Turns and LLM calls handled by one Model Proxy
            instance share this value.
        turn_id:
            Public identity of the current business Turn. The Submit Turn
            service supplies it to ``ModelProxy.open_scope(turn_id)``. Every
            LLM call admitted to that Turn scope shares this value, which links
            model calls to the final Turn result.
        scope_id:
            Internal identity randomly generated for one ``TurnRequestScope``.
            It identifies a specific scope lifetime for admission closure,
            cancellation, draining, snapshots, and release. It also prevents a
            stale control operation from affecting a later scope. This is not a
            public business identity.
        request_id:
            Internal unique identity generated for every admitted LLM HTTP
            request. It correlates the request, its ordinary response or
            streaming chunks, and the final ``RequestReport``. An Agent retry
            receives a new ``request_id``. This value is distinct from the Agent
            Server API ``X-Request-ID`` and any request ID returned by the
            upstream model service.
        step:
            One-based training admission sequence within the owning Turn scope,
            or zero for an auxiliary request. With Harness preparation, the
            request is registered before its body is read; step is then None
            until synchronous classification and atomic training allocation.
            Without preparation, admission, allocation, and registration occur
            together. An admitted training request consumes its step even if
            parsing or upstream execution fails; a rejected request receives
            no step. This is not a streaming chunk sequence number.
        protocol:
            Protocol of the selected capture boundary. Default generation hooks
            receive an ``LLMCallProtocol`` member, such as
            ``OPENAI_CHAT_COMPLETIONS``, ``ANTHROPIC_MESSAGES`` or
            ``OPENAI_RESPONSES``. With upstream=True, payloads use the effective
            upstream protocol and attempt identifies the physical model attempt.
        upstream_protocol:
            Protocol selected by the bound provider URL.
        streaming:
            Whether the LLM call requested a streaming response. When ``False``, the
            response hook receives one complete response. When ``True``, it may
            receive multiple parsed inbound-protocol response events.
        request_headers:
            Lowercase-keyed snapshot of safely filtered inbound Agent headers.
            It contains only non-authentication, non-hop-by-hop headers that
            Model Proxy explicitly allows hooks to observe. Their values are
            opaque to Model Proxy. The current allowlist contains Claude Code
            session, agent, and parent-agent identities, and the scoped client
            retry reference. Hooks and stores must treat this mapping as read-only.
    """

    session_id: str
    turn_id: str
    scope_id: str
    request_id: str
    step: int | None
    protocol: LLMCallProtocol
    streaming: bool
    upstream_protocol: str = "chat_completions"
    request_headers: Mapping[str, str] = field(default_factory=dict)
    # Zero identifies the client-side call; positive values identify upstream attempts.
    attempt: int = 0
    # Internal audit only; never added to upstream model input or SFT messages.
    input_transform: Mapping[str, Any] | None = None
    # The immediately preceding scoped request had already suffered an SSE interruption at admission.
    preceding_interrupted_request_id: str | None = None
