"""Route detection for the Mantle LLM client's message-order rules.

Some routes reject a request that ends on assistant text: Anthropic-format
routes (Claude, direct or hosted) and Mistral. This module decides which
configured routes have that rule, so the client can fold the trailing assistant
text before the call. ``trailing_assistant_fold`` does the rewrite.
"""

from __future__ import annotations

from rasa.mantle.llm.route_config import Route, config_routes

# Substrings that mark a route which rejects a request ending on assistant text.
# Anthropic-format routes check the last role once system messages are lifted out.
# Mistral rejects such a request with ``invalid_request_message_order``, direct or
# through Bedrock. Add a marker when another provider fails the same way.
_TRAILING_ASSISTANT_REJECTING_MARKERS: tuple[str, ...] = (
    "anthropic",
    "claude",
    "mistral",
)


def config_rejects_trailing_assistant(config: object) -> bool:
    """Return whether *config* can send the call to a route needing a user tail.

    Such a route rejects a request that ends on assistant text. Those are
    Anthropic-format routes and Mistral, direct or hosted. A router
    counts when any member is such a route, because one list is sent whichever
    member is selected. A direct config for another provider is unchanged. An
    unusable router list counts as no route.
    """
    routes = config_routes(config)
    return routes is not None and any(
        _route_rejects_trailing_assistant(route) for route in routes
    )


def _text_marks_rejecting_route(value: object) -> bool:
    """Return whether *value* names a route in the rejecting-route markers."""
    if not isinstance(value, str):
        return False
    lowered = value.lower()
    return any(marker in lowered for marker in _TRAILING_ASSISTANT_REJECTING_MARKERS)


def _route_rejects_trailing_assistant(route: Route) -> bool:
    """Return whether *route* sends to an API that rejects a trailing assistant.

    A route is named by its provider or model, and a direct config also by its
    deployment. Mistral family names such as ``magistral`` or ``codestral``
    do not contain ``mistral``, so a bare one is caught by its provider.
    """
    return any(
        _text_marks_rejecting_route(value)
        for value in (route.provider, route.model, route.deployment)
    )
