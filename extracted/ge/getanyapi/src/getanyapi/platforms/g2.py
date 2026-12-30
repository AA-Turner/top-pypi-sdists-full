# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the g2 platform."""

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


class G2AlternativesInput(TypedDict, total=False):
    """Input for G2 Alternatives."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    product: Required[str]
    """G2 product slug or URL (e.g. slack or https://www.g2.com/products/slack)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class G2CategoryInput(TypedDict, total=False):
    """Input for G2 Category."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    category: Required[str]
    """G2 category slug or URL (e.g. crm or https://www.g2.com/categories/crm)."""
    cursor: NotRequired[str]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class G2CompareInput(TypedDict, total=False):
    """Input for G2 Compare."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    compareWith: Required[str]
    """G2 product to compare it with slug or URL (e.g. microsoft-teams or https://www.g2.com/products/microsoft-teams)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    product: Required[str]
    """G2 product slug or URL (e.g. slack or https://www.g2.com/products/slack)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class G2ProductInput(TypedDict, total=False):
    """Input for G2 Product."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    product: Required[str]
    """G2 product slug or URL (e.g. slack or https://www.g2.com/products/slack)."""
    requireFields: NotRequired[list[Literal["categories", "id", "image"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `categories`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a product that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class G2ReviewsInput(TypedDict, total=False):
    """Input for G2 Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of reviews to return. The minimum is 50 because G2 review sources will not serve a smaller page. Most sources bill per returned review, so a lower limit costs less; a backup may bill per call or per page of ten instead. When the main source is down, a backup may answer the newest reviews with at most 25; the hint then says so. Range: 50 to 100. Default: 50."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    product: Required[str]
    """G2 product slug, for example hubspot-marketing-hub. A full G2 product URL is also accepted and reduced to its slug."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorCountry",
                "helpfulVotes",
                "marketSegment",
                "productId",
                "productSlug",
                "ratings",
                "responseType",
                "reviewSource",
                "sourceType",
                "status",
                "switchedFrom",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `productSlug`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a review that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sortBy: NotRequired[Literal["recent", "helpful", "highest", "lowest", "default"]]
    """Sort order for the returned reviews: newest first, most helpful first, highest or lowest rated first, or G2's own default ordering. Default: recent."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class G2VendorInput(TypedDict, total=False):
    """Input for G2 Vendor."""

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
    vendor: Required[str]
    """G2 seller slug or URL (e.g. salesforce or https://www.g2.com/sellers/salesforce)."""


class G2AlternativesData(BaseModel):
    items: list[G2AlternativesItem] = Field(
        description="Alternatives in the order G2 ranks them. Populated whenever the provider has data for the entity."
    )


class G2AlternativesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    description: str | None = Field(
        default=None, description="Product description, or null when not given."
    )
    image: str | None = Field(
        default=None, description="Product logo URL, or null when there is none."
    )
    name: str = Field(
        description="Product name. Populated whenever the provider has data for the entity."
    )
    position: int = Field(
        description="Rank on G2's alternatives page, starting at 1. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Average G2 star rating out of 5, or null when it has none.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of G2 reviews, or null when not given.",
    )
    reviewers_say: list[str] | None = Field(
        default=None,
        alias="reviewersSay",
        description='What G2 reviewers say about it compared with the product asked about, for example "Easier to admin", or null when G2 shows none.',
    )
    shared_categories: list[str] | None = Field(
        default=None,
        alias="sharedCategories",
        description="G2 categories it shares with the product asked about, or null when G2 shows none.",
    )
    slug: str = Field(
        description="G2 product slug of the alternative. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="G2 product reviews page URL. Populated whenever the provider has data for the entity."
    )
    vendor_name: str | None = Field(
        default=None,
        alias="vendorName",
        description="Name of the company that sells it, or null when not given.",
    )


class G2CategoryData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[G2CategoryItem] = Field(
        description="Products in G2's default ranking for the category. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class G2CategoryItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    image: str | None = Field(
        default=None, description="Product logo URL, or null when there is none."
    )
    name: str = Field(
        description="Product name. Populated whenever the provider has data for the entity."
    )
    position: int = Field(
        description="Rank in G2's ordering across the whole category, counting from 1: the second page continues from where the first ended. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Average G2 star rating out of 5, or null when it has none.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of G2 reviews, or null when not given.",
    )
    slug: str = Field(
        description="G2 product slug; pass it to g2.product. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="G2 product page URL. Populated whenever the provider has data for the entity."
    )
    vendor_name: str | None = Field(
        default=None,
        alias="vendorName",
        description="Name of the company that sells it, or null when not given.",
    )
    vendor_slug: str | None = Field(
        default=None,
        alias="vendorSlug",
        description="G2 seller slug of that company, or null when not given.",
    )


class G2CompareData(BaseModel):
    items: list[G2CompareItem] = Field(
        description="The two products, in the order asked. Populated whenever the provider has data for the entity."
    )


class G2CompareItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    average_discount: str | None = Field(
        default=None,
        alias="averageDiscount",
        description='Average discount reviewers report, for example "11%", or null when G2 shows none.',
    )
    categories: list[str] | None = Field(
        default=None,
        description="G2 categories the product is listed in, or null when not given.",
    )
    cons: list[str] | None = Field(
        default=None,
        description="The themes reviewers most often dislike, as G2 labels them, or null when G2 shows none.",
    )
    free_trial: bool | None = Field(
        default=None,
        alias="freeTrial",
        description="Whether G2 shows a free trial, or null when not given.",
    )
    image: str | None = Field(
        default=None, description="Product logo URL, or null when there is none."
    )
    name: str = Field(
        description="Product name. Populated whenever the provider has data for the entity."
    )
    price_plan: str | None = Field(
        default=None,
        alias="pricePlan",
        description="Name of the plan the entry price belongs to, or null when not given.",
    )
    price_text: str | None = Field(
        default=None,
        alias="priceText",
        description='Entry price G2 shows, for example "$8.75", or null when not given.',
    )
    price_unit: str | None = Field(
        default=None,
        alias="priceUnit",
        description='What the entry price is per, for example "Per User Per Month", or null when not given.',
    )
    pros: list[str] | None = Field(
        default=None,
        description="The themes reviewers most often like, as G2 labels them, or null when G2 shows none.",
    )
    rating: float | None = Field(
        default=None,
        description="Average G2 star rating out of 5, or null when it has none.",
    )
    return_on_investment: str | None = Field(
        default=None,
        alias="returnOnInvestment",
        description="Reviewers' typical time to return on investment, or null when G2 shows none.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of G2 reviews, or null when not given.",
    )
    slug: str = Field(
        description="G2 product slug. Populated whenever the provider has data for the entity."
    )
    time_to_implement: str | None = Field(
        default=None,
        alias="timeToImplement",
        description='Reviewers\' typical time to go live, for example "6 months", or null when G2 shows none.',
    )
    url: str = Field(
        description="G2 product reviews page URL. Populated whenever the provider has data for the entity."
    )


class G2ProductData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    categories: list[str] | None = Field(
        default=None,
        description="Names of the G2 categories the product is listed in, or null when the source does not report them (name it in requireFields to get a source that does).",
    )
    description: str | None = Field(
        default=None,
        description="Product description, or null when the source does not report it.",
    )
    id: str | None = Field(
        default=None,
        description="G2 product id, or null when the source does not report it.",
    )
    image: str | None = Field(
        default=None,
        description="Product logo URL, or null when there is none or the source does not report it.",
    )
    name: str = Field(
        description="Product name. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Average G2 star rating out of 5, or null when the product has none.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of G2 reviews, or null when not given.",
    )
    slug: str = Field(
        description="G2 product slug, as in g2.com/products/<slug>. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="G2 product reviews page URL. Populated whenever the provider has data for the entity."
    )
    vendor_name: str | None = Field(
        default=None,
        alias="vendorName",
        description="Name of the company that sells the product, or null when not given.",
    )
    vendor_slug: str | None = Field(
        default=None,
        alias="vendorSlug",
        description="G2 seller slug of that company; pass it to g2.vendor. Null when not given.",
    )


class G2ReviewsData(BaseModel):
    items: list[G2ReviewsItem] = Field(
        description="G2 reviews for the requested product. Populated whenever the provider has data for the entity."
    )


class G2ReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None,
        description="Reviewer's display name. G2 abbreviates most reviewers, for example Michael D. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_country: str | None = Field(
        default=None,
        alias="authorCountry",
        description="Country the reviewer is based in.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) of when the review was published. On older reviews where G2 records no publication date, and from some sources, it is the date the review was submitted, usually a few hours earlier. Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    dislikes: str | None = Field(
        default=None,
        description="The reviewer's answer to G2's question about what they dislike. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    helpful_votes: int | None = Field(
        default=None,
        alias="helpfulVotes",
        description="Number of readers who marked the review helpful.",
    )
    id: str = Field(
        description="G2 identifier for the review. Populated whenever the provider has data for the entity."
    )
    likes: str | None = Field(
        default=None,
        description="The reviewer's answer to G2's question about what they like best. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    market_segment: str | None = Field(
        default=None,
        alias="marketSegment",
        description="G2 market segment of the reviewer's company: Small-Business, Mid-Market, or Enterprise.",
    )
    nps: int | None = Field(
        default=None,
        description="Likelihood the reviewer would recommend the product, on a 0 to 10 scale. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    problems_solved: str | None = Field(
        default=None,
        alias="problemsSolved",
        description="The reviewer's answer to G2's question about what problems the product solves and how that benefits them. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_id: str | None = Field(
        default=None,
        alias="productId",
        description="G2's numeric product id, as a string.",
    )
    product_name: str | None = Field(
        default=None,
        alias="productName",
        description="Name of the product the review is about. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_slug: str | None = Field(
        default=None,
        alias="productSlug",
        description="G2 slug of the product the review is about.",
    )
    rating: float = Field(
        description="Star rating the reviewer gave, on a 0.5 to 5 scale in half-star steps. Populated whenever the provider has data for the entity."
    )
    ratings: G2ReviewsRating | None = Field(
        default=None,
        description="G2's rating rubric, each on G2's 1 to 7 scale. A reviewer may skip any of them, and the last two are asked far less often.",
    )
    response_type: str | None = Field(
        default=None,
        alias="responseType",
        description="Form the review was submitted in, for example text or video.",
    )
    review_source: str | None = Field(
        default=None,
        alias="reviewSource",
        description="How G2 collected the review, for example organic or vendor.",
    )
    source_type: str | None = Field(
        default=None,
        alias="sourceType",
        description="How G2 collected the review (e.g. vendor, organic).",
    )
    status: str | None = Field(
        default=None,
        description="Moderation status of the review on G2 (e.g. approved).",
    )
    switched_from: bool | None = Field(
        default=None,
        alias="switchedFrom",
        description="Whether the reviewer switched from another product. Null when G2 does not record an answer.",
    )
    title: str | None = Field(
        default=None,
        description="Headline the reviewer gave the review. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str | None = Field(
        default=None,
        description="Canonical G2 URL for the review. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class G2ReviewsRating(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ease_of_admin: int | None = Field(
        default=None,
        alias="easeOfAdmin",
        description="Rating for how easy the product is to administer.",
    )
    ease_of_doing_business_with: int | None = Field(
        default=None,
        alias="easeOfDoingBusinessWith",
        description="Rating for how easy the vendor is to do business with.",
    )
    ease_of_setup: int | None = Field(
        default=None,
        alias="easeOfSetup",
        description="Rating for how easy the product is to set up.",
    )
    ease_of_use: int | None = Field(
        default=None,
        alias="easeOfUse",
        description="Rating for how easy the product is to use.",
    )
    meets_requirements: int | None = Field(
        default=None,
        alias="meetsRequirements",
        description="Rating for how well the product meets the reviewer's requirements.",
    )
    quality_of_support: int | None = Field(
        default=None,
        alias="qualityOfSupport",
        description="Rating for the quality of the vendor's support.",
    )


class G2VendorData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    category_count: int | None = Field(
        default=None,
        alias="categoryCount",
        description="Number of G2 categories the company's products are in, or null when the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="The company's description on G2, or null when not given.",
    )
    founded: int | None = Field(
        default=None,
        description='Year the company was founded (G2\'s "serving customers since"), or null when not given.',
    )
    headquarters: str | None = Field(
        default=None, description="Headquarters location, or null when not given."
    )
    name: str = Field(
        description="Company name. Populated whenever the provider has data for the entity."
    )
    product_count: int | None = Field(
        default=None,
        alias="productCount",
        description="Number of products the company lists on G2, or null when not given.",
    )
    products: list[G2VendorProduct] | None = Field(
        default=None,
        description="The first products listed on the seller page (G2 lists about 9 at a time), not the full list; productCount gives the total.",
    )
    rating: float | None = Field(
        default=None,
        description="Average G2 star rating across the company's products, or null when the source does not report it.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Total G2 reviews across the company's products, or null when not given.",
    )
    slug: str = Field(
        description="G2 seller slug, as in g2.com/sellers/<slug>. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="G2 seller page URL. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None,
        description="Company website, or null when not given or the source does not report it.",
    )


class G2VendorProduct(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    description: str | None = Field(
        default=None, description="Product description, or null when not given."
    )
    name: str = Field(description="Product name.")
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of G2 reviews, or null when not given.",
    )
    slug: str = Field(description="G2 product slug; pass it to g2.product.")


class G2Namespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def alternatives(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[G2AlternativesInput],
    ) -> RunResult[G2AlternativesData]:
        """G2 Alternatives

        List the alternatives G2 ranks for a software product, by slug or URL: each
        one's rating, review count, seller, what reviewers say in comparison, and
        the categories they share.

        Example:
            res = client.g2.alternatives(product="slack")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.alternatives", dict(input), options
        )
        return parse_run_result(raw, G2AlternativesData)

    def category(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2CategoryInput]
    ) -> RunResult[G2CategoryData]:
        """G2 Category

        List the software products in a G2 category, by category slug or URL, in
        G2's default ranking: each product's rating, review count and seller. Page
        with cursor.

        Example:
            res = client.g2.category(category="crm")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.category", dict(input), options
        )
        return parse_run_result(raw, G2CategoryData)

    def iter_category(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2CategoryInput]
    ) -> Paginator[G2CategoryItem, G2CategoryData]:
        """Iterate G2 Category results, following pagination cursors.

        Yields validated `G2CategoryItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "g2.category",
            dict(input),
            "items",
            item_model=G2CategoryItem,
            data_model=G2CategoryData,
            bare=False,
            options=options,
        )

    def compare(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2CompareInput]
    ) -> RunResult[G2CompareData]:
        """G2 Compare

        Compare two software products side by side on G2, by slug or URL: rating,
        review count, entry price and plan, free trial, time to implement, return on
        investment, average discount, and what reviewers most like and dislike.

        Example:
            res = client.g2.compare(compareWith="microsoft-teams", product="slack")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.compare", dict(input), options
        )
        return parse_run_result(raw, G2CompareData)

    def product(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2ProductInput]
    ) -> RunResult[G2ProductData]:
        """G2 Product

        Fetch a G2 software product profile by slug or URL: name, seller, star
        rating, review count, categories and description.

        Example:
            res = client.g2.product(product="slack")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.product", dict(input), options
        )
        return parse_run_result(raw, G2ProductData)

    def reviews(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2ReviewsInput]
    ) -> RunResult[G2ReviewsData]:
        """G2 Reviews

        Pull G2 software reviews for any product: star rating, what reviewers like
        and dislike, problems solved, market segment, and G2's rating rubric as
        clean JSON.

        Example:
            res = client.g2.reviews(limit=50, product="hubspot-marketing-hub", sortBy="recent")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.reviews", dict(input), options
        )
        return parse_run_result(raw, G2ReviewsData)

    def vendor(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2VendorInput]
    ) -> RunResult[G2VendorData]:
        """G2 Vendor

        Fetch a G2 seller (vendor) page by slug or URL: average rating and total
        reviews across its products, product and category counts, headquarters,
        founding year, description and the products it sells.

        Example:
            res = client.g2.vendor(vendor="salesforce")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.vendor", dict(input), options
        )
        return parse_run_result(raw, G2VendorData)


class AsyncG2Namespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def alternatives(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[G2AlternativesInput],
    ) -> RunResult[G2AlternativesData]:
        """G2 Alternatives

        List the alternatives G2 ranks for a software product, by slug or URL: each
        one's rating, review count, seller, what reviewers say in comparison, and
        the categories they share.

        Example:
            res = client.g2.alternatives(product="slack")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.alternatives", dict(input), options
        )
        return parse_run_result(raw, G2AlternativesData)

    async def category(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2CategoryInput]
    ) -> RunResult[G2CategoryData]:
        """G2 Category

        List the software products in a G2 category, by category slug or URL, in
        G2's default ranking: each product's rating, review count and seller. Page
        with cursor.

        Example:
            res = client.g2.category(category="crm")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.category", dict(input), options
        )
        return parse_run_result(raw, G2CategoryData)

    def iter_category(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2CategoryInput]
    ) -> AsyncPaginator[G2CategoryItem, G2CategoryData]:
        """Iterate G2 Category results, following pagination cursors.

        Yields validated `G2CategoryItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "g2.category",
            dict(input),
            "items",
            item_model=G2CategoryItem,
            data_model=G2CategoryData,
            bare=False,
            options=options,
        )

    async def compare(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2CompareInput]
    ) -> RunResult[G2CompareData]:
        """G2 Compare

        Compare two software products side by side on G2, by slug or URL: rating,
        review count, entry price and plan, free trial, time to implement, return on
        investment, average discount, and what reviewers most like and dislike.

        Example:
            res = client.g2.compare(compareWith="microsoft-teams", product="slack")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.compare", dict(input), options
        )
        return parse_run_result(raw, G2CompareData)

    async def product(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2ProductInput]
    ) -> RunResult[G2ProductData]:
        """G2 Product

        Fetch a G2 software product profile by slug or URL: name, seller, star
        rating, review count, categories and description.

        Example:
            res = client.g2.product(product="slack")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.product", dict(input), options
        )
        return parse_run_result(raw, G2ProductData)

    async def reviews(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2ReviewsInput]
    ) -> RunResult[G2ReviewsData]:
        """G2 Reviews

        Pull G2 software reviews for any product: star rating, what reviewers like
        and dislike, problems solved, market segment, and G2's rating rubric as
        clean JSON.

        Example:
            res = client.g2.reviews(limit=50, product="hubspot-marketing-hub", sortBy="recent")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.reviews", dict(input), options
        )
        return parse_run_result(raw, G2ReviewsData)

    async def vendor(
        self, *, options: RequestOptions | None = None, **input: Unpack[G2VendorInput]
    ) -> RunResult[G2VendorData]:
        """G2 Vendor

        Fetch a G2 seller (vendor) page by slug or URL: average rating and total
        reviews across its products, product and category counts, headquarters,
        founding year, description and the products it sells.

        Example:
            res = client.g2.vendor(vendor="salesforce")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "g2.vendor", dict(input), options
        )
        return parse_run_result(raw, G2VendorData)
