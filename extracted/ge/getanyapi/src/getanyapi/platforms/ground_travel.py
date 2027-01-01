# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the ground_travel platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult
from .._pagination import (
    AsyncPaginator,
    Paginator,
    apaginate,
    paginate,
)

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class GroundTravelSearchInput(TypedDict, total=False):
    """Input for Train and Bus Search."""

    adults: NotRequired[int]
    """Number of adults (1-9, default 1). Prices are for the whole party. At most 9 travelers in total. Range: 1 to 9. Default: 1."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    children: NotRequired[int]
    """Number of children aged 6 to 11 (e.g. 1). Range: 0 to 8."""
    currency: NotRequired[
        Literal[
            "EUR", "USD", "GBP", "CHF", "PLN", "CZK", "SEK", "NOK", "DKK", "HUF", "RON"
        ]
    ]
    """Currency of the prices (default EUR). Default: EUR."""
    cursor: NotRequired[str]
    """The nextCursor of the previous page, to get the next one. Omit it for the first page."""
    date: Required[str]
    """Departure date in YYYY-MM-DD format (e.g. 2027-01-26), from today up to 364 days ahead."""
    destination: Required[str]
    """Arrival city by name (e.g. Prague)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Trips per page (1-100, default 100). A search has at most 50 pages, so on a busy route a very small limit does not reach every trip. Range: 1 to 100. Default: 100."""
    mode: NotRequired[Literal["train", "bus", "both"]]
    """Which trips to return: train, bus or both (default both). Default: both."""
    origin: Required[str]
    """Departure city by name (e.g. Berlin). Add the country when the name is common (e.g. Valencia, Spain)."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["nextCursor", "ticketsLeft"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `ticketsLeft`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a trip that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["departure", "arrival", "price", "duration"]]
    """Order of the trips: departure (earliest first, the default), arrival, price (cheapest first) or duration (shortest first). Default: departure."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GroundTravelSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Send as cursor to get the next page; null on the last page.",
    )
    trips: list[GroundTravelSearchTrip] = Field(
        description="Trips from origin to destination in the chosen order. Populated whenever the provider has data for the entity."
    )


class GroundTravelSearchTrip(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    arrival_country: str | None = Field(
        default=None,
        alias="arrivalCountry",
        description="ISO 3166-1 alpha-2 country code of the arrival station (e.g. CZ). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    arrival_date: str = Field(
        alias="arrivalDate",
        description="Arrival date of the trip in YYYY-MM-DD, local time at the arrival station.",
    )
    arrival_station: str = Field(
        alias="arrivalStation",
        description="Name of the arrival station or stop. Populated whenever the provider has data for the entity.",
    )
    arrival_time: str = Field(
        alias="arrivalTime",
        description="Arrival time as 24-hour HH:MM, local time at the arrival station.",
    )
    changes: int | None = Field(
        default=None,
        description="Number of changes (0 for a direct trip). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    currency: str | None = Field(
        default=None,
        description="ISO 4217 currency code of price, or null without a price. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    departure_country: str | None = Field(
        default=None,
        alias="departureCountry",
        description="ISO 3166-1 alpha-2 country code of the departure station (e.g. DE). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    departure_date: str = Field(
        alias="departureDate",
        description="Departure date of the trip in YYYY-MM-DD, local time at the departure station.",
    )
    departure_station: str = Field(
        alias="departureStation",
        description="Name of the departure station or stop. Populated whenever the provider has data for the entity.",
    )
    departure_time: str = Field(
        alias="departureTime",
        description="Departure time as 24-hour HH:MM, local time at the departure station.",
    )
    duration_minutes: int | None = Field(
        default=None,
        alias="durationMinutes",
        description="Total travel time in minutes, changes included. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    legs: list[GroundTravelSearchLeg] = Field(
        description="Parts of the trip in order, one per vehicle. Populated whenever the provider has data for the entity."
    )
    mode: Literal["train", "bus"] | str = Field(
        description="Main mode of the trip: train or bus. A trip with changes can use both; see legs."
    )
    operator: str = Field(
        description="Company running the trip (e.g. FlixBus, Eurostar). Populated whenever the provider has data for the entity."
    )
    price: float | None = Field(
        default=None,
        description="Cheapest fare for the whole party in currency, as a ticket seller charges it for this date; it can be higher than on the operator's own site. Null when the trip is listed without a fare. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    tickets_left: int | None = Field(
        default=None,
        alias="ticketsLeft",
        description="Tickets left at this price, or null when the operator does not say, which is most trips.",
    )


class GroundTravelSearchLeg(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    arrival_date: str = Field(
        alias="arrivalDate",
        description="Arrival date of the leg in YYYY-MM-DD, local time at the arrival station.",
    )
    arrival_time: str = Field(
        alias="arrivalTime",
        description="Arrival time as 24-hour HH:MM, local time at the arrival station.",
    )
    departure_date: str = Field(
        alias="departureDate",
        description="Departure date of the leg in YYYY-MM-DD, local time at the departure station.",
    )
    departure_time: str = Field(
        alias="departureTime",
        description="Departure time as 24-hour HH:MM, local time at the departure station.",
    )
    duration_minutes: int | None = Field(
        default=None,
        alias="durationMinutes",
        description="Travel time of this leg in minutes.",
    )
    line_number: str | None = Field(
        default=None,
        alias="lineNumber",
        description="Train or line number (e.g. ICE 1005), sometimes only the company's name, or null when not given.",
    )
    mode: Literal["train", "bus"] | str = Field(description="train or bus.")
    operator: str | None = Field(default=None, description="Company running this leg.")


class GroundTravelNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GroundTravelSearchInput],
    ) -> RunResult[GroundTravelSearchData]:
        """Train and Bus Search

        Search trains and buses between two European cities on a date and get each
        trip's operator, local departure and arrival time and station, duration,
        changes, legs and total price for your party, as normalized JSON. Send city
        names; no station codes are needed. Prices are what a ticket seller charges
        for that exact date, which can be higher than on the operator's own site.
        Buses and trains are covered in most of Europe, but in Germany, Great
        Britain, Sweden, Denmark and Poland only part of the day's trains is listed,
        mostly morning departures. One way only, up to 364 days ahead, without
        booking links. Shared private cars are left out. For trains in Ireland send
        mode train.

        Example:
            res = client.ground_travel.search(date="2027-01-31", destination="Prague", origin="Berlin")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ground_travel.search", dict(input), options
        )
        return parse_run_result(raw, GroundTravelSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GroundTravelSearchInput],
    ) -> Paginator[GroundTravelSearchTrip, GroundTravelSearchData]:
        """Iterate Train and Bus Search results, following pagination cursors.

        Yields validated `GroundTravelSearchTrip` items from the `trips` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "ground_travel.search",
            dict(input),
            "trips",
            item_model=GroundTravelSearchTrip,
            data_model=GroundTravelSearchData,
            bare=False,
            options=options,
        )


class AsyncGroundTravelNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GroundTravelSearchInput],
    ) -> RunResult[GroundTravelSearchData]:
        """Train and Bus Search

        Search trains and buses between two European cities on a date and get each
        trip's operator, local departure and arrival time and station, duration,
        changes, legs and total price for your party, as normalized JSON. Send city
        names; no station codes are needed. Prices are what a ticket seller charges
        for that exact date, which can be higher than on the operator's own site.
        Buses and trains are covered in most of Europe, but in Germany, Great
        Britain, Sweden, Denmark and Poland only part of the day's trains is listed,
        mostly morning departures. One way only, up to 364 days ahead, without
        booking links. Shared private cars are left out. For trains in Ireland send
        mode train.

        Example:
            res = client.ground_travel.search(date="2027-01-31", destination="Prague", origin="Berlin")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ground_travel.search", dict(input), options
        )
        return parse_run_result(raw, GroundTravelSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GroundTravelSearchInput],
    ) -> AsyncPaginator[GroundTravelSearchTrip, GroundTravelSearchData]:
        """Iterate Train and Bus Search results, following pagination cursors.

        Yields validated `GroundTravelSearchTrip` items from the `trips` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "ground_travel.search",
            dict(input),
            "trips",
            item_model=GroundTravelSearchTrip,
            data_model=GroundTravelSearchData,
            bare=False,
            options=options,
        )
