"""Anthropic prompt-cache policy for the Mantle LLM client.

Only Claude routes take Anthropic cache markers. This module decides which
configured routes take the system-prompt mark and which take the request-level
automatic cache field, and builds the mark.
"""

from __future__ import annotations

import os
from typing import Dict, List, NamedTuple, Optional, cast

import litellm

from rasa.mantle.llm.route_config import Route, config_routes
from rasa.mantle.prompts.messages import KEY_CONTENT, KEY_ROLE, LlmMessage
from rasa.shared.constants import ROLE_SYSTEM

_ANTHROPIC_PROVIDER = "anthropic"
_CLAUDE_HOSTED_ADAPTERS: tuple[str, ...] = ("bedrock", "vertex_ai", "azure_ai")
CACHE_CONTROL_KEY = "cache_control"
_TEXT_BLOCK_TYPE = "text"
# LiteLLM sends a route with no base of its own to these, so either one is a gateway.
_ANTHROPIC_BASE_URL_ENV_VARS: tuple[str, ...] = (
    "ANTHROPIC_API_BASE",
    "ANTHROPIC_BASE_URL",
)


class _ResolvedRoute(NamedTuple):
    """A route as LiteLLM will send it.

    ``adapter`` and ``model`` come from ``litellm.get_llm_provider``. ``named``
    is whether the config names the adapter, by ``provider`` or a model prefix.
    ``prefixed`` is whether the model string carries a prefix.
    """

    adapter: str
    model: str
    named: bool
    prefixed: bool
    has_custom_base: bool
    is_member: bool


def config_accepts_system_cache_mark(config: object) -> bool:
    """Return whether every route can take a cache mark on the system prompt.

    The mark is an Anthropic content block. Anthropic's API takes it for a
    Claude model at its own endpoint, and Bedrock, Vertex or Azure AI Foundry
    take it for a Claude model at any endpoint. A gateway stays unmarked even
    when its model id names Claude, because an OpenAI-format host can reject
    the block.
    """
    resolved = _resolved_routes(config)
    return resolved is not None and all(
        route is not None and _takes_system_mark(route) for route in resolved
    )


def config_routes_only_to_direct_anthropic(config: object) -> bool:
    """Return whether every route calls Anthropic's API directly.

    Only that API takes the request-level cache field. Bedrock and other hosts
    of Claude reject it, and a custom ``api_base`` or ``base_url`` may be a
    gateway that does too, so any route with either one does not count.
    """
    resolved = _resolved_routes(config)
    return resolved is not None and all(
        route is not None and _takes_automatic_cache(route) for route in resolved
    )


def ephemeral_cache_control() -> Dict[str, str]:
    """Return a fresh ``cache_control`` value for the default 5-minute cache."""
    return {"type": "ephemeral"}


def mark_first_system_message(messages: List[LlmMessage]) -> List[LlmMessage]:
    """Mark the whole first system message so a Claude route can cache it.

    The mark covers that message as one block, including the sections that
    change within a turn: the current turn, the acknowledgement, the active
    skill or routing catalogue, and a pending confirmation. A change in any
    of them misses the cached prefix. Later messages, including trailing
    notes, stay unmarked. The input list is not modified.

    A first system message with empty, missing or block-list content is left
    as it is, and no later system message is marked in its place: the mark must
    sit on the leading prompt or it would cache the wrong prefix.
    """
    for index, message in enumerate(messages):
        if message.get(KEY_ROLE) != ROLE_SYSTEM:
            continue
        content = message.get(KEY_CONTENT)
        if not isinstance(content, str) or not content:
            return messages
        marked = dict(message)
        marked[KEY_CONTENT] = [
            {
                "type": _TEXT_BLOCK_TYPE,
                "text": content,
                CACHE_CONTROL_KEY: ephemeral_cache_control(),
            }
        ]
        return [
            *messages[:index],
            cast(LlmMessage, marked),
            *messages[index + 1 :],
        ]
    return messages


def _anthropic_base_url_from_env() -> bool:
    """Return whether an Anthropic base URL env var is set, which LiteLLM reads."""
    return any(os.environ.get(name) for name in _ANTHROPIC_BASE_URL_ENV_VARS)


def _split_provider_prefix(model: str) -> Optional[tuple[str, str]]:
    """Return the ``prefix`` and remainder of a ``prefix/remainder`` model id."""
    prefix, separator, remainder = model.partition("/")
    if not separator or not prefix or not remainder:
        return None
    return prefix, remainder


def _names_claude_model(value: object) -> bool:
    """Return whether *value* is a model string that names a Claude model."""
    return isinstance(value, str) and "claude" in value.lower()


def _resolved_routes(config: object) -> Optional[List[Optional[_ResolvedRoute]]]:
    """Return how LiteLLM will send each route, or None for an unreadable config."""
    routes = config_routes(config)
    if routes is None:
        return None
    return [_resolve_route(route) for route in routes]


def _resolve_route(route: Route) -> Optional[_ResolvedRoute]:
    """Return how LiteLLM will send *route*, or None when it cannot place the model.

    LiteLLM raises for a model it cannot place, and such a route counts as no
    route for the cache checks, so it stays unmarked.
    """
    if not isinstance(route.model, str) or not route.model:
        return None
    provider = (
        route.provider if isinstance(route.provider, str) and route.provider else None
    )
    prefixed = _split_provider_prefix(route.model) is not None
    try:
        model, adapter, _, _ = litellm.get_llm_provider(
            model=route.model, custom_llm_provider=provider
        )
    except litellm.BadRequestError:
        return None
    return _ResolvedRoute(
        adapter=adapter.lower(),
        model=model,
        named=provider is not None or prefixed,
        prefixed=prefixed,
        has_custom_base=route.has_custom_base or _anthropic_base_url_from_env(),
        is_member=route.is_member,
    )


def _takes_system_mark(route: _ResolvedRoute) -> bool:
    """Return whether this route's adapter accepts the system-prompt mark.

    A route whose config names no adapter stays unmarked, even when LiteLLM
    would place its model on Anthropic's API. Anthropic's API takes the mark
    only for a Claude model at its own endpoint, while Bedrock, Vertex and
    Azure AI Foundry take it for a Claude model at any endpoint.
    """
    if not route.named or not _names_claude_model(route.model):
        return False
    if route.adapter == _ANTHROPIC_PROVIDER:
        return not route.has_custom_base
    return route.adapter in _CLAUDE_HOSTED_ADAPTERS


def _takes_automatic_cache(route: _ResolvedRoute) -> bool:
    """Return whether this route calls Anthropic's API directly with a Claude model.

    A router member must name Anthropic in its model string, so a member with
    only ``provider: anthropic`` and a bare model does not take automatic
    caching, even though it is marked.
    """
    if (
        route.adapter != _ANTHROPIC_PROVIDER
        or route.has_custom_base
        or not _names_claude_model(route.model)
    ):
        return False
    return route.prefixed if route.is_member else route.named
