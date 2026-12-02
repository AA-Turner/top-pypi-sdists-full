"""Opt-in boundary for subscription-backed agent runtimes.

The execution store and its history stay available when the feature is off.
Only new vendor-runtime work is disabled; native API/local chat paths do not
depend on this module and therefore retain their existing behavior.
"""

from __future__ import annotations


def subscription_agents_enabled(settings: object | None) -> bool:
    """Return the explicit runtime opt-in, preserving lightweight test doubles.

    Real ``Settings`` instances always define the field and default it off.
    Older embedding/test callers that provide a partial settings object keep
    their historical behavior until they adopt the explicit setting.
    """
    if settings is None:
        return True
    return bool(getattr(settings, "subscription_agents_enabled", True))


def subscription_backend_enabled(settings: object | None, backend: str) -> bool:
    if not subscription_agents_enabled(settings):
        return False
    if not hasattr(settings, "subscription_agent_backends"):
        return True
    configured = settings.subscription_agent_backends
    enabled = {
        str(value).strip().lower()
        for value in configured
        if str(value).strip()
    }
    return backend.strip().lower() in enabled
