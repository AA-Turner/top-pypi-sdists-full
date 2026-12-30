# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the walmart platform."""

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


class WalmartProductInput(TypedDict, total=False):
    """Input for Walmart Product."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["productId"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `productId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a product that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Walmart product page URL."""


class WalmartReviewsInput(TypedDict, total=False):
    """Input for Walmart Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """1-based page of 10 reviews, Walmart's fixed page size; Walmart serves at most 100 pages. Each page is billed as one request; keep url and sort the same while walking pages. Range: 1 to 100. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "helpfulVotes",
                "rating",
                "ratingDistribution",
                "totalPages",
                "totalReviews",
                "verifiedPurchase",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `totalPages`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sort: NotRequired[
        Literal["recent", "oldest", "relevancy", "helpful", "rating_high", "rating_low"]
    ]
    """Review order: recent (newest first, the default), oldest, relevancy, helpful, rating_high, or rating_low (e.g. helpful). Default: recent."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Walmart product page URL (e.g. https://www.walmart.com/ip/Apple-AirPods-Pro-2/5689919121)."""


class WalmartSearchInput(TypedDict, total=False):
    """Input for Walmart Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    facet: NotRequired[str]
    """Optional Walmart facet filter token, e.g. brand:HP to keep only HP products."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    maxPrice: NotRequired[float]
    """Optional maximum product price in USD. Minimum: 0."""
    minPrice: NotRequired[float]
    """Optional minimum product price in USD. Minimum: 0."""
    page: NotRequired[int]
    """1-based results page of about 40 to 60 products; Walmart serves no products past page 10. Each page is billed as one request. Walmart re-ranks between requests, so consecutive pages can repeat a product: deduplicate on itemId. Range: 1 to 10. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keywords, e.g. "airpods" or "paper towels"."""
    requireFields: NotRequired[
        list[
            Literal[
                "brand",
                "inStock",
                "isSponsored",
                "listPrice",
                "position",
                "sellerId",
                "totalPages",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `totalPages`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sort: NotRequired[
        Literal[
            "best_match", "best_seller", "price_low", "price_high", "rating_high", "new"
        ]
    ]
    """Result sort order; omit for Walmart's Best Match (e.g. price_low sorts by lowest price first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class WalmartSellerInput(TypedDict, total=False):
    """Input for Walmart Seller."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["address2", "email", "phone"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `email`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sellerId: Required[str]
    """Walmart seller id: the number in the storefront address https://www.walmart.com/seller/<sellerId>, e.g. 101074895."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class WalmartSellerProductsInput(TypedDict, total=False):
    """Input for Walmart Seller Products."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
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
    sellerId: Required[str]
    """Walmart seller id: the number in the storefront address https://www.walmart.com/seller/<sellerId>, e.g. 101074895. Walmart Seller returns it."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class WalmartStoreInput(TypedDict, total=False):
    """Input for Walmart Store."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["hours"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `hours`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    storeId: Required[str]
    """Walmart store number, as in https://www.walmart.com/store/<storeId>, e.g. 2280."""


class WalmartProductData(BaseModel):
    items: list[WalmartProductItem] = Field(
        description="Product detail records (one per requested product URL). Populated whenever the provider has data for the entity."
    )


class WalmartProductItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    availability: str | None = Field(
        default=None, description='Stock status, e.g. "IN_STOCK".'
    )
    brand: str | None = Field(
        default=None, description="Brand name; empty when not reported."
    )
    description: str | None = Field(
        default=None,
        description="Short product description; empty when the listing has none.",
    )
    image: str | None = Field(
        default=None,
        description="Primary product image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    images: list[str] | None = Field(
        default=None, description="All product image URLs."
    )
    item_id: str | None = Field(
        default=None,
        alias="itemId",
        description="Walmart US item id (usItemId). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    model: str | None = Field(
        default=None, description="Manufacturer model number; empty when not reported."
    )
    order_limit: int | None = Field(
        default=None,
        alias="orderLimit",
        description="Maximum units of this item one order may contain.",
    )
    price_text: str | None = Field(
        default=None,
        alias="priceText",
        description='Current price as displayed, e.g. "$125.00"; empty when unavailable (Walmart returns a formatted string, not a numeric value).',
    )
    product_id: str | None = Field(
        default=None, alias="productId", description="Walmart internal product id."
    )
    rating: float | None = Field(
        default=None, description="Average customer rating, 0-5; 0 when unrated."
    )
    return_window: int | None = Field(
        default=None,
        alias="returnWindow",
        description="Days the buyer has to return the item.",
    )
    reviews_count: int | None = Field(
        default=None,
        alias="reviewsCount",
        description="Number of customer reviews; 0 when none.",
    )
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="Identifier of the seller fulfilling the offer.",
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="Name of the seller fulfilling the offer.",
    )
    title: str = Field(
        description="Product title. Populated whenever the provider has data for the entity."
    )
    upc: str | None = Field(
        default=None, description="Universal Product Code; empty when not reported."
    )
    url: str = Field(
        description="Canonical Walmart product page URL (condition query param retained, as it selects the offer). Populated whenever the provider has data for the entity."
    )


class WalmartReviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[WalmartReviewsItem] = Field(
        description="Customer review records for the requested page. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Overall product score (1-5), or null when the serving source does not report it.",
    )
    rating_distribution: WalmartReviewsRatingDistribution | None = Field(
        default=None,
        alias="ratingDistribution",
        description='Number of reviews at each star rating, keyed "1" through "5".',
    )
    total_pages: int | None = Field(
        default=None,
        alias="totalPages",
        description="Number of 10-review pages Walmart reports for the product (it can exceed the 100 pages this SKU serves), or absent or null when the serving source does not report it.",
    )
    total_reviews: int | None = Field(
        default=None,
        alias="totalReviews",
        description="Total number of reviews for the product, or null when the serving source does not report it.",
    )


class WalmartReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Walmart publishes the review date only, so this is midnight UTC of that date; null when not reported. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    helpful_votes: int | None = Field(
        default=None,
        alias="helpfulVotes",
        description='Number of "helpful" votes the review received, or null when not reported.',
    )
    rating: float = Field(description="Star rating the reviewer gave, 1-5.")
    review_id: str = Field(
        alias="reviewId",
        description="Walmart review id; use it to deduplicate across pages. Populated whenever the provider has data for the entity.",
    )
    reviewer: str | None = Field(
        default=None,
        description='Reviewer display name as Walmart shows it, e.g. "anonymous"; empty when withheld.',
    )
    text: str = Field(
        description="Full review body text. Populated whenever the provider has data for the entity."
    )
    title: str | None = Field(
        default=None, description="Review headline; empty when the review has none."
    )
    verified_purchase: bool | None = Field(
        default=None,
        alias="verifiedPurchase",
        description="True when Walmart marks the review a verified purchase; null when the serving source reports no badge either way.",
    )


class WalmartReviewsRatingDistribution(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    field_1: int | None = Field(
        default=None, alias="1", description="Number of 1-star reviews."
    )
    field_2: int | None = Field(
        default=None, alias="2", description="Number of 2-star reviews."
    )
    field_3: int | None = Field(
        default=None, alias="3", description="Number of 3-star reviews."
    )
    field_4: int | None = Field(
        default=None, alias="4", description="Number of 4-star reviews."
    )
    field_5: int | None = Field(
        default=None, alias="5", description="Number of 5-star reviews."
    )


class WalmartSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[WalmartSearchItem] = Field(
        description="Matching Walmart product records for the requested page. Populated whenever the provider has data for the entity."
    )
    total_pages: int | None = Field(
        default=None,
        alias="totalPages",
        description="Highest page number available for the query; request pages 1 through this value. Absent or null when the serving source does not report it.",
    )
    total_results: int | None = Field(
        default=None,
        alias="totalResults",
        description="Total number of matching products Walmart reports for the query, or null when not reported.",
    )


class WalmartSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    availability: str | None = Field(
        default=None,
        description='Stock status as Walmart reports it, e.g. "IN_STOCK" or "OUT_OF_STOCK".',
    )
    brand: str | None = Field(
        default=None,
        description="Brand name, or null when Walmart omits it from the search grid (it publishes brand on clothing-style grids and on no row elsewhere; the Walmart Product SKU always carries it).",
    )
    currency: str | None = Field(
        default=None,
        description='Price currency code, e.g. "USD"; empty when no price is shown.',
    )
    image: str | None = Field(
        default=None,
        description="Primary product image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    in_stock: bool | None = Field(
        default=None,
        alias="inStock",
        description="True when the product is in stock, false when it is not, or null when not reported.",
    )
    is_sponsored: bool | None = Field(
        default=None,
        alias="isSponsored",
        description="True when the result is a sponsored placement.",
    )
    item_id: str = Field(
        alias="itemId",
        description="Walmart US item id (usItemId), the number in a walmart.com/ip/ URL; use the product URL with the Walmart Product or Walmart Reviews SKU. Populated whenever the provider has data for the entity.",
    )
    list_price: float | None = Field(
        default=None,
        alias="listPrice",
        description='Pre-discount "was" price when the product is on sale, or null when it is not discounted.',
    )
    position: int | None = Field(
        default=None, description="1-based position of the result in this page."
    )
    price: float | None = Field(
        default=None,
        description="Current price in USD as a number, or null when the result shows no current price. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    rating: float | None = Field(
        default=None,
        description="Average customer rating, 0-5, or null when the product is unrated.",
    )
    reviews_count: int | None = Field(
        default=None,
        alias="reviewsCount",
        description="Number of customer ratings, or null when the product has none.",
    )
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="Identifier of the seller fulfilling the shown offer.",
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="Name of the seller fulfilling the shown offer.",
    )
    title: str = Field(
        description="Product title. Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None,
        description="Walmart product page URL with tracking query parameters removed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class WalmartSellerData(BaseModel):
    items: list[WalmartSellerItem] = Field(
        description="Seller records (one per requested seller id). Populated whenever the provider has data for the entity."
    )


class WalmartSellerItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    about: str | None = Field(
        default=None, description="What the seller writes about itself."
    )
    address: str | None = Field(
        default=None, description="First line of the business's street address."
    )
    address2: str | None = Field(
        default=None,
        description="Second line of the business's street address (building, district), or null when it has none or the source does not report it.",
    )
    city: str | None = Field(default=None, description="City of the business.")
    country: str | None = Field(
        default=None, description="Two-letter country code of the business."
    )
    email: str | None = Field(
        default=None,
        description="The business's email as the storefront publishes it, or null when the serving source does not report it.",
    )
    image: str | None = Field(default=None, description="The seller's logo.")
    legal_name: str | None = Field(
        default=None,
        alias="legalName",
        description="The business's registered name, as Walmart publishes it.",
    )
    name: str = Field(
        description="The name the seller trades under on Walmart. Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(
        default=None,
        description="The business's phone number as the storefront publishes it, or null when the serving source does not report it.",
    )
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="Postal code of the business."
    )
    rating: float | None = Field(
        default=None, description="The seller's average rating, out of 5."
    )
    ratings_count: int | None = Field(
        default=None,
        alias="ratingsCount",
        description="Ratings the seller has received.",
    )
    seller_id: str = Field(
        alias="sellerId",
        description="Walmart's id of the seller: the number in its storefront address. Populated whenever the provider has data for the entity.",
    )
    seller_key: str | None = Field(
        default=None,
        alias="sellerKey",
        description="Walmart's other id of the seller, the one Walmart Product returns as the seller id.",
    )
    state: str | None = Field(
        default=None, description="State or region of the business."
    )
    status: str | None = Field(
        default=None,
        description="Walmart's status for the seller account (e.g. ACTIVE).",
    )
    url: str = Field(
        description="The seller's storefront on walmart.com. Populated whenever the provider has data for the entity."
    )


class WalmartSellerProductsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[WalmartSellerProductsItem] = Field(
        description="Products the seller sells on Walmart. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of products, or null when this is the last page. Pass it back as cursor to continue.",
    )


class WalmartSellerProductsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str | None = Field(
        default=None, description="ISO currency code of the price."
    )
    image: str | None = Field(default=None, description="Main product image.")
    in_stock: bool | None = Field(
        default=None,
        alias="inStock",
        description="True when the product can be bought now.",
    )
    item_id: str = Field(
        alias="itemId",
        description="Walmart item id (the number in the product URL). Populated whenever the provider has data for the entity.",
    )
    price: float | None = Field(default=None, description="Current price.")
    rating: float | None = Field(
        default=None, description="Average star rating, out of 5."
    )
    reviews_count: int | None = Field(
        default=None, alias="reviewsCount", description="Reviews the product has."
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="The seller's name as Walmart shows it.",
    )
    title: str = Field(
        description="Product title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Product page URL. Populated whenever the provider has data for the entity."
    )
    was_price: float | None = Field(
        default=None,
        alias="wasPrice",
        description="Struck-through earlier price, when shown.",
    )


class WalmartStoreData(BaseModel):
    items: list[WalmartStoreItem] = Field(
        description="Store records (one per requested store number). Populated whenever the provider has data for the entity."
    )


class WalmartStoreItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(default=None, description="Street address.")
    city: str | None = Field(default=None, description="City.")
    country: str | None = Field(default=None, description="Two-letter country code.")
    format: str | None = Field(
        default=None,
        description="The store format (e.g. Walmart Supercenter, Neighborhood Market).",
    )
    hours: list[WalmartStoreHour] | None = Field(
        default=None,
        description="Regular opening hours by day of the week, or null when the serving source does not report them.",
    )
    latitude: float | None = Field(default=None, description="Latitude.")
    longitude: float | None = Field(default=None, description="Longitude.")
    name: str = Field(
        description="The store's name (e.g. Mountain View Supercenter). Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(default=None, description="The store's phone number.")
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="ZIP code."
    )
    state: str | None = Field(default=None, description="Two-letter state code.")
    store_id: str = Field(
        alias="storeId",
        description="Walmart's store number. Populated whenever the provider has data for the entity.",
    )
    url: str = Field(
        description="The store's page on walmart.com. Populated whenever the provider has data for the entity."
    )


class WalmartStoreHour(BaseModel):
    model_config = ConfigDict(extra="allow")

    close: str | None = Field(
        default=None, description="Closing time, 24-hour HH:MM local."
    )
    closed: bool | None = Field(
        default=None, description="True when the store is closed that day."
    )
    day: str | None = Field(default=None, description="Day of the week.")
    open: str | None = Field(
        default=None, description="Opening time, 24-hour HH:MM local."
    )


class WalmartNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartProductInput],
    ) -> RunResult[WalmartProductData]:
        """Walmart Product

        Fetch a Walmart product page by URL and get full product details (title,
        price, availability, ratings, images, and specs) in one normalized response.

        Example:
            res = client.walmart.product(url="https://www.walmart.com/ip/Apple-AirPods-Pro-2/5689919121")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.product", dict(input), options
        )
        return parse_run_result(raw, WalmartProductData)

    def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartReviewsInput],
    ) -> RunResult[WalmartReviewsData]:
        """Walmart Reviews

        Pull a page of 10 customer reviews for any Walmart product by URL, newest
        first or by relevance, helpfulness, or rating: rating, title, text, date and
        reviewer, plus the verified-purchase badge and helpful votes where the
        source has them (name them in requireFields to get them).

        Example:
            res = client.walmart.reviews(url="https://www.walmart.com/ip/Apple-AirPods-Pro-2/5689919121")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.reviews", dict(input), options
        )
        return parse_run_result(raw, WalmartReviewsData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSearchInput],
    ) -> RunResult[WalmartSearchData]:
        """Walmart Search

        Search Walmart by keyword with optional sort, price-range, facet, and page
        filters and get title, price, rating, seller, and availability for each
        product in one normalized response.

        Example:
            res = client.walmart.search(query="airpods")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.search", dict(input), options
        )
        return parse_run_result(raw, WalmartSearchData)

    def seller(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSellerInput],
    ) -> RunResult[WalmartSellerData]:
        """Walmart Seller

        Look up one Walmart Marketplace seller by its seller id and get the business
        name, registered name, about text, logo, the email, phone and address its
        storefront publishes, its rating and rating count, in one normalized
        response.

        Example:
            res = client.walmart.seller(sellerId="101074895")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.seller", dict(input), options
        )
        return parse_run_result(raw, WalmartSellerData)

    def seller_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSellerProductsInput],
    ) -> RunResult[WalmartSellerProductsData]:
        """Walmart Seller Products

        List the products one Walmart Marketplace seller sells, by seller id, about
        40 a page: each product's item id, title, link, price and earlier price,
        rating, reviews count, stock and image.

        Example:
            res = client.walmart.seller_products(sellerId="101074895")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.seller_products", dict(input), options
        )
        return parse_run_result(raw, WalmartSellerProductsData)

    def iter_seller_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSellerProductsInput],
    ) -> Paginator[WalmartSellerProductsItem, WalmartSellerProductsData]:
        """Iterate Walmart Seller Products results, following pagination cursors.

        Yields validated `WalmartSellerProductsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "walmart.seller_products",
            dict(input),
            "items",
            item_model=WalmartSellerProductsItem,
            data_model=WalmartSellerProductsData,
            bare=False,
            options=options,
        )

    def store(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartStoreInput],
    ) -> RunResult[WalmartStoreData]:
        """Walmart Store

        Look up one physical Walmart store by its store number and get its name,
        format, phone, street address, coordinates and weekly opening hours, in one
        normalized response.

        Example:
            res = client.walmart.store(storeId="2280")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.store", dict(input), options
        )
        return parse_run_result(raw, WalmartStoreData)


class AsyncWalmartNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartProductInput],
    ) -> RunResult[WalmartProductData]:
        """Walmart Product

        Fetch a Walmart product page by URL and get full product details (title,
        price, availability, ratings, images, and specs) in one normalized response.

        Example:
            res = client.walmart.product(url="https://www.walmart.com/ip/Apple-AirPods-Pro-2/5689919121")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.product", dict(input), options
        )
        return parse_run_result(raw, WalmartProductData)

    async def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartReviewsInput],
    ) -> RunResult[WalmartReviewsData]:
        """Walmart Reviews

        Pull a page of 10 customer reviews for any Walmart product by URL, newest
        first or by relevance, helpfulness, or rating: rating, title, text, date and
        reviewer, plus the verified-purchase badge and helpful votes where the
        source has them (name them in requireFields to get them).

        Example:
            res = client.walmart.reviews(url="https://www.walmart.com/ip/Apple-AirPods-Pro-2/5689919121")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.reviews", dict(input), options
        )
        return parse_run_result(raw, WalmartReviewsData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSearchInput],
    ) -> RunResult[WalmartSearchData]:
        """Walmart Search

        Search Walmart by keyword with optional sort, price-range, facet, and page
        filters and get title, price, rating, seller, and availability for each
        product in one normalized response.

        Example:
            res = client.walmart.search(query="airpods")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.search", dict(input), options
        )
        return parse_run_result(raw, WalmartSearchData)

    async def seller(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSellerInput],
    ) -> RunResult[WalmartSellerData]:
        """Walmart Seller

        Look up one Walmart Marketplace seller by its seller id and get the business
        name, registered name, about text, logo, the email, phone and address its
        storefront publishes, its rating and rating count, in one normalized
        response.

        Example:
            res = client.walmart.seller(sellerId="101074895")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.seller", dict(input), options
        )
        return parse_run_result(raw, WalmartSellerData)

    async def seller_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSellerProductsInput],
    ) -> RunResult[WalmartSellerProductsData]:
        """Walmart Seller Products

        List the products one Walmart Marketplace seller sells, by seller id, about
        40 a page: each product's item id, title, link, price and earlier price,
        rating, reviews count, stock and image.

        Example:
            res = client.walmart.seller_products(sellerId="101074895")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.seller_products", dict(input), options
        )
        return parse_run_result(raw, WalmartSellerProductsData)

    def iter_seller_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartSellerProductsInput],
    ) -> AsyncPaginator[WalmartSellerProductsItem, WalmartSellerProductsData]:
        """Iterate Walmart Seller Products results, following pagination cursors.

        Yields validated `WalmartSellerProductsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "walmart.seller_products",
            dict(input),
            "items",
            item_model=WalmartSellerProductsItem,
            data_model=WalmartSellerProductsData,
            bare=False,
            options=options,
        )

    async def store(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WalmartStoreInput],
    ) -> RunResult[WalmartStoreData]:
        """Walmart Store

        Look up one physical Walmart store by its store number and get its name,
        format, phone, street address, coordinates and weekly opening hours, in one
        normalized response.

        Example:
            res = client.walmart.store(storeId="2280")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "walmart.store", dict(input), options
        )
        return parse_run_result(raw, WalmartStoreData)
