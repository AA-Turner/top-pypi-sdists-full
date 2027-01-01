"""Domain providers: the interface a plugin implements to keep DNS records and sell domains, and how the core finds the installed ones."""

from action_platform.domain_provider.discovery import (
    GROUP,
    open_provider,
    packages,
    provider_class,
    providers,
)
from action_platform.domain_provider.provider import (
    DnsRecord,
    DomainProvider,
    DomainProviderError,
    Identity,
    Offer,
    PurchaseResult,
    RecordType,
    Step,
)

__all__ = [
    "GROUP",
    "DnsRecord",
    "DomainProvider",
    "DomainProviderError",
    "Identity",
    "Offer",
    "PurchaseResult",
    "RecordType",
    "Step",
    "open_provider",
    "packages",
    "provider_class",
    "providers",
]
