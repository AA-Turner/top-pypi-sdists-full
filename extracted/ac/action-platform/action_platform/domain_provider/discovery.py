"""The domain providers the package ships and those installed plugins provide, by slug."""

from __future__ import annotations

from collections.abc import Mapping
from inspect import Parameter, signature

from action_platform.core import module, wiring
from action_platform.domain_provider.provider import (
    DomainProvider,
    DomainProviderError,
    Identity,
)

GROUP = "action_platform.domain_provider"
PACKAGE = "action-platform"


def builtin_providers() -> dict[str, type]:
    """The providers the composition root registered as built in."""
    return dict(wiring.builder("domain_providers")())


def plugin_providers() -> dict[str, type]:
    """The providers installed plugins register in the entry-point group."""
    return module.load_providers(GROUP)


def providers() -> dict[str, type[DomainProvider]]:
    """Every provider that really is a `DomainProvider`: the built-in ones, then those plugins register under a slug not taken."""
    found = {**plugin_providers(), **builtin_providers()}

    return {
        slug: cls
        for slug, cls in found.items()
        if isinstance(cls, type) and issubclass(cls, DomainProvider)
    }


def provider_class(slug: str) -> type[DomainProvider]:
    found = providers()

    if slug not in found:
        names = ", ".join(sorted(found)) or "none"

        raise DomainProviderError(
            f"no domain provider {slug!r} is installed (installed: {names})"
        )

    return found[slug]


def takes_identity(cls: type[DomainProvider]) -> bool:
    """Whether `cls` is built with the platform's identity: one written before the contract had it takes the settings alone."""
    parameters = signature(cls).parameters

    return "identity" in parameters or any(
        p.kind is Parameter.VAR_KEYWORD for p in parameters.values()
    )


def open_provider(
    slug: str, settings: Mapping[str, str], identity: Identity | None = None
) -> DomainProvider:
    """The provider `slug` over `settings`, with `identity` when its class takes one."""
    cls = provider_class(slug)

    if takes_identity(cls):
        return cls(settings, identity=identity)

    return cls(settings)


def packages() -> dict[str, str]:
    """The distribution that ships each provider, by slug."""
    return {
        **module.provider_packages(GROUP),
        **dict.fromkeys(builtin_providers(), PACKAGE),
    }
