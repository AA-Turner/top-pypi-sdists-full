# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the congress platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class CongressTradesInput(TypedDict, total=False):
    """Input for Congress Stock Trades."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    endDate: NotRequired[str]
    """Latest transaction date to include, inclusive, in YYYY-MM-DD format (e.g. 2026-06-01)."""
    firstName: NotRequired[str]
    """Filter by the congressional member's first name, case-insensitive partial match (e.g. Nancy)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    lastName: NotRequired[str]
    """Filter by the congressional member's last name, case-insensitive partial match (e.g. Pelosi)."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-25, default 25). You are billed per result returned, so a lower limit costs less. Range: 1 to 25."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    startDate: NotRequired[str]
    """Earliest transaction date to include, inclusive, in YYYY-MM-DD format (e.g. 2026-01-01)."""
    ticker: NotRequired[str]
    """Filter to transactions involving this stock ticker symbol (e.g. NVDA)."""


class CongressTradesData(BaseModel):
    items: list[CongressTradesItem] = Field(
        description="Disclosure records: member name and chamber, stock ticker, transaction type, amount range, and transaction/report dates. Populated whenever the provider has data for the entity."
    )


class CongressTradesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    amount_range: str | None = Field(
        default=None,
        alias="amountRange",
        description="Disclosed dollar amount range for the transaction.",
    )
    asset_name: str | None = Field(
        default=None,
        alias="assetName",
        description="Full name of the traded asset. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    asset_type: str | None = Field(
        default=None,
        alias="assetType",
        description="House disclosure asset class code, e.g. ST for stock or OP for option.",
    )
    chamber: str | None = Field(
        default=None, description="Congressional chamber, e.g. House or Senate."
    )
    first_name: str | None = Field(
        default=None,
        alias="firstName",
        description="Member's first name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Stable disclosure record identifier. Populated whenever the provider has data for the entity."
    )
    last_name: str | None = Field(
        default=None,
        alias="lastName",
        description="Member's last name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    owner: str | None = Field(
        default=None,
        description="Trade owner code, e.g. SP (spouse), JT (joint), DC (dependent child).",
    )
    reported_utc: float | None = Field(
        default=None,
        alias="reportedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Date the transaction was reported/disclosed.",
    )
    state_district: str | None = Field(
        default=None,
        alias="stateDistrict",
        description="Member's state and district, e.g. PA11.",
    )
    symbol: str = Field(
        description="Stock ticker symbol of the traded asset. Populated whenever the provider has data for the entity."
    )
    traded_utc: float | None = Field(
        default=None,
        alias="tradedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Date the transaction occurred.",
    )
    transaction_type: str | None = Field(
        default=None,
        alias="transactionType",
        description="Transaction type code, e.g. P (purchase), S (sale).",
    )
    year: int | None = Field(
        default=None, description="Calendar year of the disclosure filing."
    )


class CongressNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def trades(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[CongressTradesInput],
    ) -> RunResult[CongressTradesData]:
        """Congress Stock Trades

        Get US Congress members' financial disclosures and stock trades (member,
        ticker, transaction type, amount range, and dates), filterable by member,
        ticker, or date range. Results come newest filing first (by reportedUtc, not
        tradedUtc), so a recent filing can list trades made years earlier.

        Example:
            res = client.congress.trades(limit=5)
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "congress.trades", dict(input), options
        )
        return parse_run_result(raw, CongressTradesData)


class AsyncCongressNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def trades(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[CongressTradesInput],
    ) -> RunResult[CongressTradesData]:
        """Congress Stock Trades

        Get US Congress members' financial disclosures and stock trades (member,
        ticker, transaction type, amount range, and dates), filterable by member,
        ticker, or date range. Results come newest filing first (by reportedUtc, not
        tradedUtc), so a recent filing can list trades made years earlier.

        Example:
            res = client.congress.trades(limit=5)
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "congress.trades", dict(input), options
        )
        return parse_run_result(raw, CongressTradesData)
