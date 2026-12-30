# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the trustpilot platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class TrustpilotCompanyInput(TypedDict, total=False):
    """Input for Trustpilot Company."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """The company's website domain or its Trustpilot review-page URL (e.g. stripe.com or https://www.trustpilot.com/review/stripe.com)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "address",
                "city",
                "claimedUtc",
                "closed",
                "country",
                "email",
                "id",
                "phone",
                "postalCode",
                "ratingDistribution",
                "reviewCountLast12Months",
                "website",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `phone`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a company that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TrustpilotReviewsInput(TypedDict, total=False):
    """Input for Trustpilot Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Brand name or Trustpilot review-page URL to fetch reviews for (e.g. nike or https://www.trustpilot.com/review/nike.com)."""
    countries: NotRequired[list[str]]
    """Only return reviews from reviewers in these ISO 3166-1 alpha-2 countries (e.g. ["US", "GB"]). Omit this field for all countries and to stay on the cheapest price; a country filter routes to the dearest source."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    languages: NotRequired[list[str]]
    """Only return reviews in these ISO 639-1 languages (e.g. ["en", "de"]). Omit this field for all languages and to stay on the cheapest price; a language filter routes to the dearest source."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-200, default 200). Trustpilot serves at most 200 reviews per company. Range: 1 to 200. Default: 200."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["avatarUrl"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `avatarUrl`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a review whose reviewer has no photo."""
    sortBy: NotRequired[Literal["auto", "relevancy", "recent"]]
    """Review ordering: auto, relevancy, or recent (e.g. recent). Default: auto."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    stars: NotRequired[str]
    """Limit reviews to a single star rating from 1 to 5 (e.g. 5)."""
    startDate: NotRequired[str]
    """Only return reviews on or after this date, inclusive, in YYYY-MM-DD format (e.g. 2026-01-01). Omit this field to stay on the cheapest price; a date floor routes to the dearest source."""
    verifiedOnly: NotRequired[bool]
    """Set true to return only verified reviews (e.g. true). Omit this field, or send false, to stay on the cheapest price; true routes to a dearer source. Default: false."""


class TrustpilotSearchInput(TypedDict, total=False):
    """Input for Trustpilot Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """Page of results, 10 to a page, counting from 1; omit for the first page. Minimum: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Company name or keyword to search for (e.g. coffee)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TrustpilotCompanyData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None,
        description="Street address, or null when not given or the source does not report it.",
    )
    categories: list[str] | None = Field(
        default=None,
        description="Trustpilot categories the company is listed in, or null when not given.",
    )
    city: str | None = Field(
        default=None,
        description="City, or null when not given or the source does not report it.",
    )
    claimed: bool | None = Field(
        default=None,
        description="Whether the company has claimed its Trustpilot page, or null when not given.",
    )
    claimed_utc: float | None = Field(
        default=None,
        alias="claimedUtc",
        description="When the page was claimed. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null when not claimed or the source does not report it.",
    )
    closed: bool | None = Field(
        default=None,
        description="Whether Trustpilot marks the business closed, or null when the source does not report it.",
    )
    country: str | None = Field(
        default=None,
        description="ISO 3166-1 alpha-2 country code, or null when not given or the source does not report it.",
    )
    domain: str = Field(
        description="The domain Trustpilot files the company under. Populated whenever the provider has data for the entity."
    )
    email: str | None = Field(
        default=None,
        description="Contact email or contact page the company lists, or null when not given or the source does not report it.",
    )
    id: str | None = Field(
        default=None,
        description="Trustpilot business unit id, or null when the source does not report it.",
    )
    name: str = Field(
        description="Company name as Trustpilot shows it. Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(
        default=None,
        description="Contact phone, or null when not given or the source does not report it.",
    )
    postal_code: str | None = Field(
        default=None,
        alias="postalCode",
        description="Postal code, or null when not given or the source does not report it.",
    )
    rating_distribution: TrustpilotCompanyRatingDistribution | None = Field(
        default=None,
        alias="ratingDistribution",
        description="Number of reviews at each star rating, or null when the source does not report it.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Total Trustpilot reviews, or null when not given.",
    )
    review_count_last12_months: int | None = Field(
        default=None,
        alias="reviewCountLast12Months",
        description="Reviews in the last 12 months, or null when the source does not report it.",
    )
    stars: float | None = Field(
        default=None,
        description="Star rating shown, rounded to the half star, or null when the company has none.",
    )
    trust_score: float | None = Field(
        default=None,
        alias="trustScore",
        description="TrustScore from 1 to 5, or null when the company has none.",
    )
    url: str = Field(
        description="Trustpilot review page URL. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None,
        description="Company website, or null when not given or the source does not report it.",
    )


