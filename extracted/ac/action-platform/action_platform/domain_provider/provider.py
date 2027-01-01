"""DomainProvider: the account that holds an organization's DNS zones and sells domains. The core knows no provider: the package ships `manual`, which writes nothing, and a plugin ships another under the `action_platform.domain_provider` entry-point group."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import ClassVar, Literal

from action_platform.abc.plugin import Option
from action_platform.core.exception import ActionPlatformError

RecordType = Literal["A", "AAAA", "CNAME", "TXT"]
Identity = Callable[[str], str]


class DomainProviderError(ActionPlatformError):
    """The provider refused or could not be reached; the message never carries a key."""


@dataclass(frozen=True)
class Step:
    """One step of a connection check and whether it passed."""

    name: str
    ok: bool
    detail: str = ""


@dataclass(frozen=True)
class DnsRecord:
    """A record of `zone`: `name` relative to the zone, `@` for the apex."""

    zone: str
    name: str
    type: str
    content: str
    ttl: int = 300


@dataclass(frozen=True)
class Offer:
    """Whether `domain` can be bought and for how much, in `currency` per `period_years`."""

    domain: str
    available: bool
    price: float | None = None
    currency: str = ""
    period_years: int = 1


@dataclass(frozen=True)
class PurchaseResult:
    """`dry_run` is true unless the purchase was confirmed; `order` names what the provider created."""

    domain: str
    dry_run: bool
    offer: Offer
    purchased: bool = False
    order: str = ""
    detail: str = ""


class DomainProvider(ABC):
    """Built from the organization's connection options. `options` is the connect form the platform draws; an option of kind `secret` is sealed at rest and never answered back. `identity(audience)` mints the platform's OIDC token for the organization's domains, None where nothing signs."""

    slug: str
    name: str = ""
    options: ClassVar[tuple[Option, ...]] = ()
    writes_dns: ClassVar[bool] = True

    def __init__(
        self, settings: Mapping[str, str], identity: Identity | None = None
    ) -> None:
        self.settings = dict(settings)
        self.identity = identity

    @abstractmethod
    def check(self) -> list[Step]:
        """Each step of asking the provider whether the settings work."""

    @abstractmethod
    def zones(self) -> list[str]:
        """The DNS zones the account holds, such as `example.com`."""

    @abstractmethod
    def records(self, zone: str) -> list[DnsRecord]:
        """Every record of `zone`."""

    @abstractmethod
    def set_record(
        self, zone: str, name: str, type: str, content: str, ttl: int = 300
    ) -> DnsRecord:
        """Create the record `name` of `type` in `zone`, or replace the one there."""

    @abstractmethod
    def delete_record(self, zone: str, name: str, type: str) -> None:
        """Remove the record `name` of `type` from `zone`; nothing there is not an error."""

    @abstractmethod
    def availability(self, name: str, tlds: list[str]) -> list[Offer]:
        """Whether `name` under each of `tlds` can be bought, and the price."""

    @abstractmethod
    def quote(self, domain: str) -> Offer:
        """The price of buying `domain`."""

    @abstractmethod
    def purchase(self, domain: str, confirm: bool = False) -> PurchaseResult:
        """Buy `domain`; without `confirm` only the quote, nothing is bought."""
