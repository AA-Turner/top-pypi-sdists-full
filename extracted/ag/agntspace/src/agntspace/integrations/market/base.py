"""Market-data provider contract. Provenance is enforced by the TYPE.

Phase 1 valued a portfolio entirely from marks a human typed. Phase 2 lets a
provider supply them — which is the moment every honesty property built in
Phase 1 becomes attackable, because a number now arrives from somewhere the
user cannot see.

So the contract is shaped to make the dishonest thing hard rather than to make
the honest thing convenient:

**A result without provenance is not `ok`.** `MarketResult.ok` requires data AND
provenance together, so a provider physically cannot return a usable number with
no account of where it came from. The storage path raises on missing provenance
— one of the few places where raising, rather than degrading, is right: a mark
with no source silently becomes indistinguishable from one the user entered.

**`as_of` comes from the PAYLOAD, never from the clock.** ECB is the case that
proves it: rates publish on business days, so a fetch on Saturday returns
*Friday's* rate. A design that stamps `fetched_at` as `as_of` reports a weekend
rate that never existed, and it looks completely normal. `Provenance` therefore
carries both, separately, and neither defaults to the other.

**Two vendor behaviours are treated as hostile by default**, because both
degrade into the same fabrication:

* *HTTP 200 with an error body* (the classic exhausted-quota response) parses to
  an empty result set, and an empty result set reads as "you own nothing". A
  provider must map that to an explicit error, never to `[]`.
* *`[]` for an unknown symbol* must become `not_found:<symbol>`, which is a
  different fact from "this series is legitimately empty".

**Falling back to the web, the vault, or the model's own knowledge for a numeric
market datum is forbidden** — not discouraged. A price the model remembers is
the purest form of the fabrication this whole subsystem exists to prevent, and
it is indistinguishable from a real one downstream.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Generic, TypeVar

__all__ = [
    "Capability",
    "Freshness",
    "MarketResult",
    "MarketDataProvider",
    "PricePoint",
    "Provenance",
    "ProviderError",
    "err",
    "not_found",
    "unsupported",
]

T = TypeVar("T")

_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


class Capability(str, Enum):
    """What a provider can answer. A CLOSED vocabulary.

    Kept deliberately coarse: a capability is a QUESTION SHAPE, not an endpoint.
    Two providers answering `DAILY_CLOSE` are interchangeable to the registry
    even if their APIs look nothing alike, which is the entire point of routing
    per capability rather than per vendor.
    """

    DAILY_CLOSE = "daily_close"
    INTRADAY_QUOTE = "intraday_quote"
    FX_RATE = "fx_rate"
    INSTRUMENT_SEARCH = "instrument_search"
    CORPORATE_ACTIONS = "corporate_actions"
    DIVIDENDS = "dividends"
    FUNDAMENTALS = "fundamentals"


class Freshness(str, Enum):
    """How current a datum is, as the PROVIDER understands it.

    `DELAYED` and `END_OF_DAY` are distinct on purpose. A 15-minute-delayed
    quote and yesterday's official close are both "not live", but only one of
    them is a defensible input to a valuation, and collapsing them would hide
    which you got.
    """

    REALTIME = "realtime"
    DELAYED = "delayed"
    END_OF_DAY = "end_of_day"
    HISTORICAL = "historical"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Provenance:
    """Where a number came from. Required for a result to count as usable.

    ``as_of`` is the date the DATUM is for; ``fetched_at`` is when we asked.
    They are separate fields with no default relationship between them, because
    every collapse of the two is a lie in the direction of freshness.
    """

    provider: str
    source: str
    as_of: str
    fetched_at: str = ""
    freshness: Freshness = Freshness.UNKNOWN
    stale_by_hours: float | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if not self.provider:
            raise ValueError("provenance requires a provider name")
        if not self.source:
            raise ValueError("provenance requires a source (the actual endpoint)")
        # A blank or clock-derived as_of is the failure this type exists to
        # prevent, so it is rejected at construction rather than at review.
        if not _ISO_DATE.match(self.as_of or ""):
            raise ValueError(
                f"provenance.as_of must be an ISO date from the PAYLOAD, got "
                f"{self.as_of!r} — never default it to the fetch time"
            )

    def describe(self) -> str:
        """The sentence a UI puts under a value and the agent says out loud."""
        bits = [f"{self.provider} for {self.as_of}"]
        if self.freshness is not Freshness.UNKNOWN:
            bits.append(self.freshness.value.replace("_", " "))
        if self.stale_by_hours is not None and self.stale_by_hours > 0:
            bits.append(f"{self.stale_by_hours:.0f}h old")
        return ", ".join(bits)


@dataclass(frozen=True, slots=True)
class PricePoint:
    """One close. Amounts are decimal STRINGS — see infra/money.py."""

    instrument: str
    price_date: str
    close: str
    currency: str
    open: str = ""
    high: str = ""
    low: str = ""
    volume: str = ""


@dataclass(frozen=True, slots=True)
class MarketResult(Generic[T]):
    """Data plus its provenance, or an error. Never data alone.

    ``ok`` requires BOTH, which is what makes an un-sourced number unusable
    rather than merely frowned upon: every consumer checks `ok`, and a provider
    that forgets provenance fails that check instead of quietly succeeding.
    """

    data: T | None = None
    provenance: Provenance | None = None
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error and self.data is not None and self.provenance is not None

    @property
    def is_not_found(self) -> bool:
        """Distinct from an empty series — see the module docstring."""
        return self.error.startswith("not_found:")

    @property
    def is_unsupported(self) -> bool:
        return self.error.startswith("unsupported:")


class ProviderError(Exception):
    """Raised only where returning an error string would lose the failure."""


def err(reason: str, detail: str = "") -> MarketResult[Any]:
    return MarketResult(error=f"{reason}: {detail}" if detail else reason)


def not_found(symbol: str) -> MarketResult[Any]:
    """An unknown symbol. NOT the same fact as an empty series."""
    return MarketResult(error=f"not_found:{symbol}")


def unsupported(capability: Capability | str) -> MarketResult[Any]:
    """An honest refusal. A thin provider says so; it never fakes a shape."""
    value = capability.value if isinstance(capability, Capability) else str(capability)
    return MarketResult(error=f"unsupported:{value}")


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class MarketDataProvider(ABC):
    """One provider. Subclasses implement only what they genuinely support.

    The base class answers every capability with `unsupported:` so a partial
    provider is a few lines, and — more importantly — so an unimplemented
    capability degrades to an explicit refusal the registry can route around,
    rather than to `None`, an empty list, or a plausible-looking zero.
    """

    name: str = "unnamed"

    #: Declared capabilities. `supports()` is honest: the registry trusts it to
    #: build the routing chain, so over-claiming here produces a provider that
    #: is asked for things it will only refuse.
    capabilities: frozenset[Capability] = field(default_factory=frozenset)  # type: ignore[assignment]

    def supports(self, capability: Capability) -> bool:
        return capability in (self.capabilities or frozenset())

    async def health(self) -> MarketResult[dict]:
        """Cheap liveness probe. Never counted against a real quota."""
        return MarketResult(
            data={"provider": self.name, "declared": sorted(c.value for c in self.capabilities)},
            provenance=Provenance(
                provider=self.name,
                source="health",
                as_of=utc_now_iso()[:10],
                fetched_at=utc_now_iso(),
                freshness=Freshness.REALTIME,
                note="liveness probe, not market data",
            ),
        )

    @abstractmethod
    async def close(self) -> None:
        """Release any client/session. Called on shutdown."""

    async def daily_close(
        self, instrument: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[PricePoint]]:
        return unsupported(Capability.DAILY_CLOSE)

    async def intraday_quote(self, instrument: str) -> MarketResult[PricePoint]:
        return unsupported(Capability.INTRADAY_QUOTE)

    async def fx_rate(
        self, base: str, quote: str, *, on: str = ""
    ) -> MarketResult[dict]:
        return unsupported(Capability.FX_RATE)

    async def instrument_search(self, query: str) -> MarketResult[list[dict]]:
        return unsupported(Capability.INSTRUMENT_SEARCH)

    async def corporate_actions(
        self, instrument: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[dict]]:
        return unsupported(Capability.CORPORATE_ACTIONS)

    async def dividends(
        self, instrument: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[dict]]:
        return unsupported(Capability.DIVIDENDS)

    async def fundamentals(self, instrument: str) -> MarketResult[dict]:
        return unsupported(Capability.FUNDAMENTALS)
