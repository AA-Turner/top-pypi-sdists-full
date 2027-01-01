"""Domain providers the package ships: `manual`; another comes from the plugin that registers it in the `action_platform.domain_provider` entry-point group."""

from action_platform.domain_provider import DomainProvider
from action_platform.providers.domains.manual import ManualProvider

BUILTIN_DOMAIN_PROVIDERS: dict[str, type[DomainProvider]] = {
    ManualProvider.slug: ManualProvider
}

__all__ = ["BUILTIN_DOMAIN_PROVIDERS", "ManualProvider"]
