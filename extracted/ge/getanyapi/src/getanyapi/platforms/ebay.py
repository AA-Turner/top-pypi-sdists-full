# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the ebay platform."""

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


class EbayAcceptedOffersInput(TypedDict, total=False):
    """Input for eBay Accepted Offer Prices."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    condition: NotRequired[Literal["any", "new", "used"]]
    """Item condition filter (e.g. used). Default: any."""
    endDate: NotRequired[str]
    """Last sale day to include, as YYYY-MM-DD (e.g. 2026-10-31)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of sales to return (1-240, default 240). It is also the page size when you send page. Sales without a listing title or image are left out, so a page can hold fewer. Range: 1 to 240. Default: 240."""
    maxPrice: NotRequired[float]
    """Optional maximum price paid, in USD (e.g. 2000). It trims the returned page; it does not search all history for sales at that price. Minimum: 0."""
    minPrice: NotRequired[float]
    """Optional minimum price paid, in USD (e.g. 200). It trims the returned page; it does not search all history for sales at that price. Minimum: 0."""
    page: NotRequired[int]
    """1-based results page (e.g. 2); leave it out for the first page. Use with hasMore in the output to paginate, and keep query, dates, filters, and limit the same while walking pages, because limit sets the page size. Paging needs a limit of at least 10. Minimum: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword for completed eBay sales (e.g. Gibson Les Paul Standard 60s)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    startDate: NotRequired[str]
    """First sale day to include, as YYYY-MM-DD (e.g. 2026-10-01). History is available back to December 2023. With neither date set, the last 90 days are searched."""


class EbayProductInput(TypedDict, total=False):
    """Input for eBay Product."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["productId", "subtitle", "updatedUtc", "watchers"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `watchers`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a listing that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full eBay listing URL (e.g. https://www.ebay.com/itm/133576802017). The marketplace is taken from the host, so an ebay.co.uk or ebay.de URL returns that site's listing and currency. Item ids come back on every row of ebay.search and ebay.sold_listings."""


class EbayProductFullInput(TypedDict, total=False):
    """Input for eBay Product Full."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["countryCode"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `countryCode`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a listing that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full eBay listing URL (e.g. https://www.ebay.com/itm/133576802017). Works on ended and sold listings as well as live ones, so it composes with ebay.sold_listings: pull the comps cheaply, then enrich the few you care about."""


