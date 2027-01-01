"""A domain provider in memory for tests: records live in a class-level dict keyed by zone, name and type, `failing` makes every write raise, and `plug_memory_provider` installs it next to the built-in `manual`."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import ClassVar
from unittest import mock

from action_platform.abc.plugin import Option
from action_platform.domain_provider import (
    DnsRecord,
    DomainProvider,
    DomainProviderError,
    Offer,
    PurchaseResult,
    Step,
)

SLUG = "memory-dns"
PRICE = 9.99


class MemoryDomainProvider(DomainProvider):
    slug = SLUG
    name = "In memory DNS"
    options: ClassVar[tuple[Option, ...]] = (
        Option("token", "API token", kind="secret", required=True),
        Option("zones", "Zones, comma separated"),
        Option("hosted", "Zones hosted but not listed, comma separated"),
    )
    records_of: ClassVar[dict[tuple[str, str, str], DnsRecord]] = {}
    purchased: ClassVar[list[str]] = []
    seen: ClassVar[list[dict[str, str]]] = []
    failing: ClassVar[bool] = False

    @classmethod
    def reset(cls) -> None:
        cls.records_of.clear()
        cls.purchased.clear()
        cls.seen.clear()
        cls.failing = False

    def _guard(self) -> None:
        self.seen.append(dict(self.settings))

        if self.failing:
            raise DomainProviderError("the provider is down")

    def check(self) -> list[Step]:
        ok = bool(self.settings.get("token"))

        return [Step("token", ok, "" if ok else "no API token")]

    def zones(self) -> list[str]:
        self._guard()

        return self._held("zones")

    def _held(self, key: str) -> list[str]:
        return [z.strip() for z in self.settings.get(key, "").split(",") if z]

    def records(self, zone: str) -> list[DnsRecord]:
        if zone not in self._held("zones") + self._held("hosted"):
            return []

        return [r for (z, _, _), r in sorted(self.records_of.items()) if z == zone]

    def set_record(
        self, zone: str, name: str, type: str, content: str, ttl: int = 300
    ) -> DnsRecord:
        self._guard()
        record = DnsRecord(zone, name, type, content, ttl)
        self.records_of[(zone, name, type)] = record

        return record

    def delete_record(self, zone: str, name: str, type: str) -> None:
        self._guard()
        self.records_of.pop((zone, name, type), None)

    def availability(self, name: str, tlds: list[str]) -> list[Offer]:
        return [Offer(f"{name}.{tld}", True, PRICE, "USD") for tld in tlds]

    def quote(self, domain: str) -> Offer:
        return Offer(domain, True, PRICE, "USD")

    def purchase(self, domain: str, confirm: bool = False) -> PurchaseResult:
        offer = self.quote(domain)

        if not confirm:
            return PurchaseResult(domain, True, offer)

        self.purchased.append(domain)

        return PurchaseResult(domain, False, offer, True, f"order-{domain}")


@contextmanager
def plug_memory_provider() -> Iterator[type[MemoryDomainProvider]]:
    MemoryDomainProvider.reset()

    with mock.patch(
        "action_platform.domain_provider.discovery.plugin_providers",
        return_value={SLUG: MemoryDomainProvider},
    ):
        yield MemoryDomainProvider

    MemoryDomainProvider.reset()
