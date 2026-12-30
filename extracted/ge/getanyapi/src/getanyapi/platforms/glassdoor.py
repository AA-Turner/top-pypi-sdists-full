# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the glassdoor platform."""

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


class GlassdoorCompanyInput(TypedDict, total=False):
    """Input for Glassdoor Company."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Glassdoor employer id (e.g. 9079) or any Glassdoor company page URL that carries it (e.g. https://www.glassdoor.com/Overview/Working-at-Google-EI_IE9079.11,17.htm or https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GlassdoorInterviewsInput(TypedDict, total=False):
    """Input for Glassdoor Interviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Glassdoor employer id (e.g. 9079) or any Glassdoor company page URL that carries it (e.g. https://www.glassdoor.com/Overview/Working-at-Google-EI_IE9079.11,17.htm or https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm)."""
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


class GlassdoorJobsInput(TypedDict, total=False):
    """Input for Glassdoor Jobs."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    easyApply: NotRequired[bool]
    """When true, only return jobs offering Easy Apply. Keyword mode only."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-20, default 20). Range: 1 to 20."""
    location: NotRequired[str]
    """City, region, or country to search within (keyword mode; e.g. United States, New York)."""
    postedLimit: NotRequired[Literal["24h", "week", "month"]]
    """Only jobs posted within this window (past 24 hours, week, or month). Keyword mode only."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: NotRequired[str]
    """Job title or keywords to search (keyword mode). Provide this or a url."""
    requireFields: NotRequired[
        list[
            Literal[
                "companyIndustry",
                "companyRevenue",
                "companySize",
                "companyType",
                "expired",
                "logoUrl",
                "normalizedTitle",
                "sector",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `companyIndustry` or `logoUrl`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a job listing that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sortBy: NotRequired[Literal["relevance"]]
    """Sort order: best match (relevance), the only one a source offers. For recent jobs, set postedLimit."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: NotRequired[str]
    """Alternatively, a Glassdoor company or job search page URL to scrape (e.g. https://www.glassdoor.com/Jobs/Google-Jobs-E9079.htm). The filters below apply in keyword (query) mode."""
    workplaceType: NotRequired[Literal["remote", "hybrid", "onsite"]]
    """Filter by workplace type (remote, hybrid, or onsite). Keyword mode only."""


class GlassdoorReviewsInput(TypedDict, total=False):
    """Input for Glassdoor Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Glassdoor employer id (e.g. 9079) or any Glassdoor company page URL that carries it (e.g. https://www.glassdoor.com/Overview/Working-at-Google-EI_IE9079.11,17.htm or https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm)."""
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


class GlassdoorSalariesInput(TypedDict, total=False):
    """Input for Glassdoor Salaries."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    company: Required[str]
    """Glassdoor employer id (e.g. 9079) or any Glassdoor company page URL that carries it (e.g. https://www.glassdoor.com/Overview/Working-at-Google-EI_IE9079.11,17.htm or https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm)."""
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


class GlassdoorSearchCompaniesInput(TypedDict, total=False):
    """Input for Glassdoor Search Companies."""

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
    query: Required[str]
    """Company name to search for (e.g. starbucks)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GlassdoorCompanyData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    business_outlook: float | None = Field(
        default=None,
        alias="businessOutlook",
        description="Share of reviewers with a positive business outlook, from 0 to 1, or null when Glassdoor shows none.",
    )
    ceo_approval: float | None = Field(
        default=None,
        alias="ceoApproval",
        description="Share of reviewers who approve of the CEO, from 0 to 1, or null when Glassdoor shows none.",
    )
    ceo_name: str | None = Field(
        default=None,
        alias="ceoName",
        description="CEO name, or null when Glassdoor lists none.",
    )
    company_type: str | None = Field(
        default=None,
        alias="companyType",
        description='Ownership type, for example "Company - Public", or null when Glassdoor lists none.',
    )
    description: str | None = Field(
        default=None,
        description="The company's description on Glassdoor, or null when there is none.",
    )
    founded: int | None = Field(
        default=None, description="Year founded, or null when Glassdoor lists none."
    )
    headquarters: str | None = Field(
        default=None,
        description="Headquarters location, or null when Glassdoor lists none.",
    )
    id: str = Field(
        description="Glassdoor employer id. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None, description="Company logo URL, or null when there is none."
    )
    industry: str | None = Field(
        default=None, description="Industry, or null when Glassdoor lists none."
    )
    interview_count: int | None = Field(
        default=None,
        alias="interviewCount",
        description="Number of interview reports, or null when the source does not report it.",
    )
    job_count: int | None = Field(
        default=None,
        alias="jobCount",
        description="Number of open jobs, or null when the source does not report it.",
    )
    mission: str | None = Field(
        default=None,
        description="The company's mission statement, or null when there is none.",
    )
    name: str = Field(
        description="Company name as Glassdoor lists it. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Overall Glassdoor rating out of 5, or null when the company has none.",
    )
    ratings: GlassdoorCompanyRating | None = Field(
        default=None,
        description="Glassdoor's category ratings out of 5, or null when the source does not report them.",
    )
    recommend_to_friend: float | None = Field(
        default=None,
        alias="recommendToFriend",
        description="Share of reviewers who would recommend the company to a friend, from 0 to 1, or null when Glassdoor shows none.",
    )
    revenue: str | None = Field(
        default=None,
        description='Revenue band, for example "$10+ billion (USD)", or null when Glassdoor lists none.',
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of reviews Glassdoor counts for the company, in every language, or null when Glassdoor shows none.",
    )
    salary_count: int | None = Field(
        default=None,
        alias="salaryCount",
        description="Number of salary reports, or null when the source does not report it.",
    )
    short_name: str | None = Field(
        default=None,
        alias="shortName",
        description="Short company name, or null when the source does not report it.",
    )
    size: str | None = Field(
        default=None,
        description='Employee count band, for example "10000+ Employees", or null when Glassdoor lists none.',
    )
    url: str = Field(
        description="Glassdoor company overview URL. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="Company website, or null when Glassdoor lists none."
    )


class GlassdoorCompanyRating(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    career_opportunities: float | None = Field(
        default=None,
        alias="careerOpportunities",
        description="Career opportunities rating.",
    )
    compensation_benefits: float | None = Field(
        default=None,
        alias="compensationBenefits",
        description="Compensation and benefits rating.",
    )
    culture_values: float | None = Field(
        default=None, alias="cultureValues", description="Culture and values rating."
    )
    diversity_inclusion: float | None = Field(
        default=None,
        alias="diversityInclusion",
        description="Diversity and inclusion rating.",
    )
    senior_management: float | None = Field(
        default=None, alias="seniorManagement", description="Senior management rating."
    )
    work_life_balance: float | None = Field(
        default=None, alias="workLifeBalance", description="Work/life balance rating."
    )


class GlassdoorInterviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[GlassdoorInterviewsItem] = Field(
        description="Interview reports on this page, in the order Glassdoor serves them (mostly recent, not strictly by date). Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class GlassdoorInterviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    difficulty: str | None = Field(
        default=None,
        description="Difficulty: VERY_EASY, EASY, AVERAGE, DIFFICULT or VERY_DIFFICULT, or null when not given.",
    )
    duration_days: int | None = Field(
        default=None,
        alias="durationDays",
        description="Days the process took, or null when not given.",
    )
    experience: str | None = Field(
        default=None,
        description="Experience: POSITIVE, NEUTRAL or NEGATIVE, or null when not given.",
    )
    helpful_count: int | None = Field(
        default=None,
        alias="helpfulCount",
        description="Helpful votes on the report, or null when the source does not report it.",
    )
    id: str = Field(
        description="Glassdoor interview report id. Populated whenever the provider has data for the entity."
    )
    interview_utc: float | None = Field(
        default=None,
        alias="interviewUtc",
        description="When the interview happened. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null when not given or the source does not report it.",
    )
    job_title: str = Field(
        alias="jobTitle",
        description="The role interviewed for. Populated whenever the provider has data for the entity.",
    )
    location: str | None = Field(
        default=None,
        description="Where the interview took place, or null when not given.",
    )
    outcome: str | None = Field(
        default=None,
        description="Outcome, for example ACCEPT_OFFER, DECLINED_OFFER or NO_OFFER, or null when not given.",
    )
    process_description: str | None = Field(
        default=None,
        alias="processDescription",
        description="The candidate's description of the process, or null when not given.",
    )
    questions: list[str] | None = Field(
        default=None,
        description="Interview questions the candidate reported, or null when none or the source does not report them.",
    )
    source: str | None = Field(
        default=None,
        description="How the candidate applied, for example APPLIED_ONLINE or EMPLOYEE_REFERRAL, or null when not given.",
    )


class GlassdoorJobsData(BaseModel):
    items: list[GlassdoorJobsItem] = Field(
        description="Job listing records for the search or company page. Populated whenever the provider has data for the entity."
    )


class GlassdoorJobsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    age_in_days: int | None = Field(
        default=None,
        alias="ageInDays",
        description="Days since the listing was posted.",
    )
    apply_url: str | None = Field(
        default=None,
        alias="applyUrl",
        description="Absolute Glassdoor URL that starts the application.",
    )
    company: str | None = Field(
        default=None,
        description="Hiring employer name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    company_id: str | None = Field(
        default=None,
        alias="companyId",
        description="Glassdoor's numeric employer id, as a string.",
    )
    company_industry: str | None = Field(
        default=None,
        alias="companyIndustry",
        description="Primary industry of the hiring employer.",
    )
    company_revenue: str | None = Field(
        default=None,
        alias="companyRevenue",
        description="Employer revenue band as Glassdoor words it.",
    )
    company_size: str | None = Field(
        default=None,
        alias="companySize",
        description='Employer headcount band as Glassdoor words it (e.g. "1001 to 5000 Employees").',
    )
    company_type: str | None = Field(
        default=None,
        alias="companyType",
        description='Employer ownership type (e.g. "Company - Private").',
    )
    description: str | None = Field(
        default=None, description="Full job description (may contain HTML)."
    )
    easy_apply: bool | None = Field(
        default=None,
        alias="easyApply",
        description="Whether the listing supports Glassdoor Easy Apply.",
    )
    expired: bool | None = Field(
        default=None, description="Whether Glassdoor reports the listing as expired."
    )
    id: str = Field(
        description="Glassdoor job listing id. Populated whenever the provider has data for the entity."
    )
    is_sponsored: bool | None = Field(
        default=None,
        alias="isSponsored",
        description="Whether the listing is a paid placement.",
    )
    location: str | None = Field(
        default=None, description="Job location (city, region)."
    )
    logo_url: str | None = Field(
        default=None, alias="logoUrl", description="Employer square logo image URL."
    )
    normalized_title: str | None = Field(
        default=None,
        alias="normalizedTitle",
        description="Glassdoor's normalized occupation title for the listing.",
    )
    rating: float | None = Field(
        default=None, description="Employer Glassdoor star rating (0 when not rated)."
    )
    salary: GlassdoorJobsSalary | None = Field(
        default=None, description="Estimated salary range for the listing."
    )
    sector: str | None = Field(
        default=None, description="Sector of the hiring employer."
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Absolute Glassdoor job listing URL. Populated whenever the provider has data for the entity."
    )


class GlassdoorJobsSalary(BaseModel):
    model_config = ConfigDict(extra="allow")

    currency: str | None = Field(
        default=None, description="ISO currency code for the salary figures."
    )
    max: float | None = Field(
        default=None, description="High end of the estimated salary range."
    )
    median: float | None = Field(
        default=None, description="Median of the estimated salary range."
    )
    min: float | None = Field(
        default=None, description="Low end of the estimated salary range."
    )
    period: str | None = Field(
        default=None, description="Pay period the figures cover (e.g. ANNUAL, HOURLY)."
    )


class GlassdoorReviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[GlassdoorReviewsItem] = Field(
        description="Reviews on this page, newest first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class GlassdoorReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    cons: str = Field(
        description="What the reviewer disliked. Populated whenever the provider has data for the entity."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    employer_response: str | None = Field(
        default=None,
        alias="employerResponse",
        description="The employer's public reply, or null when there is none or the source does not report it.",
    )
    id: str = Field(
        description="Glassdoor review id. Populated whenever the provider has data for the entity."
    )
    is_current_employee: bool | None = Field(
        default=None,
        alias="isCurrentEmployee",
        description="Whether the reviewer still works there, or null when not given.",
    )
    job_title: str | None = Field(
        default=None,
        alias="jobTitle",
        description="The reviewer's job title, or null when not given.",
    )
    location: str | None = Field(
        default=None,
        description="The reviewer's location, or null when not given or the source does not report it.",
    )
    pros: str = Field(
        description="What the reviewer liked. Populated whenever the provider has data for the entity."
    )
    rating: float = Field(
        description="Overall rating out of 5. Populated whenever the provider has data for the entity."
    )
    ratings: GlassdoorReviewsRating | None = Field(
        default=None,
        description="The reviewer's category ratings out of 5; a category the reviewer skipped is null.",
    )
    title: str = Field(
        description="Review headline. Populated whenever the provider has data for the entity."
    )


class GlassdoorReviewsRating(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    career_opportunities: float | None = Field(
        default=None,
        alias="careerOpportunities",
        description="Career opportunities rating.",
    )
    compensation_benefits: float | None = Field(
        default=None,
        alias="compensationBenefits",
        description="Compensation and benefits rating.",
    )
    culture_values: float | None = Field(
        default=None, alias="cultureValues", description="Culture and values rating."
    )
    diversity_inclusion: float | None = Field(
        default=None,
        alias="diversityInclusion",
        description="Diversity and inclusion rating.",
    )
    senior_management: float | None = Field(
        default=None, alias="seniorManagement", description="Senior management rating."
    )
    work_life_balance: float | None = Field(
        default=None, alias="workLifeBalance", description="Work/life balance rating."
    )


class GlassdoorSalariesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[GlassdoorSalariesItem] = Field(
        description="Job titles on this page, most-reported first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class GlassdoorSalariesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    base_pay_mean: float | None = Field(
        default=None,
        alias="basePayMean",
        description="Mean base pay, or null when not given.",
    )
    base_pay_median: float | None = Field(
        default=None,
        alias="basePayMedian",
        description="Median base pay, or null when not given.",
    )
    base_pay_p10: float | None = Field(
        default=None,
        alias="basePayP10",
        description="10th percentile base pay, or null when not given.",
    )
    base_pay_p90: float | None = Field(
        default=None,
        alias="basePayP90",
        description="90th percentile base pay, or null when not given.",
    )
    cash_bonus_mean: float | None = Field(
        default=None,
        alias="cashBonusMean",
        description="Mean cash bonus, or null when not given.",
    )
    currency: str = Field(
        description="ISO 4217 currency code of the amounts. Populated whenever the provider has data for the entity."
    )
    job_title: str = Field(
        alias="jobTitle",
        description="Job title. Populated whenever the provider has data for the entity.",
    )
    pay_period: str = Field(
        alias="payPeriod",
        description="Pay period the amounts are in, for example ANNUAL, MONTHLY or HOURLY. Populated whenever the provider has data for the entity.",
    )
    salary_count: int | None = Field(
        default=None,
        alias="salaryCount",
        description="Number of salary reports behind the figures, or null when not given.",
    )
    total_pay_mean: float | None = Field(
        default=None,
        alias="totalPayMean",
        description="Mean total pay (base plus additional pay), or null when not given.",
    )
    total_pay_median: float | None = Field(
        default=None,
        alias="totalPayMedian",
        description="Median total pay, or null when not given.",
    )


class GlassdoorSearchCompaniesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[GlassdoorSearchCompaniesItem] = Field(
        description="Matching companies on this page, in Glassdoor's order. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or null when there are no more. Pass it back as cursor to continue.",
    )


class GlassdoorSearchCompaniesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str = Field(
        description="Glassdoor employer id; pass it as company to the other Glassdoor APIs. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Company logo URL, or null when there is none or the source does not report it.",
    )
    job_count: int | None = Field(
        default=None,
        alias="jobCount",
        description="Number of open jobs, or null when not given.",
    )
    name: str = Field(
        description="Company name. Populated whenever the provider has data for the entity."
    )
    rating: float | None = Field(
        default=None,
        description="Overall Glassdoor rating out of 5, or null when the company has none.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of reviews, or null when not given.",
    )
    salary_count: int | None = Field(
        default=None,
        alias="salaryCount",
        description="Number of salary reports, or null when not given.",
    )
    url: str = Field(
        description="Glassdoor company overview URL. Populated whenever the provider has data for the entity."
    )


class GlassdoorNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def company(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorCompanyInput],
    ) -> RunResult[GlassdoorCompanyData]:
        """Glassdoor Company

        Fetch a Glassdoor company profile by employer id or company URL: overall and
        category ratings, review, salary and interview counts, CEO approval, size,
        revenue, industry and headquarters.

        Example:
            res = client.glassdoor.company(company="https://www.glassdoor.com/Overview/Working-at-Google-EI_IE9079.11,17.htm")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.company", dict(input), options
        )
        return parse_run_result(raw, GlassdoorCompanyData)

    def interviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorInterviewsInput],
    ) -> RunResult[GlassdoorInterviewsData]:
        """Glassdoor Interviews

        Fetch a page of Glassdoor interview reports for a company by employer id or
        company URL: role, difficulty, experience, outcome, how the candidate
        applied, the process and the questions asked. Page with cursor.

        Example:
            res = client.glassdoor.interviews(company="https://www.glassdoor.com/Interview/Google-Interview-Questions-E9079.htm")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.interviews", dict(input), options
        )
        return parse_run_result(raw, GlassdoorInterviewsData)

    def iter_interviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorInterviewsInput],
    ) -> Paginator[GlassdoorInterviewsItem, GlassdoorInterviewsData]:
        """Iterate Glassdoor Interviews results, following pagination cursors.

        Yields validated `GlassdoorInterviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "glassdoor.interviews",
            dict(input),
            "items",
            item_model=GlassdoorInterviewsItem,
            data_model=GlassdoorInterviewsData,
            bare=False,
            options=options,
        )

    def jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorJobsInput],
    ) -> RunResult[GlassdoorJobsData]:
        """Glassdoor Jobs

        Search Glassdoor job listings by keyword and location, or scrape any
        Glassdoor company or job search page URL - up to 20 normalized job records
        per request.

        Example:
            res = client.glassdoor.jobs(limit=3, url="https://www.glassdoor.com/Jobs/Google-Jobs-E9079.htm")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.jobs", dict(input), options
        )
        return parse_run_result(raw, GlassdoorJobsData)

    def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorReviewsInput],
    ) -> RunResult[GlassdoorReviewsData]:
        """Glassdoor Reviews

        Fetch a page of Glassdoor employee reviews for a company by employer id or
        company URL: headline, pros, cons, overall and category ratings, the
        reviewer's role and date. Page with cursor.

        Example:
            res = client.glassdoor.reviews(company="https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.reviews", dict(input), options
        )
        return parse_run_result(raw, GlassdoorReviewsData)

    def iter_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorReviewsInput],
    ) -> Paginator[GlassdoorReviewsItem, GlassdoorReviewsData]:
        """Iterate Glassdoor Reviews results, following pagination cursors.

        Yields validated `GlassdoorReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "glassdoor.reviews",
            dict(input),
            "items",
            item_model=GlassdoorReviewsItem,
            data_model=GlassdoorReviewsData,
            bare=False,
            options=options,
        )

    def salaries(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSalariesInput],
    ) -> RunResult[GlassdoorSalariesData]:
        """Glassdoor Salaries

        Fetch a page of Glassdoor salary figures for a company by employer id or
        company URL: per job title, the number of reports and the mean, median and
        10th to 90th percentile base pay, total pay and cash bonus. Page with
        cursor.

        Example:
            res = client.glassdoor.salaries(company="https://www.glassdoor.com/Salary/Google-Salaries-E9079.htm")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.salaries", dict(input), options
        )
        return parse_run_result(raw, GlassdoorSalariesData)

    def iter_salaries(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSalariesInput],
    ) -> Paginator[GlassdoorSalariesItem, GlassdoorSalariesData]:
        """Iterate Glassdoor Salaries results, following pagination cursors.

        Yields validated `GlassdoorSalariesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "glassdoor.salaries",
            dict(input),
            "items",
            item_model=GlassdoorSalariesItem,
            data_model=GlassdoorSalariesData,
            bare=False,
            options=options,
        )

    def search_companies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSearchCompaniesInput],
    ) -> RunResult[GlassdoorSearchCompaniesData]:
        """Glassdoor Search Companies

        Search Glassdoor companies by name and get each match's employer id, rating
        and review, salary and job counts. Pass an id to the other Glassdoor APIs.
        Page with cursor.

        Example:
            res = client.glassdoor.search_companies(query="starbucks")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.search_companies", dict(input), options
        )
        return parse_run_result(raw, GlassdoorSearchCompaniesData)

    def iter_search_companies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSearchCompaniesInput],
    ) -> Paginator[GlassdoorSearchCompaniesItem, GlassdoorSearchCompaniesData]:
        """Iterate Glassdoor Search Companies results, following pagination cursors.

        Yields validated `GlassdoorSearchCompaniesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "glassdoor.search_companies",
            dict(input),
            "items",
            item_model=GlassdoorSearchCompaniesItem,
            data_model=GlassdoorSearchCompaniesData,
            bare=False,
            options=options,
        )


class AsyncGlassdoorNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def company(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorCompanyInput],
    ) -> RunResult[GlassdoorCompanyData]:
        """Glassdoor Company

        Fetch a Glassdoor company profile by employer id or company URL: overall and
        category ratings, review, salary and interview counts, CEO approval, size,
        revenue, industry and headquarters.

        Example:
            res = client.glassdoor.company(company="https://www.glassdoor.com/Overview/Working-at-Google-EI_IE9079.11,17.htm")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.company", dict(input), options
        )
        return parse_run_result(raw, GlassdoorCompanyData)

    async def interviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorInterviewsInput],
    ) -> RunResult[GlassdoorInterviewsData]:
        """Glassdoor Interviews

        Fetch a page of Glassdoor interview reports for a company by employer id or
        company URL: role, difficulty, experience, outcome, how the candidate
        applied, the process and the questions asked. Page with cursor.

        Example:
            res = client.glassdoor.interviews(company="https://www.glassdoor.com/Interview/Google-Interview-Questions-E9079.htm")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.interviews", dict(input), options
        )
        return parse_run_result(raw, GlassdoorInterviewsData)

    def iter_interviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorInterviewsInput],
    ) -> AsyncPaginator[GlassdoorInterviewsItem, GlassdoorInterviewsData]:
        """Iterate Glassdoor Interviews results, following pagination cursors.

        Yields validated `GlassdoorInterviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "glassdoor.interviews",
            dict(input),
            "items",
            item_model=GlassdoorInterviewsItem,
            data_model=GlassdoorInterviewsData,
            bare=False,
            options=options,
        )

    async def jobs(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorJobsInput],
    ) -> RunResult[GlassdoorJobsData]:
        """Glassdoor Jobs

        Search Glassdoor job listings by keyword and location, or scrape any
        Glassdoor company or job search page URL - up to 20 normalized job records
        per request.

        Example:
            res = client.glassdoor.jobs(limit=3, url="https://www.glassdoor.com/Jobs/Google-Jobs-E9079.htm")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.jobs", dict(input), options
        )
        return parse_run_result(raw, GlassdoorJobsData)

    async def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorReviewsInput],
    ) -> RunResult[GlassdoorReviewsData]:
        """Glassdoor Reviews

        Fetch a page of Glassdoor employee reviews for a company by employer id or
        company URL: headline, pros, cons, overall and category ratings, the
        reviewer's role and date. Page with cursor.

        Example:
            res = client.glassdoor.reviews(company="https://www.glassdoor.com/Reviews/Google-Reviews-E9079.htm")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.reviews", dict(input), options
        )
        return parse_run_result(raw, GlassdoorReviewsData)

    def iter_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorReviewsInput],
    ) -> AsyncPaginator[GlassdoorReviewsItem, GlassdoorReviewsData]:
        """Iterate Glassdoor Reviews results, following pagination cursors.

        Yields validated `GlassdoorReviewsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "glassdoor.reviews",
            dict(input),
            "items",
            item_model=GlassdoorReviewsItem,
            data_model=GlassdoorReviewsData,
            bare=False,
            options=options,
        )

    async def salaries(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSalariesInput],
    ) -> RunResult[GlassdoorSalariesData]:
        """Glassdoor Salaries

        Fetch a page of Glassdoor salary figures for a company by employer id or
        company URL: per job title, the number of reports and the mean, median and
        10th to 90th percentile base pay, total pay and cash bonus. Page with
        cursor.

        Example:
            res = client.glassdoor.salaries(company="https://www.glassdoor.com/Salary/Google-Salaries-E9079.htm")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.salaries", dict(input), options
        )
        return parse_run_result(raw, GlassdoorSalariesData)

    def iter_salaries(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSalariesInput],
    ) -> AsyncPaginator[GlassdoorSalariesItem, GlassdoorSalariesData]:
        """Iterate Glassdoor Salaries results, following pagination cursors.

        Yields validated `GlassdoorSalariesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "glassdoor.salaries",
            dict(input),
            "items",
            item_model=GlassdoorSalariesItem,
            data_model=GlassdoorSalariesData,
            bare=False,
            options=options,
        )

    async def search_companies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSearchCompaniesInput],
    ) -> RunResult[GlassdoorSearchCompaniesData]:
        """Glassdoor Search Companies

        Search Glassdoor companies by name and get each match's employer id, rating
        and review, salary and job counts. Pass an id to the other Glassdoor APIs.
        Page with cursor.

        Example:
            res = client.glassdoor.search_companies(query="starbucks")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "glassdoor.search_companies", dict(input), options
        )
        return parse_run_result(raw, GlassdoorSearchCompaniesData)

    def iter_search_companies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GlassdoorSearchCompaniesInput],
    ) -> AsyncPaginator[GlassdoorSearchCompaniesItem, GlassdoorSearchCompaniesData]:
        """Iterate Glassdoor Search Companies results, following pagination cursors.

        Yields validated `GlassdoorSearchCompaniesItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "glassdoor.search_companies",
            dict(input),
            "items",
            item_model=GlassdoorSearchCompaniesItem,
            data_model=GlassdoorSearchCompaniesData,
            bare=False,
            options=options,
        )
