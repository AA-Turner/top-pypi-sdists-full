# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the yelp platform."""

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


class YelpBusinessInput(TypedDict, total=False):
    """Input for Yelp Business."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    business: Required[str]
    """Yelp business URL or alias (e.g. https://www.yelp.com/biz/gary-danko-san-francisco or gary-danko-san-francisco)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["claimed", "closed", "rating"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `closed`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a business that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YelpReviewsInput(TypedDict, total=False):
    """Input for Yelp Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    businessId: Required[str]
    """Yelp's 22-character business id, e.g. DXwSYgiXqIVNdO9dazel6w. The Yelp Search SKU returns it as id. A business alias from the URL (pequods-pizza-chicago-3) is not accepted."""
    cursor: NotRequired[str]
    """Opaque cursor from a previous response's nextCursor; omit it for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["relevance", "newest", "oldest", "highest", "lowest"]]
    """Review order: relevance (Yelp's default), newest, oldest, highest (rating first) or lowest. Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YelpSearchInput(TypedDict, total=False):
    """Input for Yelp Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1 to 20, default 20). Range: 1 to 20. Default: 20."""
    location: Required[str]
    """City and state defining the search area (e.g. San Francisco, CA)."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search term or category to look for (e.g. sushi)."""
    requireFields: NotRequired[
        list[
            Literal[
                "address2",
                "address3",
                "dialable_phone",
                "is_closed",
                "localized_phone",
                "neighborhoods",
                "photo_count",
                "price",
                "unrounded_avg_rating",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `is_closed` or `price`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a place that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YelpBusinessData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None,
        description="Full address as the source formats it (one source separates lines with newlines), or null when not given.",
    )
    alias: str = Field(
        description="Yelp business alias, as in yelp.com/biz/<alias>. Populated whenever the provider has data for the entity."
    )
    categories: list[str] | None = Field(
        default=None, description="Yelp category titles, or null when not given."
    )
    claimed: bool | None = Field(
        default=None,
        description="Whether the owner has claimed the page, or null when the source does not report it.",
    )
    closed: bool | None = Field(
        default=None,
        description="Whether Yelp marks the business closed, or null when the source does not report it.",
    )
    hours: list[YelpBusinessHour] | None = Field(
        default=None,
        description="Opening hours by weekday, or null when Yelp shows none.",
    )
    id: str = Field(
        description="Yelp business id (encid). Populated whenever the provider has data for the entity."
    )
    name: str = Field(
        description="Business name. Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(
        default=None, description="Phone number, or null when not given."
    )
    price: str | None = Field(
        default=None,
        description="Price level, from $ to $$$$, or null when Yelp shows none.",
    )
    rating: float | None = Field(
        default=None,
        description="Average star rating out of 5, or null when it has none. One source rounds it to the half star; name rating in requireFields to get the unrounded value.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of Yelp reviews, or null when not given.",
    )
    url: str = Field(
        description="Yelp business page URL. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="Business website, or null when not given."
    )


class YelpBusinessHour(BaseModel):
    model_config = ConfigDict(extra="allow")

    day: str = Field(description="Three-letter weekday, for example Mon.")
    hours: str = Field(
        description='Hours that day as Yelp shows them, for example "5:00 PM - 10:00 PM" or "Closed".'
    )


class YelpReviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[YelpReviewsItem] = Field(
        description="Reviews on this page, in the requested order. A page holds 10 to 49 reviews depending on the source that serves it. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more pages.",
    )
    total_results: int | None = Field(
        default=None,
        alias="totalResults",
        description="Total reviews Yelp reports for the business in this view, or null when not reported.",
    )


class YelpReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None,
        description='Reviewer display name, e.g. "Henry K.", or null when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    author_friend_count: int | None = Field(
        default=None,
        alias="authorFriendCount",
        description="Number of Yelp friends the reviewer has, or null when not shown.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Yelp user id of the reviewer, or null when not shown.",
    )
    author_location: str | None = Field(
        default=None,
        alias="authorLocation",
        description='Reviewer\'s home location, e.g. "Chicago, IL", or null when not shown.',
    )
    author_review_count: int | None = Field(
        default=None,
        alias="authorReviewCount",
        description="Number of reviews the reviewer has written, or null when not shown.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Reviewer's Yelp profile URL, or null when not shown.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    language: str | None = Field(
        default=None,
        description='Review language code, e.g. "en", or null when not shown.',
    )
    rating: float = Field(
        description="Star rating, 1-5. Populated whenever the provider has data for the entity."
    )
    review_id: str = Field(
        alias="reviewId",
        description="Yelp review id. Populated whenever the provider has data for the entity.",
    )
    text: str | None = Field(
        default=None,
        description="Review text, or null when the review has none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str | None = Field(
        default=None, description="Link to the review on Yelp, or null when not shown."
    )


class YelpSearchData(BaseModel):
    items: list[YelpSearchItem] = Field(
        description="Business listing records: name, categories, rating, review count, address, and core business info. Populated whenever the provider has data for the entity."
    )


class YelpSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    address1: str | None = Field(
        default=None, description="Primary street address line."
    )
    address2: str | None = Field(default=None, description="Secondary address line.")
    address3: str | None = Field(default=None, description="Tertiary address line.")
    alias: str = Field(
        description="URL slug for the business. Populated whenever the provider has data for the entity."
    )
    avg_rating: float | None = Field(
        default=None, description="Rounded average star rating."
    )
    categories: list[YelpSearchCategorie] | None = Field(
        default=None, description="Business category tags."
    )
    city: str | None = Field(default=None, description="City name.")
    country: str | None = Field(default=None, description="ISO country code.")
    dialable_phone: str | None = Field(
        default=None, description="Dialable phone number."
    )
    id: str = Field(
        description="Stable Yelp business identifier. Populated whenever the provider has data for the entity."
    )
    is_closed: bool | None = Field(
        default=None, description="Whether the business is permanently closed."
    )
    latitude: float | None = Field(
        default=None, description="Latitude of the business."
    )
    localized_phone: str | None = Field(
        default=None, description="Formatted local phone number."
    )
    localized_price: str | None = Field(
        default=None, description="Localized price tier (e.g. $$)."
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the business."
    )
    name: str = Field(
        description="Business display name. Populated whenever the provider has data for the entity."
    )
    neighborhoods: list[str] | None = Field(
        default=None, description="Neighborhood labels for the location."
    )
    phone: str | None = Field(default=None, description="Raw phone number.")
    photo_count: int | None = Field(default=None, description="Total photo count.")
    photo_url: str | None = Field(
        default=None,
        description="Primary photo URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    price: int | None = Field(default=None, description="Numeric price tier.")
    review_count: int | None = Field(default=None, description="Number of reviews.")
    state: str | None = Field(default=None, description="State or region code.")
    unrounded_avg_rating: float | None = Field(
        default=None, description="Unrounded average star rating."
    )
    url: str | None = Field(default=None, description="Public Yelp business page URL.")
    zip: str | None = Field(default=None, description="Postal code.")


class YelpSearchCategorie(BaseModel):
    model_config = ConfigDict(extra="allow")


class YelpNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def business(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YelpBusinessInput],
    ) -> RunResult[YelpBusinessData]:
        """Yelp Business

        Fetch a Yelp business page by URL or alias: star rating, review count, price
        level, categories, address, phone, website and opening hours.

        Example:
            res = client.yelp.business(business="https://www.yelp.com/biz/gary-danko-san-francisco")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "yelp.business", dict(input), options
        )
        return parse_run_result(raw, YelpBusinessData)

    def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YelpReviewsInput],
    ) -> RunResult[YelpReviewsData]:
        """Yelp Reviews

        Get a business's Yelp reviews by Yelp business id, a page at a time, with
        rating, text, date, language and reviewer name, location and review count in
        one normalized response.

        Example:
            res = client.yelp.reviews(businessId="DXwSYgiXqIVNdO9dazel6w")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "yelp.reviews", dict(input), options
        )
        return parse_run_result(raw, YelpReviewsData)

    def iter_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YelpReviewsInput],
    ) -> Paginator[YelpReviewsItem, YelpReviewsData]:
        """Iterate Yelp Reviews results, following pagination cursors.

        Yields validated `YelpReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "yelp.reviews",
            dict(input),
            "items",
            item_model=YelpReviewsItem,
            data_model=YelpReviewsData,
            bare=False,
            options=options,
        )

    def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[YelpSearchInput]
    ) -> RunResult[YelpSearchData]:
        """Yelp Search

        Search Yelp for businesses by keyword and location: up to 20 listings with
        ratings, categories, and core business info per request.

        Example:
            res = client.yelp.search(limit=20, location="Chicago, IL", query="pizza")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "yelp.search", dict(input), options
        )
        return parse_run_result(raw, YelpSearchData)


class AsyncYelpNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def business(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YelpBusinessInput],
    ) -> RunResult[YelpBusinessData]:
        """Yelp Business

        Fetch a Yelp business page by URL or alias: star rating, review count, price
        level, categories, address, phone, website and opening hours.

        Example:
            res = client.yelp.business(business="https://www.yelp.com/biz/gary-danko-san-francisco")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "yelp.business", dict(input), options
        )
        return parse_run_result(raw, YelpBusinessData)

    async def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YelpReviewsInput],
    ) -> RunResult[YelpReviewsData]:
        """Yelp Reviews

        Get a business's Yelp reviews by Yelp business id, a page at a time, with
        rating, text, date, language and reviewer name, location and review count in
        one normalized response.

        Example:
            res = client.yelp.reviews(businessId="DXwSYgiXqIVNdO9dazel6w")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "yelp.reviews", dict(input), options
        )
        return parse_run_result(raw, YelpReviewsData)

    def iter_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YelpReviewsInput],
    ) -> AsyncPaginator[YelpReviewsItem, YelpReviewsData]:
        """Iterate Yelp Reviews results, following pagination cursors.

        Yields validated `YelpReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "yelp.reviews",
            dict(input),
            "items",
            item_model=YelpReviewsItem,
            data_model=YelpReviewsData,
            bare=False,
            options=options,
        )

    async def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[YelpSearchInput]
    ) -> RunResult[YelpSearchData]:
        """Yelp Search

        Search Yelp for businesses by keyword and location: up to 20 listings with
        ratings, categories, and core business info per request.

        Example:
            res = client.yelp.search(limit=20, location="Chicago, IL", query="pizza")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "yelp.search", dict(input), options
        )
        return parse_run_result(raw, YelpSearchData)
