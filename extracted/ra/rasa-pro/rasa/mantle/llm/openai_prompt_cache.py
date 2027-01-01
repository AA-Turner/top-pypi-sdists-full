"""Prompt-cache key for OpenAI and Azure OpenAI routes.

The key groups related requests for the provider's prompt cache. It is sent
only when every deployment the call can reach accepts it, because an
unsupported parameter fails the request.
"""

from __future__ import annotations

import hashlib
import os
from typing import Mapping, NamedTuple, Optional

import litellm

from rasa.shared.constants import (
    API_BASE_CONFIG_KEY,
    DEPLOYMENT_CONFIG_KEY,
    LITELLM_PARAMS_KEY,
    MODEL_CONFIG_KEY,
    MODEL_LIST_KEY,
    PROVIDER_CONFIG_KEY,
)

PROMPT_CACHE_KEY = "prompt_cache_key"
_BUCKET_COUNT = 4
_DEFAULT_AGENT_ID = "default"
_AZURE_ADAPTER = "azure"
_OPENAI_ADAPTER = "openai"
_CUSTOM_LLM_PROVIDER_KEY = "custom_llm_provider"
_BASE_URL_CONFIG_KEY = "base_url"
# LiteLLM treats every Azure deployment as supporting this key, so the model
# family has to be read from the name.
_OPENAI_MODEL_PREFIXES: tuple[str, ...] = ("gpt-", "chatgpt-", "o1", "o3", "o4")
# LiteLLM sends an OpenAI route with no base of its own to these.
_OPENAI_BASE_URL_ENV_VARS: tuple[str, ...] = ("OPENAI_API_BASE", "OPENAI_BASE_URL")


class _CacheRoute(NamedTuple):
    """One deployment, as LiteLLM will address it."""

    adapter: str
    model_name: str
    has_custom_base: bool


def config_accepts_prompt_cache_key(config: object) -> bool:
    """Return whether every deployment in *config* accepts ``prompt_cache_key``.

    Both OpenAI and Azure OpenAI accept it only for an OpenAI-family model,
    one whose name starts with ``gpt-``, ``chatgpt-``, ``o1``, ``o3``, or
    ``o4``. A custom ``api_base`` or ``base_url`` on a direct OpenAI route is
    a gateway, and so is ``OPENAI_API_BASE`` or ``OPENAI_BASE_URL``, so the
    key is omitted. Azure's resource URL is required and does not disqualify
    the route. An unreadable router member excludes the whole group.
    """
    routes = _routes(config)
    return routes is not None and all(
        _accepts_prompt_cache_key(route) for route in routes
    )


def prompt_cache_key_for(agent_id: str, sender_id: str) -> str:
    """Return the provider key for one agent and sender.

    The key is ``mantle:<agent id>:<bucket>``. The bucket is the SHA-256 of
    the sender id, modulo 4, so one sender always maps to the same bucket and
    the sender id itself is never sent. A blank agent id becomes ``default``.

    OpenAI recommends a stable key for requests that share a prompt prefix,
    and about 15 requests per minute on one key before traffic overflows and
    misses the cache. Four buckets split one agent's traffic while still
    letting senders share that prefix. Before GPT-5.6 the key helps route
    those requests to the same cache. On later models it separates cache
    accounting.
    https://developers.openai.com/api/docs/guides/prompt-caching

    Args:
        agent_id: Agent id from ``agent.yml``. Blank becomes ``default``.
        sender_id: Sender for this turn. It is hashed and never placed in the key.

    Returns:
        The ``prompt_cache_key`` sent to OpenAI or Azure OpenAI.
    """
    label = agent_id.strip() or _DEFAULT_AGENT_ID
    digest = hashlib.sha256(sender_id.encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:8], "big") % _BUCKET_COUNT
    return f"mantle:{label}:{bucket}"


def _routes(config: object) -> Optional[list[_CacheRoute]]:
    """Return the deployments *config* can send to, or None when unreadable."""
    if not isinstance(config, Mapping):
        return None
    model_list = config.get(MODEL_LIST_KEY)
    if isinstance(model_list, list) and model_list:
        return _router_routes(model_list)
    route = _direct_route(config)
    if route is None:
        return None
    return [route]


def _router_routes(model_list: list[object]) -> Optional[list[_CacheRoute]]:
    """Return one route per router member, or None when a member is unusable."""
    routes: list[_CacheRoute] = []
    for entry in model_list:
        params = entry.get(LITELLM_PARAMS_KEY) if isinstance(entry, Mapping) else None
        model = params.get(MODEL_CONFIG_KEY) if isinstance(params, Mapping) else None
        if not isinstance(params, Mapping) or not isinstance(model, str) or not model:
            return None
        route = _resolved_route(
            model, _member_provider(params), _has_custom_base(params)
        )
        if route is None:
            return None
        routes.append(route)
    return routes


def _direct_route(config: Mapping[str, object]) -> Optional[_CacheRoute]:
    """Return the single deployment a non-router config names."""
    provider = config.get(PROVIDER_CONFIG_KEY)
    model = config.get(MODEL_CONFIG_KEY)
    deployment = config.get(DEPLOYMENT_CONFIG_KEY)
    name = model if isinstance(model, str) and model else deployment
    if not isinstance(provider, str) or not provider or not isinstance(name, str):
        return None
    if not name:
        return None
    return _resolved_route(name, provider, _has_custom_base(config))


def _resolved_route(
    model: str, provider: Optional[str], has_custom_base: bool
) -> Optional[_CacheRoute]:
    """Return how LiteLLM addresses *model*, or None when it cannot place it."""
    try:
        resolved_model, adapter, _, _ = litellm.get_llm_provider(
            model=model, custom_llm_provider=provider
        )
    except litellm.BadRequestError:
        return None
    return _CacheRoute(
        adapter=adapter.lower(),
        model_name=resolved_model.lower(),
        has_custom_base=has_custom_base,
    )


def _member_provider(params: Mapping[str, object]) -> Optional[str]:
    """Return the adapter a router member names, if it names one."""
    provider = params.get(_CUSTOM_LLM_PROVIDER_KEY)
    if isinstance(provider, str) and provider:
        return provider
    provider = params.get(PROVIDER_CONFIG_KEY)
    if isinstance(provider, str) and provider:
        return provider
    return None


def _has_custom_base(config: Mapping[str, object]) -> bool:
    """Return whether the route names its own endpoint."""
    return bool(config.get(API_BASE_CONFIG_KEY) or config.get(_BASE_URL_CONFIG_KEY))


def _openai_base_url_from_env() -> bool:
    """Return whether an OpenAI base URL env var is set, which LiteLLM reads."""
    return any(os.environ.get(name) for name in _OPENAI_BASE_URL_ENV_VARS)


def _is_openai_model(model_name: str) -> bool:
    """Return whether *model_name* is an OpenAI-family model id."""
    return model_name.startswith(_OPENAI_MODEL_PREFIXES)


def _accepts_prompt_cache_key(route: _CacheRoute) -> bool:
    """Return whether this one deployment accepts the key."""
    if not _is_openai_model(route.model_name):
        return False
    if route.adapter == _AZURE_ADAPTER:
        return True
    if route.adapter != _OPENAI_ADAPTER:
        return False
    return not route.has_custom_base and not _openai_base_url_from_env()
