"""The `manual` domain provider: the organization keeps its DNS by hand, so the platform reads and writes nothing."""

from __future__ import annotations

from action_platform.domain_provider import (
    DnsRecord,
    DomainProvider,
    DomainProviderError,
    Offer,
    PurchaseResult,
    Step,
)

REFUSED = "the manual provider keeps no DNS and sells no domain"


class ManualProvider(DomainProvider):
    slug = "manual"
    name = "Manual"
    writes_dns = False

    def check(self) -> list[Step]:
        return [Step("manual", True, "DNS is kept by hand")]

    def zones(self) -> list[str]:
        return []

    def records(self, zone: str) -> list[DnsRecord]:
        return []

    def set_record(
        self, zone: str, name: str, type: str, content: str, ttl: int = 300
    ) -> DnsRecord:
        raise DomainProviderError(REFUSED)

    def delete_record(self, zone: str, name: str, type: str) -> None:
        raise DomainProviderError(REFUSED)

    def availability(self, name: str, tlds: list[str]) -> list[Offer]:
        raise DomainProviderError(REFUSED)

    def quote(self, domain: str) -> Offer:
        raise DomainProviderError(REFUSED)

    def purchase(self, domain: str, confirm: bool = False) -> PurchaseResult:
        raise DomainProviderError(REFUSED)
