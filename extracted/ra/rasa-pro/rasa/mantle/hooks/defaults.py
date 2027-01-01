"""Shipped default hooks for every insertion point.

Defaults are registered in a separate layer of the registry. Identity pass-through
modifiers ship for every modify point; observers are no-ops. Builder hooks at a
point replace the shipped hook for that point.

Future engine features may add behaviour on the shipped ``modify_outgoing_message``
default without requiring a project ``hooks.py``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from rasa.mantle.hooks.decorators import (
    modify_incoming_message,
    modify_knowledge_query,
    modify_knowledge_results,
    modify_model_request,
    modify_model_response,
    modify_outgoing_message,
    modify_tool_call,
    modify_tool_result,
    on_incoming_message,
    on_knowledge_query,
    on_knowledge_results,
    on_model_request,
    on_model_response,
    on_outgoing_message,
    on_tool_call,
    on_tool_result,
    on_turn_finished,
    on_turn_started,
)
from rasa.mantle.hooks.payloads import (
    IncomingMessagePayload,
    KnowledgeQueryPayload,
    KnowledgeResultsPayload,
    ModelRequestPayload,
    ModelResponsePayload,
    OutgoingMessagePayload,
    ToolCallPayload,
    ToolResultPayload,
    TurnFinishedPayload,
    TurnStartedPayload,
)
from rasa.mantle.hooks.registry import HookRegistry

DefaultHook = Callable[..., Awaitable[Any]]


@on_turn_started()
async def builtin_on_turn_started(payload: TurnStartedPayload) -> None:
    """Shipped default: no-op."""


@on_turn_finished()
async def builtin_on_turn_finished(payload: TurnFinishedPayload) -> None:
    """Shipped default: no-op."""


@on_incoming_message()
async def builtin_on_incoming_message(payload: IncomingMessagePayload) -> None:
    """Shipped default: no-op."""


@modify_incoming_message()
async def builtin_modify_incoming_message(
    payload: IncomingMessagePayload,
) -> IncomingMessagePayload:
    """Shipped default: returns the message unchanged."""
    return payload


@on_model_request()
async def builtin_on_model_request(payload: ModelRequestPayload) -> None:
    """Shipped default: no-op."""


@modify_model_request()
async def builtin_modify_model_request(
    payload: ModelRequestPayload,
) -> ModelRequestPayload:
    """Shipped default: returns the request unchanged."""
    return payload


@on_model_response()
async def builtin_on_model_response(payload: ModelResponsePayload) -> None:
    """Shipped default: no-op."""


@modify_model_response()
async def builtin_modify_model_response(
    payload: ModelResponsePayload,
) -> ModelResponsePayload:
    """Shipped default: returns the response unchanged."""
    return payload


@on_tool_call()
async def builtin_on_tool_call(payload: ToolCallPayload) -> None:
    """Shipped default: no-op."""


@modify_tool_call()
async def builtin_modify_tool_call(payload: ToolCallPayload) -> ToolCallPayload:
    """Shipped default: returns the tool call unchanged."""
    return payload


@on_tool_result()
async def builtin_on_tool_result(payload: ToolResultPayload) -> None:
    """Shipped default: no-op."""


@modify_tool_result()
async def builtin_modify_tool_result(payload: ToolResultPayload) -> ToolResultPayload:
    """Shipped default: returns the tool result unchanged."""
    return payload


@on_knowledge_query()
async def builtin_on_knowledge_query(payload: KnowledgeQueryPayload) -> None:
    """Shipped default: no-op."""


@modify_knowledge_query()
async def builtin_modify_knowledge_query(
    payload: KnowledgeQueryPayload,
) -> KnowledgeQueryPayload:
    """Shipped default: returns the query unchanged."""
    return payload


@on_knowledge_results()
async def builtin_on_knowledge_results(payload: KnowledgeResultsPayload) -> None:
    """Shipped default: no-op."""


@modify_knowledge_results()
async def builtin_modify_knowledge_results(
    payload: KnowledgeResultsPayload,
) -> KnowledgeResultsPayload:
    """Shipped default: returns the results unchanged."""
    return payload


@on_outgoing_message()
async def builtin_on_outgoing_message(payload: OutgoingMessagePayload) -> None:
    """Shipped default: no-op."""


@modify_outgoing_message()
async def builtin_modify_outgoing_message(
    payload: OutgoingMessagePayload,
) -> OutgoingMessagePayload:
    """Shipped default: returns the text unchanged."""
    return payload


DEFAULT_HOOKS: tuple[DefaultHook, ...] = (
    builtin_on_turn_started,
    builtin_on_turn_finished,
    builtin_on_incoming_message,
    builtin_modify_incoming_message,
    builtin_on_model_request,
    builtin_modify_model_request,
    builtin_on_model_response,
    builtin_modify_model_response,
    builtin_on_tool_call,
    builtin_modify_tool_call,
    builtin_on_tool_result,
    builtin_modify_tool_result,
    builtin_on_knowledge_query,
    builtin_modify_knowledge_query,
    builtin_on_knowledge_results,
    builtin_modify_knowledge_results,
    builtin_on_outgoing_message,
    builtin_modify_outgoing_message,
)


def register_default_hooks(registry: HookRegistry) -> None:
    """Add every shipped default to the default layer of *registry*."""
    for func in DEFAULT_HOOKS:
        registry.register_default(func)
