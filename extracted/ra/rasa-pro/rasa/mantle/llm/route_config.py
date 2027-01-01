"""The routes a Mantle LLM config can send a call to.

A config is either one direct route or a router whose members are each a
route. The message-order and Anthropic cache checks both read routes from here,
so an unusable config means the same thing to each of them.
"""

from __future__ import annotations

from typing import List, Mapping, NamedTuple, Optional

from rasa.shared.constants import (
    API_BASE_CONFIG_KEY,
    DEPLOYMENT_CONFIG_KEY,
    LITELLM_PARAMS_KEY,
    MODEL_CONFIG_KEY,
    MODEL_LIST_KEY,
    PROVIDER_CONFIG_KEY,
)

_CUSTOM_LLM_PROVIDER_KEY = "custom_llm_provider"
_BASE_URL_CONFIG_KEY = "base_url"


class Route(NamedTuple):
    """One route a config can send to: a direct config, or a router member.

    ``provider`` names the adapter. For a router member it is the member's
    ``custom_llm_provider`` when set, else its ``provider``.
    """

    provider: object
    model: object
    deployment: object
    has_custom_base: bool
    is_member: bool


def config_routes(config: object) -> Optional[List[Route]]:
    """Return the routes *config* can send to, or None when it cannot be read.

    One unusable router member makes the whole router unreadable, so no route
    in it counts.
    """
    if not isinstance(config, Mapping):
        return None
    model_list = config.get(MODEL_LIST_KEY)
    if isinstance(model_list, list) and model_list:
        members = _member_params(model_list)
        if members is None:
            return None
        return [
            Route(
                provider=_member_provider(member),
                model=member.get(MODEL_CONFIG_KEY),
                deployment=None,
                has_custom_base=_has_custom_base(member),
                is_member=True,
            )
            for member in members
        ]
    return [
        Route(
            provider=config.get(PROVIDER_CONFIG_KEY),
            model=config.get(MODEL_CONFIG_KEY),
            deployment=config.get(DEPLOYMENT_CONFIG_KEY),
            has_custom_base=_has_custom_base(config),
            is_member=False,
        )
    ]


def _member_params(model_list: List[object]) -> Optional[List[Mapping[str, object]]]:
    """Return each router's LiteLLM params, or None when a member is unusable.

    A member is unusable when it is not a mapping, has no ``litellm_params``
    mapping, or names no model string.
    """
    members: List[Mapping[str, object]] = []
    for entry in model_list:
        params = entry.get(LITELLM_PARAMS_KEY) if isinstance(entry, Mapping) else None
        model = params.get(MODEL_CONFIG_KEY) if isinstance(params, Mapping) else None
        if not isinstance(params, Mapping) or not isinstance(model, str):
            return None
        members.append(params)
    return members


def _member_provider(params: Mapping[str, object]) -> object:
    """Return the adapter a router member names.

    ``custom_llm_provider`` wins over ``provider``.
    """
    provider = params.get(_CUSTOM_LLM_PROVIDER_KEY)
    if isinstance(provider, str):
        return provider
    return params.get(PROVIDER_CONFIG_KEY)


def _has_custom_base(config: Mapping[str, object]) -> bool:
    """Return whether the route names its own endpoint.

    LiteLLM sends ``base_url`` to the same place as ``api_base``. Either one
    can be a gateway, so neither route counts as Anthropic's API.
    """
    return bool(config.get(API_BASE_CONFIG_KEY) or config.get(_BASE_URL_CONFIG_KEY))
