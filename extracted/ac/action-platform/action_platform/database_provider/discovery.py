"""The database providers installed plugins provide, by slug."""

from __future__ import annotations

from action_platform.core import module
from action_platform.database_provider.provider import (
    DatabaseProvider,
    DatabaseProviderError,
)

GROUP = "action_platform.database_provider"


def providers() -> dict[str, type[DatabaseProvider]]:
    """Every provider plugins register that really is a `DatabaseProvider`."""
    return {
        slug: cls
        for slug, cls in module.load_providers(GROUP).items()
        if isinstance(cls, type) and issubclass(cls, DatabaseProvider)
    }


def provider_class(slug: str) -> type[DatabaseProvider]:
    found = providers()

    if slug not in found:
        names = ", ".join(sorted(found)) or "none"

        raise DatabaseProviderError(
            f"no database provider {slug!r} is installed (installed: {names})"
        )

    return found[slug]


def packages() -> dict[str, str]:
    """The distribution that ships each provider, by slug."""
    return module.provider_packages(GROUP)
