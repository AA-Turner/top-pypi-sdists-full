"""Services the platform itself runs for an app: no template, only `<name> = "platform"` under [services] in its configuration."""

from __future__ import annotations

from action_platform.core.exception import TemplateError

PROVIDER = "platform"
SERVICES = {
    "secrets": "Secrets kept by the platform, read at runtime through it",
    "domains": "Hostnames the app answers on, per scope, kept by the platform",
}


def is_platform_service(name: str) -> bool:
    return name in SERVICES


def platform_provider(name: str, provider: str | None = None) -> str:
    """The provider of a service the platform runs; one given must be `platform`."""
    if provider not in (None, PROVIDER):
        raise TemplateError(
            f"service {name} has no provider {provider!r} (available: {PROVIDER})"
        )

    return PROVIDER