class EbayProductReviewsInput(TypedDict, total=False):
    """Input for eBay Product Reviews."""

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
    productId: Required[str]
    """eBay catalog product id (ePID), the number in https://www.ebay.com/p/<productId>, e.g. 19040936896. eBay Product returns it for a listing tied to a catalog product."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class EbaySearchInput(TypedDict, total=False):
    """Input for eBay Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    condition: NotRequired[
        list[Literal["new", "open_box", "refurbished", "used", "for_parts"]]
    ]
    """Filter by one or more item conditions; omit for all conditions (e.g. ["new", "open_box"])."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1 to 25, default 25). Range: 1 to 25."""
    listingType: NotRequired[Literal["all", "auction", "buy_it_now"]]
    """Restrict to a listing format; omit or use all for both (e.g. buy_it_now for fixed-price only)."""
    maxPrice: NotRequired[int]
    """Optional maximum item price in USD. Minimum: 0."""
    minPrice: NotRequired[int]
    """Optional minimum item price in USD. Minimum: 0."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keywords, e.g. "nintendo switch" or "vintage levis 501"."""
    requireFields: NotRequired[
        list[
            Literal[
                "listingType",
                "sellerFeedbackCount",
                "sellerFeedbackPercent",
                "sellerName",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `sellerName`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a listing that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sort: NotRequired[
        Literal[
            "best_match", "ending_soonest", "newly_listed", "price_low", "price_high"
        ]
    ]
    """Result sort order; omit for eBay's Best Match (e.g. price_low sorts by lowest price plus shipping first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class EbaySellerInput(TypedDict, total=False):
    """Input for eBay Seller."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "description",
                "feedbackScore",
                "isBusiness",
                "location",
                "memberSinceUtc",
                "negativeLast12Months",
                "neutralLast12Months",
                "positiveLast12Months",
                "topRated",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `feedbackScore`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """eBay seller username, as in https://www.ebay.com/usr/<username>, e.g. musicmagpie. eBay Search and eBay Product return it as sellerName."""


class EbaySellerFeedbackInput(TypedDict, total=False):
    """Input for eBay Seller Feedback."""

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
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """eBay seller username, as in https://www.ebay.com/usr/<username>, e.g. musicmagpie. eBay Search and eBay Product return it as sellerName."""


class EbaySellerListingsInput(TypedDict, total=False):
    """Input for eBay Seller Listings."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """1-based page of the seller's listings, 60 a page. Each page is billed as one request. Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """eBay seller username, as in https://www.ebay.com/usr/<username>, e.g. musicmagpie. eBay Search and eBay Product return it as sellerName."""


class EbaySoldListingsInput(TypedDict, total=False):
    """Input for eBay Sold Listings."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryId: NotRequired[str]
    """Optional numeric eBay category id to search within (e.g. 9355 for Cell Phones & Smartphones, 9394 for Cell Phone Accessories)."""
    condition: NotRequired[Literal["any", "new", "used"]]
    """Item condition filter (e.g. used). Default: any."""
    endDate: NotRequired[str]
    """Only return listings sold on or before this date, inclusive, in YYYY-MM-DD format (e.g. 2026-09-15). This bound is applied to each page after it is fetched, so a page can hold fewer than limit listings, or none, while hasMore is still true: keep requesting the next page until hasMore is false."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-60, default 60). Range: 1 to 60. Default: 60."""
    listingType: NotRequired[Literal["all", "auction", "buy_it_now"]]
    """Restrict to a listing format; omit or use all for both (e.g. auction for auction sales only)."""
    maxPrice: NotRequired[float]
    """Optional maximum sold price in the site currency (e.g. 500). Minimum: 0."""
    minPrice: NotRequired[float]
    """Optional minimum sold price in the site currency (e.g. 200). Minimum: 0."""
    page: NotRequired[int]
    """1-based results page. Use with hasMore in the output to paginate, and keep query, filters, and limit the same while walking pages, because limit sets the page size. Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword for sold items (e.g. iphone 13 pro)."""
    seller: NotRequired[str]
    """Only this eBay seller's sold listings (eBay username)."""
    site: NotRequired[Literal["ebay.com"]]
    """eBay country site to search. Sold-listing coverage is currently US only. Default: ebay.com."""
    sort: NotRequired[Literal["ended_recently", "price_low", "price_high"]]
    """Result sort order; omitted means ended_recently (e.g. price_high sorts by highest sold price plus shipping first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    startDate: NotRequired[str]
    """Only return listings sold on or after this date, inclusive, in YYYY-MM-DD format (e.g. 2026-09-01)."""


class EbaySoldListingsFullInput(TypedDict, total=False):
    """Input for eBay Sold Listings Full."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryId: NotRequired[str]
    """Optional numeric eBay category id to search within (e.g. 9355 for Cell Phones & Smartphones, 9394 for Cell Phone Accessories)."""
    condition: NotRequired[Literal["any", "new", "used"]]
    """Item condition filter (e.g. used). Default: any."""
    endDate: NotRequired[str]
    """Only return listings sold on or before this date, inclusive, in YYYY-MM-DD format (e.g. 2026-09-15). This bound is applied to each page after it is fetched, so a page can hold fewer than limit listings, or none, while hasMore is still true: keep requesting the next page until hasMore is false."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of sold listings to return with their details (1-60, default 20). You pay per listing whose details came back, and a larger limit takes longer. Range: 1 to 60. Default: 20."""
    listingType: NotRequired[Literal["all", "auction", "buy_it_now"]]
    """Restrict to a listing format; omit or use all for both (e.g. auction for auction sales only)."""
    maxPrice: NotRequired[float]
    """Optional maximum sold price in the site currency (e.g. 500). Minimum: 0."""
    minPrice: NotRequired[float]
    """Optional minimum sold price in the site currency (e.g. 200). Minimum: 0."""
    page: NotRequired[int]
    """1-based results page. Use with hasMore in the output to paginate, and keep query, filters, and limit the same while walking pages, because limit sets the page size. Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword for sold items (e.g. iphone 13 pro)."""
    seller: NotRequired[str]
    """Only this eBay seller's sold listings (eBay username)."""
    site: NotRequired[Literal["ebay.com"]]
    """eBay country site to search. Sold-listing coverage is currently US only. Default: ebay.com."""
    sort: NotRequired[Literal["ended_recently", "price_low", "price_high"]]
    """Result sort order; omitted means ended_recently (e.g. price_high sorts by highest sold price plus shipping first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    startDate: NotRequired[str]
    """Only return listings sold on or after this date, inclusive, in YYYY-MM-DD format (e.g. 2026-09-01)."""


class EbaySoldListingsThinInput(TypedDict, total=False):
    """Input for eBay Sold Listings (Basic)."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    condition: NotRequired[Literal["any", "new", "used"]]
    """Item condition filter (e.g. used). Default: any."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-60, default 25). Range: 1 to 60. Default: 25."""
    listingType: NotRequired[Literal["all", "auction", "buy_it_now"]]
    """Restrict to a listing format; omit or use all for both (e.g. auction for auction sales only)."""
    maxPrice: NotRequired[float]
    """Optional maximum sold price in the site currency (e.g. 500). Minimum: 0."""
    minPrice: NotRequired[float]
    """Optional minimum sold price in the site currency (e.g. 200). Minimum: 0."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword for sold items (e.g. iphone 13 pro)."""
    site: NotRequired[Literal["ebay.com"]]
    """eBay country site to search. Sold-listing coverage is currently US only. Default: ebay.com."""
    sort: NotRequired[Literal["ended_recently", "price_low", "price_high"]]
    """Result sort order; omitted means ended_recently (e.g. price_high sorts by highest sold price plus shipping first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class EbayAcceptedOffersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool | None = Field(
        default=None,
        alias="hasMore",
        description="True when another results page exists. A page can be short or empty while this is still true, because sales without a title or image and sales outside minPrice or maxPrice are left out; request page + 1 with the same inputs to continue. Paging needs a limit of at least 10, so with a smaller limit treat hasMore as a hint to search again with a larger limit.",
    )
    items: list[EbayAcceptedOffersItem] = Field(
        description="Completed eBay sales, newest first: title, the price the buyer actually paid, sale date, units sold where reported, shipping, format, and item URL. Populated whenever the provider has data for the entity."
    )


class EbayAcceptedOffersItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    best_offer_accepted: bool | None = Field(
        default=None,
        alias="bestOfferAccepted",
        description="True when the sale was identified as a Best Offer the seller accepted, so soldPrice is the accepted offer (on a multi-unit listing, the rounded average paid per unit). Auctions are never Best Offers, so it is true only on fixed-price sales. False when it was not identified as one, which does not prove a full-price sale; sales from the last few hours are often not flagged yet. Absent when it could not be determined: on busy searches some older date windows come back with no Best Offer flag at all.",
    )
    bid_count: int | None = Field(
        default=None,
        alias="bidCount",
        description="Number of bids the listing received, for auction sales.",
    )
    condition: str | None = Field(
        default=None,
        description="Item condition (new or used), returned only when the request filtered by condition.",
    )
    image: str = Field(
        description="Primary listing image URL. Populated whenever the provider has data for the entity."
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Sale format: Auction or Fixed price.",
    )
    shipping_cost: str | None = Field(
        default=None,
        alias="shippingCost",
        description='Shipping the buyer paid, in USD (e.g. "$18"; "$0" is free shipping).',
    )
    sold_currency: str | None = Field(
        default=None,
        alias="soldCurrency",
        description="ISO currency code of the price paid (USD).",
    )
    sold_price: float | None = Field(
        default=None,
        alias="soldPrice",
        description="Price the buyer actually paid, in USD. On a Best Offer sale this is the accepted offer where available; when a listing sold more than one unit it is the average per unit (see unitsSold and totalSales, where reported).",
    )
    sold_utc: float | None = Field(
        default=None,
        alias="soldUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    title: str = Field(
        description="Listing title as it appeared on eBay. Populated whenever the provider has data for the entity."
    )
    total_sales: float | None = Field(
        default=None,
        alias="totalSales",
        description="Total paid across all units sold, in USD, as the listing reported it. soldPrice is this total divided by unitsSold, rounded, so their product can differ slightly. Absent when eBay did not report it for this sale.",
    )
    units_sold: int | None = Field(
        default=None,
        alias="unitsSold",
        description="Units sold in this sale; above 1 for a multi-unit listing. Absent when eBay did not report it for this sale.",
    )
    url: str = Field(
        description="Canonical listing URL. Populated whenever the provider has data for the entity."
    )


class EbayProductData(BaseModel):
    items: list[EbayProductItem] = Field(
        description="Listing detail record (one element, for the requested listing URL). Populated whenever the provider has data for the entity."
    )


class EbayProductItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    availability: str | None = Field(
        default=None,
        description="Stock state as eBay reports it (e.g. InStock, OutOfStock).",
    )
    best_offer_enabled: bool | None = Field(
        default=None,
        alias="bestOfferEnabled",
        description="True when the seller accepts Best Offer on this listing.",
    )
    bid_count: int | None = Field(
        default=None,
        alias="bidCount",
        description="Bids placed so far, for auction listings.",
    )
    brand: str | None = Field(
        default=None, description="Brand as listed, when the seller filled it in."
    )
    categories: list[str] | None = Field(
        default=None, description="eBay category path the listing sits in."
    )
    condition: str | None = Field(
        default=None,
        description="Item condition as listed (e.g. New, Used). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    currency: str | None = Field(
        default=None, description="ISO currency code of the price (e.g. USD, GBP)."
    )
    ends_utc: float | None = Field(
        default=None,
        alias="endsUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    free_shipping: bool | None = Field(
        default=None,
        alias="freeShipping",
        description="True when the listing ships free.",
    )
    gtin: str | None = Field(
        default=None, description="Global Trade Item Number (UPC/EAN) as listed."
    )
    image: str | None = Field(
        default=None,
        description="Primary listing image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    images: list[EbayProductImage] | None = Field(
        default=None, description="All listing images, primary first."
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    item_location: str | None = Field(
        default=None,
        alias="itemLocation",
        description="Where the item ships from, as displayed (e.g. Brooklyn, New York, United States).",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Sale format (e.g. Buy It Now, Auction).",
    )
    model: str | None = Field(
        default=None, description="Model as listed, when the seller filled it in."
    )
    mpn: str | None = Field(
        default=None,
        description='Manufacturer part number as listed. eBay sellers frequently set this to the literal "Does Not Apply"; ebay.product_full returns the full item-specifics table instead.',
    )
    price: float | None = Field(
        default=None,
        description="Current asking price, or the current bid on a live auction, in the site currency. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_id: str | None = Field(
        default=None,
        alias="productId",
        description="eBay catalog product identifier the listing is matched to.",
    )
    quantity_available: int | None = Field(
        default=None,
        alias="quantityAvailable",
        description="Units the seller still has available, when the listing shows a quantity.",
    )
    quantity_sold: int | None = Field(
        default=None,
        alias="quantitySold",
        description="Units sold on this listing, when eBay shows a sold count.",
    )
    returns_accepted: bool | None = Field(
        default=None,
        alias="returnsAccepted",
        description="True when the seller accepts returns.",
    )
    seller_feedback_count: int | None = Field(
        default=None,
        alias="sellerFeedbackCount",
        description="Seller's lifetime feedback count.",
    )
    seller_feedback_percent: float | None = Field(
        default=None,
        alias="sellerFeedbackPercent",
        description="Seller's positive-feedback percentage.",
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="Seller's eBay username, or the store's display name when the seller runs an eBay Store. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_url: str | None = Field(
        default=None,
        alias="sellerUrl",
        description="Seller's eBay store or listings page.",
    )
    shipping_cost: float | None = Field(
        default=None,
        alias="shippingCost",
        description="Shipping cost to the default destination as a numeric amount; absent when eBay quotes no flat cost.",
    )
    subtitle: str | None = Field(
        default=None, description="Seller subtitle shown under the listing title."
    )
    title: str = Field(
        description="Listing title as it appears on eBay. Populated whenever the provider has data for the entity."
    )
    updated_utc: float | None = Field(
        default=None,
        alias="updatedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the listing was last modified.",
    )
    url: str = Field(
        description="Canonical listing URL (tracking query params stripped). Populated whenever the provider has data for the entity."
    )
    watchers: int | None = Field(
        default=None,
        description="Number of shoppers watching the listing, when eBay shows it.",
    )


class EbayProductImage(BaseModel):
    model_config = ConfigDict(extra="allow")

    height: int | None = Field(default=None, description="Image height in pixels.")
    url: str | None = Field(default=None, description="Image URL.")
    width: int | None = Field(default=None, description="Image width in pixels.")


class EbayProductFullData(BaseModel):
    items: list[EbayProductFullItem] = Field(
        description="Listing detail record with the full item-specifics table (one element, for the requested listing URL). Populated whenever the provider has data for the entity."
    )


class EbayProductFullItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    availability: str | None = Field(
        default=None,
        description="Stock state as eBay reports it (e.g. in_stock, out_of_stock).",
    )
    brand: str | None = Field(
        default=None, description="Brand as listed, when the seller filled it in."
    )
    category: str | None = Field(
        default=None,
        description='Full category path, e.g. "Electronics>Cell Phones & Accessories>Cell Phones & Smartphones".',
    )
    condition: str | None = Field(
        default=None,
        description="Item condition as listed (e.g. New, Used). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO country code of the eBay marketplace the listing is on, or null when the serving source does not report it.",
    )
    currency: str | None = Field(
        default=None, description="ISO currency code of the price (e.g. USD, GBP)."
    )
    description: str | None = Field(
        default=None,
        description="The seller's own listing description, as plain text. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    gtin: str | None = Field(
        default=None, description="Global Trade Item Number (UPC/EAN) as listed."
    )
    image: str | None = Field(
        default=None,
        description="Primary listing image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    images: list[str] | None = Field(
        default=None,
        description="All listing image URLs, primary first. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    item_location: str | None = Field(
        default=None,
        alias="itemLocation",
        description="Where the item ships from, as displayed (e.g. Brooklyn, New York, United States).",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Sale format (e.g. Buy It Now, Auction, Buy It Now + Best Offer).",
    )
    price: float | None = Field(
        default=None,
        description="Current effective price in the site currency: the discounted price when the seller is running a sale, otherwise the asking price. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    quantity_available: int | None = Field(
        default=None,
        alias="quantityAvailable",
        description="Units the seller still has available, when the listing shows a quantity.",
    )
    quantity_sold: int | None = Field(
        default=None,
        alias="quantitySold",
        description="Units sold on this listing, when eBay shows a sold count.",
    )
    return_window: int | None = Field(
        default=None,
        alias="returnWindow",
        description="Days the buyer has to return the item, when the seller accepts returns.",
    )
    seller_feedback_count: int | None = Field(
        default=None,
        alias="sellerFeedbackCount",
        description="Seller's lifetime feedback count.",
    )
    seller_feedback_percent: float | None = Field(
        default=None,
        alias="sellerFeedbackPercent",
        description="Seller's positive-feedback percentage.",
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="Seller's eBay username, or the store's display name when the seller runs an eBay Store. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_url: str | None = Field(
        default=None,
        alias="sellerUrl",
        description="Seller's eBay store or listings page.",
    )
    specifications: list[EbayProductFullSpecification] | None = Field(
        default=None,
        description="The listing's item-specifics table, as the seller filled it in. This is where MPN, Model, Storage Capacity, Compatible Brand and every other per-category attribute lives; the set of names varies by category. eBay's boilerplate condition blurb is removed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Listing title as it appears on eBay. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical listing URL (tracking query params stripped). Populated whenever the provider has data for the entity."
    )


class EbayProductFullSpecification(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str | None = Field(
        default=None,
        description="Attribute name as eBay labels it (e.g. MPN, Storage Capacity).",
    )
    value: str | None = Field(
        default=None, description="Attribute value as the seller entered it."
    )


class EbayProductReviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[EbayProductReviewsItem] = Field(
        description="Buyer reviews of the product. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of reviews, or null when this is the last page. Pass it back as cursor to continue.",
    )
    rating: float | None = Field(
        default=None, description="Average star rating, out of 5."
    )
    rating_distribution: EbayProductReviewsRatingDistribution | None = Field(
        default=None,
        alias="ratingDistribution",
        description='Ratings at each star level, keyed "1" to "5".',
    )
    total_ratings: int | None = Field(
        default=None,
        alias="totalRatings",
        description="Star ratings the product has in all.",
    )
    total_reviews: int | None = Field(
        default=None,
        alias="totalReviews",
        description="Written reviews the product has in all.",
    )


class EbayProductReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    condition: str | None = Field(
        default=None,
        description="The condition the reviewer bought (new, pre-owned, ...), when shown.",
    )
    created_utc: int | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. eBay shows only the day a review was written, so this is midnight UTC of that day.",
    )
    helpful_votes: int | None = Field(
        default=None, alias="helpfulVotes", description="Readers who marked it helpful."
    )
    rating: float = Field(
        description="Stars given, 1 to 5. Populated whenever the provider has data for the entity."
    )
    review_id: str = Field(
        alias="reviewId",
        description="eBay's id of the review. Populated whenever the provider has data for the entity.",
    )
    reviewer: str | None = Field(
        default=None, description="The reviewer's eBay username."
    )
    sold_by: str | None = Field(
        default=None,
        alias="soldBy",
        description="The eBay seller the reviewer bought from, when shown.",
    )
    text: str | None = Field(default=None, description="The review text.")
    title: str | None = Field(default=None, description="The review's headline.")
    unhelpful_votes: int | None = Field(
        default=None,
        alias="unhelpfulVotes",
        description="Readers who marked it not helpful.",
    )
    verified_purchase: bool | None = Field(
        default=None,
        alias="verifiedPurchase",
        description="True when eBay marks it a verified purchase.",
    )


class EbayProductReviewsRatingDistribution(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    field_1: int | None = Field(default=None, alias="1")
    field_2: int | None = Field(default=None, alias="2")
    field_3: int | None = Field(default=None, alias="3")
    field_4: int | None = Field(default=None, alias="4")
    field_5: int | None = Field(default=None, alias="5")


class EbaySearchData(BaseModel):
    items: list[EbaySearchItem] = Field(
        description="Listing records: title, price, condition, shipping cost, seller info, image, and item URL. Populated whenever the provider has data for the entity."
    )


class EbaySearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bid_count: int | None = Field(
        default=None,
        alias="bidCount",
        description="Bids placed so far, for auction listings.",
    )
    condition: str | None = None
    currency: str | None = Field(
        default=None, description="ISO currency code of the price (e.g. USD)."
    )
    image: str | None = Field(
        default=None,
        description="Primary listing image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Auction, FixedPrice, etc. Null when the serving source does not publish the listing format.",
    )
    price: float | None = Field(default=None, description="Listing price.")
    seller_feedback_count: float | None = Field(
        default=None,
        alias="sellerFeedbackCount",
        description="Seller's lifetime feedback count, or null when the serving source does not publish it.",
    )
    seller_feedback_percent: float | None = Field(
        default=None,
        alias="sellerFeedbackPercent",
        description="Seller positive-feedback percentage, or null when the serving source does not publish it.",
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="Seller username, or null when the serving source does not publish the seller.",
    )
    shipping_cost: str | None = Field(
        default=None,
        alias="shippingCost",
        description="Shipping cost or free-delivery label.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class EbaySellerData(BaseModel):
    items: list[EbaySellerItem] = Field(
        description="Seller profile records (one per requested username). Populated whenever the provider has data for the entity."
    )


class EbaySellerItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    description: str | None = Field(
        default=None,
        description="What the seller writes about itself on its store page, or null.",
    )
    feedback_score: int | None = Field(
        default=None,
        alias="feedbackScore",
        description="The seller's lifetime feedback score, or null when the serving source does not report it.",
    )
    followers: int | None = Field(
        default=None,
        description="People following the seller, as eBay shows it: rounded where eBay rounds it (505K is 505000).",
    )
    is_business: bool | None = Field(
        default=None,
        alias="isBusiness",
        description="True for a registered business seller, or null when the serving source does not report it.",
    )
    items_sold: int | None = Field(
        default=None,
        alias="itemsSold",
        description="Items the seller has sold, as eBay shows it: rounded where eBay rounds it (52.1M is 52100000).",
    )
    location: str | None = Field(
        default=None,
        description="The country the seller is registered in, or null when the serving source does not report it.",
    )
    member_since_utc: int | None = Field(
        default=None,
        alias="memberSinceUtc",
        description="When the seller joined eBay. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null when the serving source does not report it.",
    )
    negative_last12_months: int | None = Field(
        default=None,
        alias="negativeLast12Months",
        description="Negative ratings received in the last 12 months, or null when the serving source does not report it.",
    )
    neutral_last12_months: int | None = Field(
        default=None,
        alias="neutralLast12Months",
        description="Neutral ratings received in the last 12 months, or null when the serving source does not report it.",
    )
    positive_last12_months: int | None = Field(
        default=None,
        alias="positiveLast12Months",
        description="Positive ratings received in the last 12 months, or null when the serving source does not report it.",
    )
    positive_percent: float | None = Field(
        default=None,
        alias="positivePercent",
        description="Positive feedback over the last 12 months, as a percentage (99.5 means 99.5%). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    store_name: str | None = Field(
        default=None,
        alias="storeName",
        description="The seller's eBay Store name, or null when the seller has no store.",
    )
    store_url: str | None = Field(
        default=None,
        alias="storeUrl",
        description="The seller's eBay Store page, or null when the seller has no store.",
    )
    top_rated: bool | None = Field(
        default=None,
        alias="topRated",
        description="True when eBay shows the seller as Top Rated, or null when the serving source does not report it.",
    )
    url: str = Field(
        description="The seller's eBay profile page. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The seller's eBay username. Populated whenever the provider has data for the entity."
    )


class EbaySellerFeedbackData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    accurate_description_rating: float | None = Field(
        default=None,
        alias="accurateDescriptionRating",
        description="Detailed seller rating for accurate description, out of 5.",
    )
    communication_rating: float | None = Field(
        default=None,
        alias="communicationRating",
        description="Detailed seller rating for communication, out of 5.",
    )
    items: list[EbaySellerFeedbackItem] = Field(
        description="Feedback entries the seller received, newest first. Populated whenever the provider has data for the entity."
    )
    negative_last12_months: int | None = Field(
        default=None,
        alias="negativeLast12Months",
        description="Negative ratings in the last 12 months.",
    )
    negative_last6_months: int | None = Field(
        default=None,
        alias="negativeLast6Months",
        description="Negative ratings in the last 6 months.",
    )
    negative_last_month: int | None = Field(
        default=None,
        alias="negativeLastMonth",
        description="Negative ratings in the last month.",
    )
    neutral_last12_months: int | None = Field(
        default=None,
        alias="neutralLast12Months",
        description="Neutral ratings in the last 12 months.",
    )
    neutral_last6_months: int | None = Field(
        default=None,
        alias="neutralLast6Months",
        description="Neutral ratings in the last 6 months.",
    )
    neutral_last_month: int | None = Field(
        default=None,
        alias="neutralLastMonth",
        description="Neutral ratings in the last month.",
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of feedback, or null when this is the last page. Pass it back as cursor to continue.",
    )
    positive_last12_months: int | None = Field(
        default=None,
        alias="positiveLast12Months",
        description="Positive ratings in the last 12 months.",
    )
    positive_last6_months: int | None = Field(
        default=None,
        alias="positiveLast6Months",
        description="Positive ratings in the last 6 months.",
    )
    positive_last_month: int | None = Field(
        default=None,
        alias="positiveLastMonth",
        description="Positive ratings in the last month.",
    )
    shipping_cost_rating: float | None = Field(
        default=None,
        alias="shippingCostRating",
        description="Detailed seller rating for reasonable shipping cost, out of 5.",
    )
    shipping_speed_rating: float | None = Field(
        default=None,
        alias="shippingSpeedRating",
        description="Detailed seller rating for shipping speed, out of 5.",
    )
    total_feedback: int | None = Field(
        default=None,
        alias="totalFeedback",
        description="Feedback entries the member has received in all.",
    )


class EbaySellerFeedbackItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    automated: bool | None = Field(
        default=None,
        description="True for eBay's automatic feedback on an order delivered on time.",
    )
    comment: str | None = Field(default=None, description="The feedback text.")
    feedback_id: str = Field(
        alias="feedbackId",
        description="eBay's id of the feedback entry. Populated whenever the provider has data for the entity.",
    )
    from_: str | None = Field(
        default=None,
        alias="from",
        description='Who left it, as eBay shows it (masked, e.g. c***7, or "eBay automated feedback").',
    )
    from_feedback_score: int | None = Field(
        default=None,
        alias="fromFeedbackScore",
        description="The feedback score of whoever left it, when eBay shows it.",
    )
    item_currency: str | None = Field(
        default=None,
        alias="itemCurrency",
        description="Currency code of itemPrice (e.g. USD, GBP).",
    )
    item_id: str | None = Field(
        default=None, alias="itemId", description="The eBay item the feedback is about."
    )
    item_price: float | None = Field(
        default=None,
        alias="itemPrice",
        description="What the item sold for, in itemCurrency.",
    )
    item_title: str | None = Field(
        default=None, alias="itemTitle", description="The title of that item."
    )
    rating: str = Field(
        description="positive, neutral or negative. Populated whenever the provider has data for the entity."
    )
    timeframe: str | None = Field(
        default=None,
        description='When it was left, as eBay labels it (e.g. "Past month", "Past 6 months"); eBay shows no exact date.',
    )
    verified_purchase: bool | None = Field(
        default=None,
        alias="verifiedPurchase",
        description="True when eBay marks it a verified purchase.",
    )


class EbaySellerListingsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool | None = Field(
        default=None,
        alias="hasMore",
        description="True when another page of listings follows this one (request it with page + 1), or null when not reported.",
    )
    items: list[EbaySellerListingsItem] = Field(
        description="The seller's active listings. Populated whenever the provider has data for the entity."
    )


class EbaySellerListingsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    condition: str | None = Field(
        default=None,
        description="Condition as eBay shows it (Brand New, Pre-Owned, ...).",
    )
    currency: str | None = Field(
        default=None, description="ISO currency code of the price (e.g. USD)."
    )
    image: str | None = Field(default=None, description="Primary listing image URL.")
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Buy It Now or Auction, as eBay shows it.",
    )
    location: str | None = Field(default=None, description="Where the item ships from.")
    price: float | None = Field(default=None, description="Listing price.")
    shipping_cost: str | None = Field(
        default=None,
        alias="shippingCost",
        description="Shipping cost or free-delivery label.",
    )
    title: str = Field(
        description="Listing title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Listing URL. Populated whenever the provider has data for the entity."
    )


class EbaySoldListingsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool | None = Field(
        default=None,
        alias="hasMore",
        description="True when another results page exists. With endDate set a page can be short or empty while this is still true; request page + 1 to continue.",
    )
    items: list[EbaySoldListingsItem] = Field(
        description="Sold listing records: title, sold price, sale date, condition, seller, and item URL. Populated whenever the provider has data for the entity."
    )


class EbaySoldListingsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    best_offer_accepted: bool | None = Field(
        default=None,
        alias="bestOfferAccepted",
        description="True when eBay marked the sale as Best Offer accepted. Absent when the source could not tell.",
    )
    bid_count: int | None = Field(
        default=None,
        alias="bidCount",
        description="Number of bids the listing received, for auction sales.",
    )
    condition: str | None = Field(
        default=None, description="Item condition as listed (e.g. Pre-Owned)."
    )
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO country code of the eBay marketplace the sale happened on.",
    )
    epid: str | None = Field(
        default=None,
        description="eBay catalog product identifier (ePID), when the listing is matched to a catalog product.",
    )
    image: str | None = Field(
        default=None,
        description="Primary listing image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    images: list[str] | None = Field(
        default=None, description="All listing image URLs, primary first."
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Sale format: Auction or Fixed price.",
    )
    seller_feedback_count: int | None = Field(
        default=None,
        alias="sellerFeedbackCount",
        description="Seller's lifetime feedback count. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_feedback_percent: float | None = Field(
        default=None,
        alias="sellerFeedbackPercent",
        description="Seller's positive-feedback percentage. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_username: str | None = Field(
        default=None,
        alias="sellerUsername",
        description="Seller's eBay username. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    shipping_cost: str | None = Field(
        default=None,
        alias="shippingCost",
        description='Shipping the buyer paid, in the site currency (e.g. "$5.55"; "$0" is free shipping).',
    )
    sold_currency: str | None = Field(
        default=None,
        alias="soldCurrency",
        description="ISO currency code of the sold price (e.g. USD).",
    )
    sold_price: float | None = Field(
        default=None,
        alias="soldPrice",
        description="Final sold price in the site currency. When bestOfferAccepted is true this is the listing's asking price: eBay does not publish the accepted offer amount.",
    )
    sold_utc: float | None = Field(
        default=None,
        alias="soldUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the sale ended. Most sales carry the time to the minute; some carry only the day, as midnight UTC.",
    )
    title: str = Field(
        description="Listing title as it appeared on eBay. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical listing URL. Populated whenever the provider has data for the entity."
    )


class EbaySoldListingsFullData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool | None = Field(
        default=None,
        alias="hasMore",
        description="True when another results page exists. With endDate set a page can be short or empty while this is still true; request page + 1 to continue.",
    )
    items: list[EbaySoldListingsFullItem] = Field(
        description="Sold listing records: title, sold price, sale date, condition and seller, with the listing's item specifics, photos and description. Populated whenever the provider has data for the entity."
    )


class EbaySoldListingsFullItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    best_offer_accepted: bool | None = Field(
        default=None,
        alias="bestOfferAccepted",
        description="True when eBay marked the sale as Best Offer accepted. Absent when the source could not tell.",
    )
    bid_count: int | None = Field(
        default=None,
        alias="bidCount",
        description="Number of bids the listing received, for auction sales.",
    )
    brand: str | None = Field(
        default=None, description="Brand as listed, when the seller filled it in."
    )
    category: str | None = Field(
        default=None,
        description='Full category path, e.g. "Electronics>Cell Phones & Accessories>Cell Phones & Smartphones".',
    )
    condition: str | None = Field(
        default=None, description="Item condition as listed (e.g. Pre-Owned)."
    )
    country_code: str | None = Field(
        default=None,
        alias="countryCode",
        description="ISO country code of the eBay marketplace the sale happened on.",
    )
    description: str | None = Field(
        default=None, description="The seller's own listing description, as plain text."
    )
    details_found: bool = Field(
        alias="detailsFound",
        description="True when the listing's own page was read, so specifications, all photos and the description are included. False when eBay did not serve that page in time: the sold record is still returned, and the listing is not charged.",
    )
    epid: str | None = Field(
        default=None,
        description="eBay catalog product identifier (ePID), when the listing is matched to a catalog product.",
    )
    image: str | None = Field(
        default=None,
        description="Primary listing image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    images: list[str] | None = Field(
        default=None,
        description="All listing photos, full size, main photo first. Only the main photo when detailsFound is false.",
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    item_location: str | None = Field(
        default=None,
        alias="itemLocation",
        description="Where the item ships from, as displayed (e.g. Brooklyn, New York, United States).",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Sale format: Auction or Fixed price.",
    )
    seller_feedback_count: int | None = Field(
        default=None,
        alias="sellerFeedbackCount",
        description="Seller's lifetime feedback count. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_feedback_percent: float | None = Field(
        default=None,
        alias="sellerFeedbackPercent",
        description="Seller's positive-feedback percentage. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_username: str | None = Field(
        default=None,
        alias="sellerUsername",
        description="Seller's eBay username. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    shipping_cost: str | None = Field(
        default=None,
        alias="shippingCost",
        description='Shipping the buyer paid, in the site currency (e.g. "$5.55"; "$0" is free shipping).',
    )
    sold_currency: str | None = Field(
        default=None,
        alias="soldCurrency",
        description="ISO currency code of the sold price (e.g. USD).",
    )
    sold_price: float | None = Field(
        default=None,
        alias="soldPrice",
        description="Final sold price in the site currency. When bestOfferAccepted is true this is the listing's asking price: eBay does not publish the accepted offer amount.",
    )
    sold_utc: float | None = Field(
        default=None,
        alias="soldUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the sale ended. Most sales carry the time to the minute; some carry only the day, as midnight UTC.",
    )
    specifications: list[EbaySoldListingsFullSpecification] | None = Field(
        default=None,
        description="The listing's item-specifics table, as the seller filled it in. This is where MPN, Model, Storage Capacity, Compatible Brand and every other per-category attribute lives; the set of names varies by category. eBay's boilerplate condition blurb is removed.",
    )
    title: str = Field(
        description="Listing title as it appeared on eBay. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical listing URL. Populated whenever the provider has data for the entity."
    )


class EbaySoldListingsFullSpecification(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str | None = Field(
        default=None,
        description="Attribute name as eBay labels it (e.g. MPN, Storage Capacity).",
    )
    value: str | None = Field(
        default=None, description="Attribute value as the seller entered it."
    )


class EbaySoldListingsThinData(BaseModel):
    items: list[EbaySoldListingsThinItem] = Field(
        description="Sold listing records: title, sold price, sale date, condition, format, bids, and item URL, without seller details. Populated whenever the provider has data for the entity."
    )


class EbaySoldListingsThinItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    best_offer_accepted: bool | None = Field(
        default=None,
        alias="bestOfferAccepted",
        description="True when eBay marked the sale as Best Offer accepted. Absent when the source could not tell.",
    )
    bid_count: int | None = Field(
        default=None,
        alias="bidCount",
        description="Number of bids the listing received, for auction sales.",
    )
    condition: str | None = Field(
        default=None, description="Item condition as listed (e.g. Pre-Owned)."
    )
    image: str | None = Field(
        default=None,
        description="Primary listing image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    item_id: str = Field(
        alias="itemId",
        description="eBay item identifier. Populated whenever the provider has data for the entity.",
    )
    listing_type: str | None = Field(
        default=None,
        alias="listingType",
        description="Sale format: Auction or Fixed price.",
    )
    shipping_cost: str | None = Field(
        default=None,
        alias="shippingCost",
        description='Shipping the buyer paid, in the site currency (e.g. "$5.55"; "$0" is free shipping).',
    )
    sold_currency: str | None = Field(
        default=None,
        alias="soldCurrency",
        description="ISO currency code of the sold price (e.g. USD).",
    )
    sold_price: float | None = Field(
        default=None,
        alias="soldPrice",
        description="Final sold price in the site currency. When bestOfferAccepted is true this is the listing's asking price: eBay does not publish the accepted offer amount.",
    )
    sold_utc: float | None = Field(
        default=None,
        alias="soldUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the sale ended. Most sales carry the time to the minute; some carry only the day, as midnight UTC.",
    )
    title: str = Field(
        description="Listing title as it appeared on eBay. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical listing URL. Populated whenever the provider has data for the entity."
    )


class EbayNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def accepted_offers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayAcceptedOffersInput],
    ) -> RunResult[EbayAcceptedOffersData]:
        """eBay Accepted Offer Prices

        Retrieve completed eBay sales for any keyword with the price the buyer
        actually paid, including accepted Best Offer amounts where available, plus
        the sale date, units sold, shipping, and format. History is available back
        to December 2023. Auctions are never Best Offers, so look at fixed-price
        sales. Results come back newest first, so with a small limit the sales can
        cover only the last few days of a date window; raise limit (up to 240) or
        walk pages to cover more of it. To page, send page 2, 3 and so on while
        hasMore is true, keeping query, dates, filters and limit the same; paging
        needs a limit of at least 10.

        Example:
            res = client.ebay.accepted_offers(condition="used", limit=10, query="Gibson Les Paul Standard 60s")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.accepted_offers", dict(input), options
        )
        return parse_run_result(raw, EbayAcceptedOffersData)

    def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductInput],
    ) -> RunResult[EbayProductData]:
        """eBay Product

        Fetch one eBay listing by URL and get the full offer record: price,
        condition, shipping, item location, seller feedback, quantity, watchers, and
        live auction state (bid count and end time).

        Example:
            res = client.ebay.product(url="https://www.ebay.com/itm/133576802017")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.product", dict(input), options
        )
        return parse_run_result(raw, EbayProductData)

    def product_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductFullInput],
    ) -> RunResult[EbayProductFullData]:
        """eBay Product Full

        Fetch one eBay listing by URL with the complete item-specifics table the
        seller filled in (MPN, model, capacity, compatibility and every other
        per-category attribute), the seller's full description, every listing image,
        and the seller's feedback record.

        Example:
            res = client.ebay.product_full(url="https://www.ebay.com/itm/133576802017")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.product_full", dict(input), options
        )
        return parse_run_result(raw, EbayProductFullData)

    def product_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductReviewsInput],
    ) -> RunResult[EbayProductReviewsData]:
        """eBay Product Reviews

        Read buyer reviews of one eBay catalog product (the eBay product page, by
        its product id), 10 a page, newest first: each review's stars, title, text,
        reviewer, date, verified-purchase flag, condition bought and seller, plus
        the product's average rating, rating and review counts and star
        distribution.

        Example:
            res = client.ebay.product_reviews(productId="19040936896")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.product_reviews", dict(input), options
        )
        return parse_run_result(raw, EbayProductReviewsData)

    def iter_product_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductReviewsInput],
    ) -> Paginator[EbayProductReviewsItem, EbayProductReviewsData]:
        """Iterate eBay Product Reviews results, following pagination cursors.

        Yields validated `EbayProductReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "ebay.product_reviews",
            dict(input),
            "items",
            item_model=EbayProductReviewsItem,
            data_model=EbayProductReviewsData,
            bare=False,
            options=options,
        )

    def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[EbaySearchInput]
    ) -> RunResult[EbaySearchData]:
        """eBay Search

        Search eBay active listings by keyword with optional price-range,
        item-condition, listing-type, and sort filters and get title, price,
        condition, shipping, and seller in one normalized response.

        Example:
            res = client.ebay.search(limit=3, query="nintendo switch", sort="price_low")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.search", dict(input), options
        )
        return parse_run_result(raw, EbaySearchData)

    def seller(
        self, *, options: RequestOptions | None = None, **input: Unpack[EbaySellerInput]
    ) -> RunResult[EbaySellerData]:
        """eBay Seller

        Look up one eBay seller by username and get its store name and link,
        positive feedback share, items sold, followers, feedback score, member-since
        date, country, business and Top Rated status, and 12-month rating counts, in
        one normalized response.

        Example:
            res = client.ebay.seller(username="musicmagpie")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.seller", dict(input), options
        )
        return parse_run_result(raw, EbaySellerData)

    def seller_feedback(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySellerFeedbackInput],
    ) -> RunResult[EbaySellerFeedbackData]:
        """eBay Seller Feedback

        Read the feedback an eBay seller has received, newest first, 25 entries a
        page: each entry's rating, comment, who left it, when, and the item and
        price it was about, plus the seller's total feedback count, 1, 6 and
        12-month rating counts and detailed seller ratings.

        Example:
            res = client.ebay.seller_feedback(username="musicmagpie")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.seller_feedback", dict(input), options
        )
        return parse_run_result(raw, EbaySellerFeedbackData)

    def iter_seller_feedback(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySellerFeedbackInput],
    ) -> Paginator[EbaySellerFeedbackItem, EbaySellerFeedbackData]:
        """Iterate eBay Seller Feedback results, following pagination cursors.

        Yields validated `EbaySellerFeedbackItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "ebay.seller_feedback",
            dict(input),
            "items",
            item_model=EbaySellerFeedbackItem,
            data_model=EbaySellerFeedbackData,
            bare=False,
            options=options,
        )

    def seller_listings(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySellerListingsInput],
    ) -> RunResult[EbaySellerListingsData]:
        """eBay Seller Listings

        List the items one eBay seller has for sale, by username, 60 a page: each
        listing's item id, title, link, price, currency, condition, Buy It Now or
        auction, shipping, location and image.

        Example:
            res = client.ebay.seller_listings(username="musicmagpie")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.seller_listings", dict(input), options
        )
        return parse_run_result(raw, EbaySellerListingsData)

    def sold_listings(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySoldListingsInput],
    ) -> RunResult[EbaySoldListingsData]:
        """eBay Sold Listings

        Retrieve recently sold eBay listings for any keyword with optional
        price-range, condition, category, sold-date, and sort filters, page by page
        (sold price, sale date, condition, seller, item details); ideal for pricing
        research.

        Example:
            res = client.ebay.sold_listings(query="iphone 13 pro", sort="ended_recently")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.sold_listings", dict(input), options
        )
        return parse_run_result(raw, EbaySoldListingsData)

    def sold_listings_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySoldListingsFullInput],
    ) -> RunResult[EbaySoldListingsFullData]:
        """eBay Sold Listings Full

        Search recently sold eBay listings and get each one's item specifics, every
        photo and the seller's description in the same answer, with the sold price,
        sale date, condition and seller; ideal for checking the exact model and
        condition of comps without a second call.

        Example:
            res = client.ebay.sold_listings_full(condition="used", limit=5, query="fender stratocaster american professional ii")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.sold_listings_full", dict(input), options
        )
        return parse_run_result(raw, EbaySoldListingsFullData)

    def sold_listings_thin(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySoldListingsThinInput],
    ) -> RunResult[EbaySoldListingsThinData]:
        """eBay Sold Listings (Basic)

        Retrieve recently sold eBay listings for any keyword with the sold price,
        sale date, condition, format, bids, and whether a Best Offer was accepted,
        without seller details; the lighter sibling of eBay Sold Listings for price
        comps.

        Example:
            res = client.ebay.sold_listings_thin(limit=10, query="iphone 13 pro", sort="ended_recently")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.sold_listings_thin", dict(input), options
        )
        return parse_run_result(raw, EbaySoldListingsThinData)


class AsyncEbayNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def accepted_offers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayAcceptedOffersInput],
    ) -> RunResult[EbayAcceptedOffersData]:
        """eBay Accepted Offer Prices

        Retrieve completed eBay sales for any keyword with the price the buyer
        actually paid, including accepted Best Offer amounts where available, plus
        the sale date, units sold, shipping, and format. History is available back
        to December 2023. Auctions are never Best Offers, so look at fixed-price
        sales. Results come back newest first, so with a small limit the sales can
        cover only the last few days of a date window; raise limit (up to 240) or
        walk pages to cover more of it. To page, send page 2, 3 and so on while
        hasMore is true, keeping query, dates, filters and limit the same; paging
        needs a limit of at least 10.

        Example:
            res = client.ebay.accepted_offers(condition="used", limit=10, query="Gibson Les Paul Standard 60s")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.accepted_offers", dict(input), options
        )
        return parse_run_result(raw, EbayAcceptedOffersData)

    async def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductInput],
    ) -> RunResult[EbayProductData]:
        """eBay Product

        Fetch one eBay listing by URL and get the full offer record: price,
        condition, shipping, item location, seller feedback, quantity, watchers, and
        live auction state (bid count and end time).

        Example:
            res = client.ebay.product(url="https://www.ebay.com/itm/133576802017")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.product", dict(input), options
        )
        return parse_run_result(raw, EbayProductData)

    async def product_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductFullInput],
    ) -> RunResult[EbayProductFullData]:
        """eBay Product Full

        Fetch one eBay listing by URL with the complete item-specifics table the
        seller filled in (MPN, model, capacity, compatibility and every other
        per-category attribute), the seller's full description, every listing image,
        and the seller's feedback record.

        Example:
            res = client.ebay.product_full(url="https://www.ebay.com/itm/133576802017")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.product_full", dict(input), options
        )
        return parse_run_result(raw, EbayProductFullData)

    async def product_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductReviewsInput],
    ) -> RunResult[EbayProductReviewsData]:
        """eBay Product Reviews

        Read buyer reviews of one eBay catalog product (the eBay product page, by
        its product id), 10 a page, newest first: each review's stars, title, text,
        reviewer, date, verified-purchase flag, condition bought and seller, plus
        the product's average rating, rating and review counts and star
        distribution.

        Example:
            res = client.ebay.product_reviews(productId="19040936896")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.product_reviews", dict(input), options
        )
        return parse_run_result(raw, EbayProductReviewsData)

    def iter_product_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbayProductReviewsInput],
    ) -> AsyncPaginator[EbayProductReviewsItem, EbayProductReviewsData]:
        """Iterate eBay Product Reviews results, following pagination cursors.

        Yields validated `EbayProductReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "ebay.product_reviews",
            dict(input),
            "items",
            item_model=EbayProductReviewsItem,
            data_model=EbayProductReviewsData,
            bare=False,
            options=options,
        )

    async def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[EbaySearchInput]
    ) -> RunResult[EbaySearchData]:
        """eBay Search

        Search eBay active listings by keyword with optional price-range,
        item-condition, listing-type, and sort filters and get title, price,
        condition, shipping, and seller in one normalized response.

        Example:
            res = client.ebay.search(limit=3, query="nintendo switch", sort="price_low")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.search", dict(input), options
        )
        return parse_run_result(raw, EbaySearchData)

    async def seller(
        self, *, options: RequestOptions | None = None, **input: Unpack[EbaySellerInput]
    ) -> RunResult[EbaySellerData]:
        """eBay Seller

        Look up one eBay seller by username and get its store name and link,
        positive feedback share, items sold, followers, feedback score, member-since
        date, country, business and Top Rated status, and 12-month rating counts, in
        one normalized response.

        Example:
            res = client.ebay.seller(username="musicmagpie")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.seller", dict(input), options
        )
        return parse_run_result(raw, EbaySellerData)

    async def seller_feedback(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySellerFeedbackInput],
    ) -> RunResult[EbaySellerFeedbackData]:
        """eBay Seller Feedback

        Read the feedback an eBay seller has received, newest first, 25 entries a
        page: each entry's rating, comment, who left it, when, and the item and
        price it was about, plus the seller's total feedback count, 1, 6 and
        12-month rating counts and detailed seller ratings.

        Example:
            res = client.ebay.seller_feedback(username="musicmagpie")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.seller_feedback", dict(input), options
        )
        return parse_run_result(raw, EbaySellerFeedbackData)

    def iter_seller_feedback(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySellerFeedbackInput],
    ) -> AsyncPaginator[EbaySellerFeedbackItem, EbaySellerFeedbackData]:
        """Iterate eBay Seller Feedback results, following pagination cursors.

        Yields validated `EbaySellerFeedbackItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "ebay.seller_feedback",
            dict(input),
            "items",
            item_model=EbaySellerFeedbackItem,
            data_model=EbaySellerFeedbackData,
            bare=False,
            options=options,
        )

    async def seller_listings(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySellerListingsInput],
    ) -> RunResult[EbaySellerListingsData]:
        """eBay Seller Listings

        List the items one eBay seller has for sale, by username, 60 a page: each
        listing's item id, title, link, price, currency, condition, Buy It Now or
        auction, shipping, location and image.

        Example:
            res = client.ebay.seller_listings(username="musicmagpie")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.seller_listings", dict(input), options
        )
        return parse_run_result(raw, EbaySellerListingsData)

    async def sold_listings(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySoldListingsInput],
    ) -> RunResult[EbaySoldListingsData]:
        """eBay Sold Listings

        Retrieve recently sold eBay listings for any keyword with optional
        price-range, condition, category, sold-date, and sort filters, page by page
        (sold price, sale date, condition, seller, item details); ideal for pricing
        research.

        Example:
            res = client.ebay.sold_listings(query="iphone 13 pro", sort="ended_recently")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.sold_listings", dict(input), options
        )
        return parse_run_result(raw, EbaySoldListingsData)

    async def sold_listings_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySoldListingsFullInput],
    ) -> RunResult[EbaySoldListingsFullData]:
        """eBay Sold Listings Full

        Search recently sold eBay listings and get each one's item specifics, every
        photo and the seller's description in the same answer, with the sold price,
        sale date, condition and seller; ideal for checking the exact model and
        condition of comps without a second call.

        Example:
            res = client.ebay.sold_listings_full(condition="used", limit=5, query="fender stratocaster american professional ii")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.sold_listings_full", dict(input), options
        )
        return parse_run_result(raw, EbaySoldListingsFullData)

    async def sold_listings_thin(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[EbaySoldListingsThinInput],
    ) -> RunResult[EbaySoldListingsThinData]:
        """eBay Sold Listings (Basic)

        Retrieve recently sold eBay listings for any keyword with the sold price,
        sale date, condition, format, bids, and whether a Best Offer was accepted,
        without seller details; the lighter sibling of eBay Sold Listings for price
        comps.

        Example:
            res = client.ebay.sold_listings_thin(limit=10, query="iphone 13 pro", sort="ended_recently")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "ebay.sold_listings_thin", dict(input), options
        )
        return parse_run_result(raw, EbaySoldListingsThinData)
