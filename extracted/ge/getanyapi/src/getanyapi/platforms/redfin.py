# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the redfin platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class RedfinPropertyInput(TypedDict, total=False):
    """Input for Redfin Property."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Redfin home details URL (e.g. https://www.redfin.com/TN/Memphis/3764-Elvis-Presley-Blvd-38116/home/163311947)."""


class RedfinSearchInput(TypedDict, total=False):
    """Input for Redfin Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-25, default 25). Range: 1 to 25."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "agentName",
                "countryCode",
                "daysOnMarket",
                "description",
                "garageSpaces",
                "hoaFee",
                "parkingSpaces",
                "pricePerSqft",
                "soldUtc",
                "stories",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `description`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a listing that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Redfin search results URL for a city, ZIP or map area (e.g. https://www.redfin.com/city/30772/CA/San-Francisco)."""


class RedfinPropertyData(BaseModel):
    items: list[RedfinPropertyItem] = Field(
        description="The matched home record (single element for a property lookup). Populated whenever the provider has data for the entity."
    )


class RedfinPropertyItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address_line: str | None = Field(
        default=None,
        alias="addressLine",
        description="Street address line of the home.",
    )
    agent_name: str | None = Field(
        default=None, alias="agentName", description="Name of the listing agent."
    )
    baths: float | None = Field(
        default=None, description="Number of bathrooms (fractional for half baths)."
    )
    beds: float | None = Field(default=None, description="Number of bedrooms.")
    city: str | None = Field(default=None, description="City the home is in.")
    country: str | None = Field(
        default=None, description="ISO country code the home is in."
    )
    county: str | None = Field(default=None, description="County the home is in.")
    description: str | None = Field(
        default=None, description="Listing remarks written by the agent."
    )
    home_type: str | None = Field(
        default=None,
        alias="homeType",
        description="Redfin property type label (e.g. Single Family Residential, Condo/Co-op, Townhouse).",
    )
    image: str | None = Field(default=None, description="Primary listing photo URL.")
    images: list[RedfinPropertyImage] | None = Field(
        default=None, description="Listing photos."
    )
    latitude: float | None = Field(
        default=None, description="Latitude of the home in decimal degrees."
    )
    listing_id: str | None = Field(
        default=None,
        alias="listingId",
        description="Redfin listing id of the home's current or most recent listing.",
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the home in decimal degrees."
    )
    lot_size: float | None = Field(
        default=None, alias="lotSize", description="Lot size in square feet."
    )
    mls_id: str | None = Field(
        default=None, alias="mlsId", description="MLS number of the listing."
    )
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="Postal (ZIP) code of the home."
    )
    price: float | None = Field(
        default=None,
        description="List price, or the last sale price for a sold home, in US dollars.",
    )
    price_per_sqft: float | None = Field(
        default=None,
        alias="pricePerSqft",
        description="Price per square foot in US dollars.",
    )
    property_id: str = Field(
        alias="propertyId",
        description="Redfin property id, the stable identifier for the home. Populated whenever the provider has data for the entity.",
    )
    sold_utc: float | None = Field(
        default=None,
        alias="soldUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    sqft: float | None = Field(
        default=None, description="Interior living area in square feet."
    )
    state: str | None = Field(
        default=None, description="Two-letter state code the home is in."
    )
    stories: float | None = Field(
        default=None, description="Number of storeys in the home."
    )
    title: str | None = Field(
        default=None, description="Street address line used as the home's title."
    )
    url: str = Field(
        description="Canonical Redfin home details page URL. Populated whenever the provider has data for the entity."
    )
    year_built: float | None = Field(
        default=None, alias="yearBuilt", description="Year the home was built."
    )


class RedfinPropertyImage(BaseModel):
    model_config = ConfigDict(extra="allow")

    url: str | None = Field(default=None, description="Photo URL.")


class RedfinSearchData(BaseModel):
    items: list[RedfinSearchItem] = Field(
        description="Matching Redfin home listing records. Populated whenever the provider has data for the entity."
    )


class RedfinSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address_line: str | None = Field(
        default=None,
        alias="addressLine",
        description="Street address line of the home.",
    )
    agent_name: str | None = Field(
        default=None, alias="agentName", description="Name of the listing agent."
    )
    baths: float | None = Field(
        default=None, description="Number of bathrooms (fractional for half baths)."
    )
    beds: float | None = Field(default=None, description="Number of bedrooms.")
    city: str | None = Field(default=None, description="City the home is in.")
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO country code the home is in.",
    )
    days_on_market: float | None = Field(
        default=None,
        alias="daysOnMarket",
        description="Days the listing has been on the market.",
    )
    description: str | None = Field(
        default=None, description="Listing remarks written by the agent."
    )
    garage_spaces: float | None = Field(
        default=None, alias="garageSpaces", description="Number of garage spaces."
    )
    hoa_fee: float | None = Field(
        default=None,
        alias="hoaFee",
        description="Homeowners association fee, in US dollars, at the frequency Redfin reports.",
    )
    latitude: float | None = Field(
        default=None, description="Latitude of the home in decimal degrees."
    )
    listing_id: str | None = Field(
        default=None,
        alias="listingId",
        description="Redfin listing id for this specific listing.",
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the home in decimal degrees."
    )
    lot_size: float | None = Field(
        default=None,
        alias="lotSize",
        description="Lot size in square feet, or null when the listing has no lot size (common on condos).",
    )
    mls_id: str | None = Field(
        default=None, alias="mlsId", description="MLS number for the listing."
    )
    parking_spaces: float | None = Field(
        default=None, alias="parkingSpaces", description="Number of parking spaces."
    )
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="Postal (ZIP) code of the home."
    )
    price: float | None = Field(
        default=None, description="List (or last sale) price in US dollars."
    )
    price_per_sqft: float | None = Field(
        default=None,
        alias="pricePerSqft",
        description="Price per square foot in US dollars.",
    )
    property_id: str = Field(
        alias="propertyId",
        description="Redfin property id (stable identifier for the home). Populated whenever the provider has data for the entity.",
    )
    sold_utc: float | None = Field(
        default=None,
        alias="soldUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    sqft: float | None = Field(
        default=None, description="Interior living area in square feet."
    )
    state: str | None = Field(
        default=None, description="Two-letter state code the home is in."
    )
    status: str | None = Field(
        default=None, description="MLS listing status (e.g. Active, Coming Soon, Sold)."
    )
    stories: float | None = Field(
        default=None, description="Number of storeys in the home."
    )
    title: str | None = Field(
        default=None, description="Street address line used as the listing title."
    )
    url: str = Field(
        description="Canonical Redfin listing detail page URL. Populated whenever the provider has data for the entity."
    )
    year_built: float | None = Field(
        default=None, alias="yearBuilt", description="Year the home was built."
    )


class RedfinNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def property(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedfinPropertyInput],
    ) -> RunResult[RedfinPropertyData]:
        """Redfin Property

        Fetch full details for a single Redfin home by its listing URL (price, beds,
        baths, square feet, address, listing agent, description and photos) as
        normalized JSON.

        Example:
            res = client.redfin.property(url="https://www.redfin.com/TN/Memphis/3764-Elvis-Presley-Blvd-38116/home/163311947")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "redfin.property", dict(input), options
        )
        return parse_run_result(raw, RedfinPropertyData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedfinSearchInput],
    ) -> RunResult[RedfinSearchData]:
        """Redfin Search

        Run a Redfin map search by URL and get matching home listings (price,
        address, beds, baths, status) as normalized JSON.

        Example:
            res = client.redfin.search(limit=3, url="https://www.redfin.com/city/30818/TX/Austin")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "redfin.search", dict(input), options
        )
        return parse_run_result(raw, RedfinSearchData)


class AsyncRedfinNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def property(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedfinPropertyInput],
    ) -> RunResult[RedfinPropertyData]:
        """Redfin Property

        Fetch full details for a single Redfin home by its listing URL (price, beds,
        baths, square feet, address, listing agent, description and photos) as
        normalized JSON.

        Example:
            res = client.redfin.property(url="https://www.redfin.com/TN/Memphis/3764-Elvis-Presley-Blvd-38116/home/163311947")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "redfin.property", dict(input), options
        )
        return parse_run_result(raw, RedfinPropertyData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedfinSearchInput],
    ) -> RunResult[RedfinSearchData]:
        """Redfin Search

        Run a Redfin map search by URL and get matching home listings (price,
        address, beds, baths, status) as normalized JSON.

        Example:
            res = client.redfin.search(limit=3, url="https://www.redfin.com/city/30818/TX/Austin")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "redfin.search", dict(input), options
        )
        return parse_run_result(raw, RedfinSearchData)