class TrustpilotCompanyRatingDistribution(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    five_star: int | None = Field(
        default=None, alias="fiveStar", description="5-star reviews."
    )
    four_star: int | None = Field(
        default=None, alias="fourStar", description="4-star reviews."
    )
    one_star: int | None = Field(
        default=None, alias="oneStar", description="1-star reviews."
    )
    three_star: int | None = Field(
        default=None, alias="threeStar", description="3-star reviews."
    )
    two_star: int | None = Field(
        default=None, alias="twoStar", description="2-star reviews."
    )


class TrustpilotReviewsData(BaseModel):
    items: list[TrustpilotReviewsItem] = Field(
        description="Review records: star rating, review title and text, date, reviewer name and country, and company reply when present. Populated whenever the provider has data for the entity."
    )


class TrustpilotReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None, description="Display name of the reviewer."
    )
    author_country: str | None = Field(
        default=None,
        alias="authorCountry",
        description="Two-letter country code of the reviewer.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the reviewer's avatar image, or null when the reviewer has no photo.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    language: str | None = Field(
        default=None, description="Language code of the review text, e.g. en."
    )
    owner_response_text: str | None = Field(
        default=None,
        alias="ownerResponseText",
        description="The company's public reply to the review. Absent when the company has not replied.",
    )
    owner_response_utc: float | None = Field(
        default=None,
        alias="ownerResponseUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the company replied; absent when it has not.",
    )
    rating: float = Field(description="Star rating (1-5).")
    reviewer_reviews_count: int | None = Field(
        default=None,
        alias="reviewerReviewsCount",
        description="Number of reviews the reviewer has written on Trustpilot.",
    )
    text: str = Field(
        description="Review body text. Populated whenever the provider has data for the entity."
    )
    title: str | None = Field(
        default=None,
        description="Review title or headline. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str | None = Field(
        default=None,
        description="Canonical review URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    verified: bool | None = Field(
        default=None, description="Whether the reviewer is verified."
    )


class TrustpilotSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool | None = Field(
        alias="hasMore",
        description="True when another page of results follows this one (request it with page + 1), or null when not reported.",
    )
    items: list[TrustpilotSearchItem] = Field(
        description="Matching companies on this page, in Trustpilot's order. Populated whenever the provider has data for the entity."
    )


class TrustpilotSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    categories: list[str] | None = Field(
        default=None,
        description="Trustpilot categories the company is listed in, or null when not given.",
    )
    city: str | None = Field(default=None, description="City, or null when not given.")
    country: str | None = Field(
        default=None, description="Country name, or null when not given."
    )
    domain: str = Field(
        description="The domain Trustpilot files the company under; pass it to trustpilot.company or trustpilot.reviews. Populated whenever the provider has data for the entity."
    )
    email: str | None = Field(
        default=None, description="Contact email, or null when not given."
    )
    id: str = Field(
        description="Trustpilot business unit id. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None, description="Company logo URL, or null when there is none."
    )
    name: str = Field(
        description="Company name. Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(
        default=None, description="Contact phone, or null when not given."
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Total Trustpilot reviews, or null when not given.",
    )
    stars: float | None = Field(
        default=None,
        description="Star rating shown, or null when the company has none.",
    )
    trust_score: float | None = Field(
        default=None,
        alias="trustScore",
        description="TrustScore from 1 to 5, or null when the company has none.",
    )
    url: str = Field(
        description="Trustpilot review page URL. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="Company website, or null when not given."
    )


class TrustpilotNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def company(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TrustpilotCompanyInput],
    ) -> RunResult[TrustpilotCompanyData]:
        """Trustpilot Company

        Fetch a company's Trustpilot page by domain or URL: TrustScore, star rating,
        total and last-12-months review counts, the count at each star, categories,
        contact details and whether the page is claimed.

        Example:
            res = client.trustpilot.company(company="stripe.com")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "trustpilot.company", dict(input), options
        )
        return parse_run_result(raw, TrustpilotCompanyData)

    def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TrustpilotReviewsInput],
    ) -> RunResult[TrustpilotReviewsData]:
        """Trustpilot Reviews

        Pull Trustpilot reviews for any company by brand name: star ratings, review
        text, dates, and reviewer details as clean JSON.

        Example:
            res = client.trustpilot.reviews(company="stripe.com", limit=3)
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "trustpilot.reviews", dict(input), options
        )
        return parse_run_result(raw, TrustpilotReviewsData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TrustpilotSearchInput],
    ) -> RunResult[TrustpilotSearchData]:
        """Trustpilot Search

        Search Trustpilot for companies by name or keyword and get each match's
        domain, TrustScore, star rating, review count, categories and contact
        details, 10 to a page. Page by number with page.

        Example:
            res = client.trustpilot.search(query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "trustpilot.search", dict(input), options
        )
        return parse_run_result(raw, TrustpilotSearchData)


class AsyncTrustpilotNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def company(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TrustpilotCompanyInput],
    ) -> RunResult[TrustpilotCompanyData]:
        """Trustpilot Company

        Fetch a company's Trustpilot page by domain or URL: TrustScore, star rating,
        total and last-12-months review counts, the count at each star, categories,
        contact details and whether the page is claimed.

        Example:
            res = client.trustpilot.company(company="stripe.com")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "trustpilot.company", dict(input), options
        )
        return parse_run_result(raw, TrustpilotCompanyData)

    async def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TrustpilotReviewsInput],
    ) -> RunResult[TrustpilotReviewsData]:
        """Trustpilot Reviews

        Pull Trustpilot reviews for any company by brand name: star ratings, review
        text, dates, and reviewer details as clean JSON.

        Example:
            res = client.trustpilot.reviews(company="stripe.com", limit=3)
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "trustpilot.reviews", dict(input), options
        )
        return parse_run_result(raw, TrustpilotReviewsData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TrustpilotSearchInput],
    ) -> RunResult[TrustpilotSearchData]:
        """Trustpilot Search

        Search Trustpilot for companies by name or keyword and get each match's
        domain, TrustScore, star rating, review count, categories and contact
        details, 10 to a page. Page by number with page.

        Example:
            res = client.trustpilot.search(query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "trustpilot.search", dict(input), options
        )
        return parse_run_result(raw, TrustpilotSearchData)
