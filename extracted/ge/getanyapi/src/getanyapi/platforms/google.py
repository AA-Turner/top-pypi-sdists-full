# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the google platform."""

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


class GoogleAiModeInput(TypedDict, total=False):
    """Input for Google AI Mode."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    prompt: Required[str]
    """The question or prompt to answer with Google AI Mode."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now. On this endpoint, a source marked `byName` in `lanes` serves only requests that name it in `source`: a request that does not name it is never answered by it, even when every other source fails, except a next page continuing a cursor it issued. Its results can differ from the other sources', so name it after testing it."""


class GoogleAiOverviewInput(TypedDict, total=False):
    """Input for Google AI Overview."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    prompt: Required[str]
    """The question or prompt to answer with a Google AI Overview."""
    requireFields: NotRequired[list[Literal["language", "scrapedAt"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `scrapedAt`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleAiOverviewPreviewInput(TypedDict, total=False):
    """Input for Google AI Overview Preview."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    prompt: Required[str]
    """The question or prompt to search Google for."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleAutocompleteInput(TypedDict, total=False):
    """Input for Google Autocomplete."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    gl: NotRequired[str]
    """Two-letter country code for result localization (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Two-letter interface and results language code for the suggestions (e.g. en, es, de). Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The partial Google search query."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleEventsInput(TypedDict, total=False):
    """Input for Google Events."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    location: NotRequired[str]
    """City, region or country to search around when the query names no place, e.g. Austin, Texas. Add the region or country after a comma to pick one of several places with the same name."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """What to look for, e.g. concerts in austin or tech conferences in san francisco. A place written into the query localizes the search, and then location has no effect."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleImagesInput(TypedDict, total=False):
    """Input for Google Images."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    autocorrect: NotRequired[bool]
    """Toggle Google spelling autocorrect (default true). Set false to search the exact query without correction."""
    gl: NotRequired[str]
    """Two-letter country code for result localization (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Two-letter interface and results language code (e.g. en, es, de). Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of images to return (1-100, default 20). Requests for 10 results or fewer are billed at a lower rate than larger requests. Range: 1 to 100. Default: 20."""
    location: NotRequired[str]
    """Fine-grained location for result localization, given as a canonical Google location string (e.g. 'New York, United States', 'London, United Kingdom'). More specific than the country-level gl."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Image search query (e.g. golden gate bridge at sunset)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[Literal["1h", "1d", "7d", "1y", "all"]]
    """Restrict results to a recent time window: 1h, 1d, 7d, 1y, or all. Default all (no time restriction)."""


class GoogleJobInput(TypedDict, total=False):
    """Input for Google Job."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    listingToken: Required[str]
    """The listingToken of one listing in a google.jobs response."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["companyRatings", "rating", "source"] | str]
    ]
    """Optional. Name companyRatings when the listing is no use to you without the employer's ratings. A listing whose google.jobs search was served by a backup source comes without ratings, and is then refused with no charge. An employer that Google shows no ratings for still comes back without them."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleJobsInput(TypedDict, total=False):
    """Input for Google Jobs."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque cursor from a previous response's nextCursor. Send it with the same query, location, gl and hl to get the next page of about 10 listings; it expires about an hour after it was issued, after which you start again from page 1."""
    gl: NotRequired[str]
    """Two-letter country code to search in (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Language code for the listings and their details (e.g. en, de, es). Outside English-speaking countries, send the local language: with en, a search there often finds no jobs. Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    location: NotRequired[str]
    """City, region or country to search around, e.g. Chicago, IL or London. Google may include nearby places."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Job title or keywords to search, e.g. registered nurse. A place written into the query ("barista in Austin, TX") also localizes the search."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleLensInput(TypedDict, total=False):
    """Input for Google Lens."""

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
    """Public URL of the image to search with."""


class GoogleLocalServicesInput(TypedDict, total=False):
    """Input for Google Local Services."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of businesses to return (1-20, default 20). Google lists at most 20 businesses for one service in one city, so there are no further pages. Range: 1 to 20."""
    location: Required[str]
    """The US city to search, with its state (e.g. Denver, CO or Austin, TX)."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The service to find businesses for, in everyday words (e.g. plumber, electrician, house cleaning, roofer)."""
    requireFields: NotRequired[
        list[
            Literal[
                "highlights",
                "hours",
                "image",
                "isOpenNow",
                "responseTime",
                "yearsInBusiness",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `yearsInBusiness` or `hours`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be null on a business that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleNewsInput(TypedDict, total=False):
    """Input for Google News."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    gl: NotRequired[str]
    """Two-letter country code for result localization (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Two-letter interface and results language code (e.g. en, es, de). Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Requested article count (1-20, default 20). Google News returns its latest matching articles and may return more or fewer than requested. Price is flat per request. Range: 1 to 20."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """News search query; supports operators like '-', 'OR', and 'site:' (e.g. bitcoin site:cnn.com)."""
    requireFields: NotRequired[list[Literal["authors"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `authors`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an article that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[str]
    """How far back to search, written as a count plus a unit: h hours, d days, w weeks, m months, y years. So 2h is the last two hours, 30d the last thirty days, 6m the last six months. Omit this field, or send 'all', to search without a time limit."""


class GooglePatentsInput(TypedDict, total=False):
    """Input for Google Patents."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The Google Patents search query."""
    requireFields: NotRequired[list[Literal["image"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `image`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a patent that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleResolveLinksInput(TypedDict, total=False):
    """Input for Google Resolve Links."""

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
    urls: Required[list[str]]
    """Google redirect links to resolve, as Google search, video, jobs or AI Overview results return them: https://www.google.com/goto?url=... or https://google.com/goto?url=...."""


class GoogleScholarInput(TypedDict, total=False):
    """Input for Google Scholar."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The Google Scholar search query."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleSearchInput(TypedDict, total=False):
    """Input for Google Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    autocorrect: NotRequired[bool]
    """Toggle Google spelling autocorrect (default true). Set false to search the exact query without correction."""
    gl: NotRequired[str]
    """Two-letter country code for result localization (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Two-letter interface and results language code (e.g. en, es, de). Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Page size to ask for. Google returns about 10 organic results per page and stopped honoring larger counts in September 2025, so a limit above 10 still returns about 10. Some sources return their whole page of about 10 whatever limit says: a page is never trimmed after the call. To go deeper, send page (about 10 results per page, each billed as a request) or use google.search_100, which returns up to about 30 ranked results (Google's first three pages) in a single call for one charge. Price is flat per request. Range: 1 to 100. Default: 10."""
    location: NotRequired[str]
    """Fine-grained location to localize results to, more specific than the country-level gl. Send it as an Active Canonical Name from Google's geo-target list: place, then each parent region, then country, with no space after each comma, e.g. 'New York,New York,United States', 'Austin,Texas,United States', 'London,England,United Kingdom'. Common variations are translated to that name when they point to exactly one place: spaces after commas, missing accents, a US state abbreviation ('Orlando, FL, United States'), or a skipped region ('Sydney, Australia'). A value that names no place, or more than one, is rejected rather than quietly searched from somewhere else."""
    page: NotRequired[int]
    """Which page of about 10 organic results to return, starting at 1. Send page 2, 3, ... to walk deeper; each page is billed as one request. Past page 1, a query restricted with site: is served only by sources that keep the restriction on later pages. Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The Google search query."""
    requireDirectLinks: NotRequired[bool]
    """Optional, default false: the cheapest source usually serves, and its results may include Google redirect links (google.com/goto) in place of the destination URL. Set true to receive only direct destination URLs. This can raise the price you are quoted and charged, because only sources that return direct links may serve, and the request is refused with no charge if every source returns redirect links."""
    requireFields: NotRequired[
        list[
            Literal[
                "aiOverview",
                "currency",
                "peopleAlsoAsk",
                "price",
                "publishedUtc",
                "question",
                "relatedSearches",
                "sitelinks",
                "sourceName",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Name the output fields this request must be able to return, for example `relatedSearches` or `publishedUtc`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a search or a result that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now. On this endpoint, a source marked `byName` in `lanes` serves only requests that name it in `source`: a request that does not name it is never answered by it, even when every other source fails, except a next page continuing a cursor it issued. Its results can differ from the other sources', so name it after testing it."""
    timeframe: NotRequired[Literal["1h", "1d", "7d", "1y", "all"]]
    """Restrict results to a recent time window: 1h, 1d, 7d, 1y, or all. Default all (no time restriction)."""


class GoogleSearch100Input(TypedDict, total=False):
    """Input for Google Search Top 30."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    autocorrect: NotRequired[bool]
    """Toggle Google spelling autocorrect (default true). Set false to search the exact query without correction."""
    gl: NotRequired[str]
    """Two-letter country code for result localization (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Two-letter interface and results language code (e.g. en, es, de). Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The Google search query."""
    requireFields: NotRequired[list[Literal["aiOverview"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `aiOverview`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a search that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[Literal["1h", "1d", "7d", "1y", "all"]]
    """Restrict results to a recent time window: 1h, 1d, 7d, 1y, or all. Default all (no time restriction)."""


class GoogleTrendingNowInput(TypedDict, total=False):
    """Input for Google Trending Now."""

    activeOnly: NotRequired[bool]
    """Return only trends that are still active, leaving out those that have already ended. Default: false."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    category: NotRequired[
        Literal[
            "Autos and Vehicles",
            "Beauty and Fashion",
            "Business and Finance",
            "Entertainment",
            "Food and Drink",
            "Games",
            "Health",
            "Hobbies and Leisure",
            "Jobs and Education",
            "Law and Government",
            "Other",
            "Pets and Animals",
            "Politics",
            "Science",
            "Shopping",
            "Sports",
            "Technology",
            "Travel and Transportation",
            "Climate",
        ]
    ]
    """Return only trends Google files under this category. Omit it for all of them."""
    geo: Required[str]
    """Where to look: an uppercase country code (US, GB, JP) or a region code of a country (US-CA, GB-ENG). Google has no Trending Now list for some smaller countries; those are refused at no charge."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["active", "categories", "endedUtc"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `categories`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[Literal["4h", "1d", "2d", "7d"]]
    """How far back a trend may have started: 4h (hours), or 1d, 2d or 7d (days). A longer window returns more trends. Default: 1d."""


class GoogleTrendsInput(TypedDict, total=False):
    """Input for Google Trends."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    geo: NotRequired[str]
    """Where the searches came from: an uppercase ISO country code (US, GB, DE) or a country subdivision (US-CA, GB-ENG). Omit it, or send worldwide, for worldwide interest. Default: worldwide."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    keywords: Required[list[str]]
    """Search terms to compare, 1 to 5, each 2 to 100 characters and without commas (e.g. ["coffee", "tea"]). Values are relative across the whole set, so the same term scores differently next to different terms."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[
        Literal["1h", "4h", "1d", "7d", "1m", "3m", "12m", "5y", "all"]
    ]
    """The window to chart, ending now: 1h, 4h, 1d or 7d (hours and days), 1m or 3m (months), 12m, 5y, or all (back to January 2004). Buckets grow with the window: minutes up to 1d, hours for 7d, days for 1m and 3m, weeks for 12m and 5y, months for all. Default: 12m."""


class GoogleTrendsRegionsInput(TypedDict, total=False):
    """Input for Google Trends Regions."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    geo: NotRequired[str]
    """Where to break interest down: an uppercase ISO country code (US, GB, DE) for one row per state or province of that country. Omit it, or send worldwide, for one row per country. Default: worldwide."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    keywords: Required[list[str]]
    """Search terms to compare, 1 to 5, each 2 to 100 characters and without commas (e.g. ["coffee", "tea"]). One term gives each place a 0-100 interest score; several give each place the share of searches each term took there."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[
        Literal["1h", "4h", "1d", "7d", "1m", "3m", "12m", "5y", "all"]
    ]
    """The window to measure, ending now: 1h, 4h, 1d or 7d (hours and days), 1m or 3m (months), 12m, 5y, or all (back to January 2004). Default: 12m."""


class GoogleTrendsRelatedInput(TypedDict, total=False):
    """Input for Google Trends Related Queries."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    geo: NotRequired[str]
    """Where the searches came from: an uppercase ISO country code (US, GB, DE) or a country subdivision (US-CA, GB-ENG). Omit it, or send worldwide, for searches from everywhere. Default: worldwide."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    keyword: Required[str]
    """The search term to look around, 2 to 100 characters and without commas (e.g. coffee, or running shoes)."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    searchType: NotRequired[Literal["web", "images", "news", "youtube", "shopping"]]
    """Which Google searches to read: web, images, news, youtube or shopping. Default: web."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[
        Literal["1h", "4h", "1d", "7d", "1m", "3m", "12m", "5y", "all"]
    ]
    """The window to look at, ending now: 1h, 4h, 1d or 7d (hours and days), 1m or 3m (months), 12m, 5y, or all (back to January 2004). Rising queries compare this window with the one before it. Default: 12m."""


class GoogleVideosInput(TypedDict, total=False):
    """Input for Google Videos."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    autocorrect: NotRequired[bool]
    """Toggle Google spelling autocorrect (default true). Set false to search the exact query without correction."""
    gl: NotRequired[str]
    """Two-letter country code for result localization (e.g. us, gb, de). Default: us."""
    hl: NotRequired[str]
    """Two-letter interface and results language code (e.g. en, es, de). Default: en."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    location: NotRequired[str]
    """Fine-grained location for result localization, given as a canonical Google location string (e.g. 'New York, United States', 'London, United Kingdom'). More specific than the country-level gl."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The video search query."""
    requireFields: NotRequired[list[Literal["source"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `source`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a record that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[Literal["1h", "1d", "7d", "1y", "all"]]
    """Restrict results to a recent time window: 1h, 1d, 7d, 1y, or all. Default all (no time restriction)."""


class GoogleAiModeData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    answer: str = Field(
        description="The answer as plain text, as Google generated it for this search. Length and coverage vary between searches on the same prompt. Populated whenever the provider has data for the entity."
    )
    answer_markdown: str = Field(
        alias="answerMarkdown",
        description="The answer in Markdown when Google returns a Markdown rendering, otherwise the same text as answer. Populated whenever the provider has data for the entity.",
    )
    citations: list[GoogleAiModeCitation] = Field(
        description="The sources Google cited for this search, in the order it returned them. Google recomputes the set per search, so counts and membership vary between calls on the same prompt."
    )
    prompt: str = Field(
        description="The prompt answered by the upstream search experience. Populated whenever the provider has data for the entity."
    )


class GoogleAiModeCitation(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str = Field(description="The cited source title.")
    url: str = Field(description="The cited source URL.")


class GoogleAiOverviewData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    answer: str = Field(
        description="The AI Overview answer as plain text, as generated for this scrape. Populated whenever the provider has data for the entity."
    )
    answer_markdown: str = Field(
        alias="answerMarkdown",
        description="The same answer in Markdown, preserving the headings and lists Google rendered. Populated whenever the provider has data for the entity.",
    )
    citations: list[GoogleAiOverviewCitation] = Field(
        description="Every source Google listed with a usable URL for this overview, in Google's own order. References without a URL are omitted. This is the full list behind the overview, not only the few sources Google renders inline before the list is expanded, so it is routinely longer than what a reader sees at a glance."
    )
    language: str | None = Field(
        default=None,
        description="Two-letter language code the overview was generated in.",
    )
    prompt: str = Field(
        description="The prompt Google answered. Populated whenever the provider has data for the entity."
    )
    scraped_at: str | None = Field(
        default=None,
        alias="scrapedAt",
        description="When this overview was captured, ISO 8601 UTC. Because Google regenerates the overview per search, this identifies which generation the other fields describe.",
    )


class GoogleAiOverviewCitation(BaseModel):
    model_config = ConfigDict(extra="allow")

    index: int | None = Field(
        default=None,
        description="Google's position for this source within the overview, starting at 1.",
    )
    title: str = Field(
        description="The cited source title as Google presented it, which may carry a trailing date and snippet."
    )
    url: str = Field(
        description="The cited source URL. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL."
    )


class GoogleAiOverviewPreviewData(BaseModel):
    answer: str = Field(
        description="The overview text visible before Show more, as plain text. Google cuts the preview where the fold falls, so it often ends mid-sentence. When Google shows the whole overview with no Show more button, this is the whole overview. Populated whenever the provider has data for the entity."
    )
    citations: list[GoogleAiOverviewPreviewCitation] = Field(
        description="The sources linked in the visible part of the overview, in page order. This is only what shows before Show more, so it is usually shorter than the full source list google.ai_overview returns. Populated whenever the provider has data for the entity."
    )
    prompt: str = Field(
        description="The prompt Google answered. Populated whenever the provider has data for the entity."
    )


class GoogleAiOverviewPreviewCitation(BaseModel):
    model_config = ConfigDict(extra="allow")

    index: int | None = Field(
        default=None,
        description="The link's position in the visible overview, starting at 1.",
    )
    title: str = Field(
        description="The link text or source name Google showed. Empty when Google showed the link without text."
    )
    url: str = Field(description="The linked source URL.")


class GoogleAutocompleteData(BaseModel):
    query: str = Field(description="The partial query that was searched.")
    suggestions: list[GoogleAutocompleteSuggestion] = Field(
        description="Autocomplete suggestion records. Populated whenever the provider has data for the entity."
    )


class GoogleAutocompleteSuggestion(BaseModel):
    model_config = ConfigDict(extra="allow")

    value: str = Field(
        description="Suggested query text. Populated whenever the provider has data for the entity."
    )


class GoogleEventsData(BaseModel):
    items: list[GoogleEventsItem] = Field(
        description="Every event Google shows for the query, in Google's order. Google returns them all on one page."
    )


class GoogleEventsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None,
        description="Where the event is, usually the city and region, e.g. Austin, TX.",
    )
    category: str | None = Field(
        default=None, description="Kind of event Google gives, e.g. Rock concert."
    )
    date_text: str | None = Field(
        default=None,
        alias="dateText",
        description="Day of the event as Google displays it, e.g. Fri, Dec 11, Today or Tomorrow.",
    )
    entity_id: str | None = Field(
        default=None,
        alias="entityId",
        description="Google Knowledge Graph id of the event, e.g. /g/11zfk2kv87.",
    )
    image: str | None = Field(default=None, description="Event thumbnail image URL.")
    is_free: bool | None = Field(
        default=None,
        alias="isFree",
        description="True when Google marks the event free. Null when Google says nothing about it.",
    )
    link: str | None = Field(
        default=None,
        description="Event or ticket page on the site that lists it, exactly as Google links it. Null when Google links none.",
    )
    position: int | None = Field(
        default=None, description="1-based rank of the event in Google's list."
    )
    price: float | None = Field(
        default=None,
        description="Numeric price in the currency of priceText, e.g. 28. Null when Google shows no numeric price.",
    )
    price_text: str | None = Field(
        default=None,
        alias="priceText",
        description="Price as Google displays it, with its currency, e.g. $28 or Free. Null when Google shows no price.",
    )
    seller: str | None = Field(
        default=None,
        description="Domain of the site that link points to, e.g. ticketmaster.com.",
    )
    start_text: str | None = Field(
        default=None,
        alias="startText",
        description="Start date and time as Google displays it, in the venue's local time and without a year, e.g. Dec 11, 9:00 PM. Only the date when Google shows no time.",
    )
    title: str = Field(
        description="Event name. Populated whenever the provider has data for the entity."
    )
    venue: str | None = Field(default=None, description="Name of the venue.")
    venue_entity_id: str | None = Field(
        default=None,
        alias="venueEntityId",
        description="Google Knowledge Graph id of the venue, e.g. /m/05yxfd8.",
    )
    venue_map_url: str | None = Field(
        default=None, alias="venueMapUrl", description="Google Maps link to the venue."
    )


class GoogleImagesData(BaseModel):
    items: list[GoogleImagesItem] = Field(
        description="Image result records: image URL, dimensions, title, and the source page it appears on. Populated whenever the provider has data for the entity."
    )


class GoogleImagesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(default=None, description="Full image height in pixels.")
    position: int | None = Field(
        default=None,
        description="One-based position of this image in Google's result order.",
    )
    source: str | None = Field(
        default=None,
        description="Host domain of the page the image appears on. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    source_url: str | None = Field(
        default=None,
        alias="sourceUrl",
        description="URL of the page the image appears on. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    thumbnail_url: str | None = Field(
        default=None,
        alias="thumbnailUrl",
        description="URL to a thumbnail of the image.",
    )
    title: str = Field(
        description="Image result title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Direct URL to the full-size image. Populated whenever the provider has data for the entity."
    )
    width: int | None = Field(default=None, description="Full image width in pixels.")


class GoogleJobData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    apply_options: list[GoogleJobApplyOption] | None = Field(
        default=None,
        alias="applyOptions",
        description="Where the job can be applied for. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    company_name: str | None = Field(
        default=None,
        alias="companyName",
        description="Hiring company. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    company_ratings: list[GoogleJobCompanyRating] | None = Field(
        default=None,
        alias="companyRatings",
        description="The employer's ratings on review sites, as Google shows them; empty or missing when Google shows none or a backup source served the google.jobs search.",
    )
    description: str | None = Field(
        default=None,
        description="The job description as plain text, usually the whole one Google holds. When a backup source served the google.jobs search, it is the text that search gave, which can be an excerpt of about 400 characters. A few postings reach Google already shortened by the job board and end in [...]. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    extensions: list[str] | None = Field(
        default=None,
        description='The posting details Google shows, in its order and wording, e.g. ["7 days ago", "Full-time", "Health insurance"]: when it was posted, pay, job type and benefits, each only when Google shows it.',
    )
    job_id: str | None = Field(
        default=None, alias="jobId", description="Google's id for the listing."
    )
    location: str | None = Field(
        default=None, description="Job location as Google shows it, e.g. Chicago, IL."
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    via: str | None = Field(
        default=None,
        description="The site Google found the listing on, e.g. LinkedIn or Indeed.",
    )


class GoogleJobApplyOption(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None, description="Label, e.g. Apply on LinkedIn."
    )
    url: str | None = Field(
        default=None,
        description="Apply link with Google's tracking parameters removed. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL.",
    )


class GoogleJobCompanyRating(BaseModel):
    model_config = ConfigDict(extra="allow")

    rating: float | None = Field(
        default=None, description="Employer star rating on that site."
    )
    reviews: int | None = Field(
        default=None,
        description="Number of reviews on that site. Rounded when Google shows an abbreviated count: 8.9K becomes 8900.",
    )
    source: str | None = Field(
        default=None, description="Review site, e.g. Glassdoor or Indeed."
    )
    url: str | None = Field(
        default=None,
        description="The employer's page on that site, with Google's tracking parameters removed. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL.",
    )


class GoogleJobsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[GoogleJobsItem] = Field(
        description="Job listings in Google's order. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of listings, or null when there are no more. Pass it back as cursor with the same query, location, gl and hl.",
    )


class GoogleJobsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    apply_options: list[GoogleJobsApplyOption] | None = Field(
        default=None,
        alias="applyOptions",
        description="Where the job can be applied for. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    company_name: str | None = Field(
        default=None,
        alias="companyName",
        description="Hiring company. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    description: str | None = Field(
        default=None,
        description="Job description as plain text. Usually the full text, but for some listings (seen on German searches) Google shows only an excerpt of about 400 characters that can stop mid-word; google.job with this listing's listingToken usually returns the whole description Google holds, but only this same text when a backup source served the search. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    extensions: list[str] | None = Field(
        default=None,
        description='The posting details Google shows, in its order and wording, e.g. ["2 days ago", "36.50-58.40 an hour", "Full-time", "Health insurance"]: when it was posted, pay, job type and benefits, each only when Google shows it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    job_id: str | None = Field(
        default=None,
        alias="jobId",
        description="Google's id for the listing. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    listing_token: str | None = Field(
        default=None,
        alias="listingToken",
        description="Token for this listing; pass it to google.job as listingToken for the listing with employer ratings. A listing from a backup source never comes with ratings. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    location: str | None = Field(
        default=None,
        description="Job location as Google shows it, e.g. Chicago, IL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    position: int | None = Field(
        default=None,
        description="1-based rank of the listing across pages (page 2 starts at 11). When a backup source served the search, it starts at 1 again on every page.",
    )
    title: str = Field(
        description="Job title. Populated whenever the provider has data for the entity."
    )
    via: str | None = Field(
        default=None,
        description="The site Google found the listing on, e.g. LinkedIn or Indeed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class GoogleJobsApplyOption(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None, description="Label, e.g. Apply on LinkedIn."
    )
    url: str | None = Field(
        default=None,
        description="Apply link with Google's tracking parameters removed. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL.",
    )


class GoogleLensData(BaseModel):
    results: list[GoogleLensResult] = Field(
        description="Visual match result records. Populated whenever the provider has data for the entity."
    )
    url: str = Field(description="The input image URL that was searched.")


class GoogleLensResult(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    image: str | None = Field(default=None, description="Matched image URL.")
    link: str = Field(
        description="URL to the matching web page. Populated whenever the provider has data for the entity."
    )
    source: str | None = Field(default=None, description="Source site name.")
    thumbnail_url: str | None = Field(
        default=None,
        alias="thumbnailUrl",
        description="Thumbnail image URL for the match.",
    )
    title: str = Field(
        description="Title of the matching web page. Populated whenever the provider has data for the entity."
    )


class GoogleLocalServicesData(BaseModel):
    items: list[GoogleLocalServicesItem] = Field(
        description="Businesses Google lists in Local Services ads for the service and location, in Google's order. Populated whenever the provider has data for the entity."
    )


class GoogleLocalServicesItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bid: str | None = Field(
        default=None,
        description="Google Local Services business id (bid). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    category: str | None = Field(
        default=None,
        description="Google's service category for the business (e.g. Plumbers, Electricians). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    cid: str | None = Field(
        default=None,
        description="Google customer id (cid) of the business. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    highlights: list[str] | None = Field(
        default=None,
        description="Selling points the business lists, such as Flat rate pricing or Free in-home estimate. Null when this source does not report them.",
    )
    hours: str | None = Field(
        default=None,
        description="Opening status as Google shows it at request time (e.g. Open 24 hours). Null when this source does not report it.",
    )
    image: str | None = Field(
        default=None,
        description="Business logo or photo URL. Null when the business has none or this source does not report it.",
    )
    is_open_now: bool | None = Field(
        default=None,
        alias="isOpenNow",
        description="Whether the business was open when the request ran, as Google shows it. Null when this source does not report it.",
    )
    name: str = Field(
        description="Business name. Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(
        default=None,
        description="Business phone number in E.164 format (e.g. +17205550123). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    pid: str | None = Field(
        default=None,
        description="Google Local Services provider id (pid). Null when Google assigns none, which is common.",
    )
    position: int | None = Field(
        default=None,
        description="1-based position of the business in Google's list. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    profile_url: str | None = Field(
        default=None,
        alias="profileUrl",
        description="The business's Google Local Services profile page. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    rating: float | None = Field(
        default=None,
        description="Average Google star rating out of 5. Null for a business with no reviews yet. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    response_time: str | None = Field(
        default=None,
        alias="responseTime",
        description="How quickly the business usually replies, as Google shows it (e.g. Typically replies in 15 min). Null when Google shows none or this source does not report it.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of Google reviews behind the rating. Null for a business with no reviews yet. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    service_area: str | None = Field(
        default=None,
        alias="serviceArea",
        description="The area Google says the business serves (e.g. Denver). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    years_in_business: int | None = Field(
        default=None,
        alias="yearsInBusiness",
        description='Years in business as Google shows it ("8+ years in business" reads 8). Null when Google shows none or this source does not report it.',
    )


class GoogleNewsData(BaseModel):
    items: list[GoogleNewsItem] = Field(
        description="Article records: headline, source name, article link, and publish time. Populated whenever the provider has data for the entity."
    )


class GoogleNewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    authors: list[str] | None = Field(
        default=None,
        description="Names of the article's authors as Google News credits them. Null when Google News credits no author or the source that answered does not report authors. Name authors in requireFields to be served only by a source that reports them.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time). Some sources only show a relative age such as "4 days ago", so the value is estimated from it and can be off by up to the label\'s unit (a day, a week, a month). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    image: str | None = Field(
        default=None,
        description="Thumbnail image URL for the article. The query string carries the image identity, so it is kept.",
    )
    snippet: str | None = Field(
        default=None, description="Article snippet when available."
    )
    source: str | None = Field(
        default=None,
        description="Publisher name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Article headline. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Article link. Populated whenever the provider has data for the entity."
    )


class GooglePatentsData(BaseModel):
    query: str = Field(description="The query that was searched.")
    results: list[GooglePatentsResult] = Field(description="Patent result records.")


class GooglePatentsResult(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    assignee: str | None = Field(default=None, description="Patent assignee.")
    filed_utc: float | None = Field(
        default=None,
        alias="filedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    granted_utc: float | None = Field(
        default=None,
        alias="grantedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    image: str | None = Field(
        default=None, description="First patent figure thumbnail image URL."
    )
    inventor: str | None = Field(
        default=None, description="Named inventor or inventors."
    )
    language: str | None = Field(
        default=None, description="Two-letter language code of the patent document."
    )
    link: str = Field(
        description="URL to the patent. Populated whenever the provider has data for the entity."
    )
    pdf_url: str | None = Field(
        default=None, alias="pdfUrl", description="URL to an available patent PDF."
    )
    priority_utc: float | None = Field(
        default=None,
        alias="priorityUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    publication_number: str = Field(
        alias="publicationNumber",
        description="Patent publication number (e.g. US11303135B2). Populated whenever the provider has data for the entity.",
    )
    published_utc: float | None = Field(
        default=None,
        alias="publishedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    snippet: str | None = Field(
        default=None, description="Short patent description snippet."
    )
    title: str = Field(
        description="Patent title. Populated whenever the provider has data for the entity."
    )


class GoogleResolveLinksData(BaseModel):
    results: list[GoogleResolveLinksResult] = Field(
        description="One entry per link sent, in the order sent. A call in which no link resolves fails instead of returning entries. Populated whenever the provider has data for the entity."
    )


class GoogleResolveLinksResult(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    goto_url: str = Field(
        alias="gotoUrl",
        description="The Google redirect link as sent. A link sent as https://google.com/goto?url=... may come back as https://www.google.com/goto?url=..., the same link. Populated whenever the provider has data for the entity.",
    )
    resolved: bool = Field(
        description="Whether the destination was found. When false, url is null."
    )
    url: str | None = Field(
        description="The destination URL the link points to, or null when Google did not reveal it. Populated whenever the provider has data for the entity."
    )


class GoogleScholarData(BaseModel):
    query: str = Field(description="The query that was searched.")
    results: list[GoogleScholarResult] = Field(
        description="Academic paper result records."
    )


class GoogleScholarResult(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    cited_by: int | None = Field(
        default=None,
        alias="citedBy",
        description="Number of citations reported by Google Scholar.",
    )
    id: str | None = Field(default=None, description="Result identifier.")
    link: str = Field(
        description="URL to the paper. Populated whenever the provider has data for the entity."
    )
    pdf_url: str | None = Field(
        default=None, alias="pdfUrl", description="URL to an available PDF."
    )
    publication_info: str | None = Field(
        default=None,
        alias="publicationInfo",
        description="Authors, venue, and publication year.",
    )
    snippet: str | None = Field(
        default=None, description="Short paper description snippet."
    )
    title: str = Field(
        description="Paper title. Populated whenever the provider has data for the entity."
    )
    year: int | None = Field(default=None, description="Publication year.")


class GoogleSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ai_overview: str | None = Field(
        default=None,
        alias="aiOverview",
        description="Google's AI Overview text for the query. Absent when Google showed none or the source that answered does not report it; name aiOverview in requireFields to be served only by a source that reports it.",
    )
    people_also_ask: list[GoogleSearchPeopleAlsoAsk] | None = Field(
        default=None,
        alias="peopleAlsoAsk",
        description="Google's People also ask questions. An empty array means Google showed none; null means the source that answered cannot report them. Name peopleAlsoAsk in requireFields to be served only by a source that reports them.",
    )
    query: str
    related_searches: list[str] | None = Field(
        default=None,
        alias="relatedSearches",
        description="Google's related searches for the query. An empty array means Google showed none; null means the source that answered cannot report them. Name relatedSearches in requireFields to be served only by a source that reports them.",
    )
    results: list[GoogleSearchResult] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class GoogleSearchPeopleAlsoAsk(BaseModel):
    model_config = ConfigDict(extra="allow")

    question: str = Field(description="The question.")


class GoogleSearchResult(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str | None = Field(
        default=None,
        description='Currency symbol or code of price as Google shows it, e.g. "$". null when there is no price or the source that answered cannot report it.',
    )
    link: str = Field(
        description="The result's destination URL. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL. Populated whenever the provider has data for the entity."
    )
    position: int
    price: float | None = Field(
        default=None,
        description="Price Google shows on the result, in currency. null when Google shows none or the source that answered cannot report it. Name price in requireFields to be served only by a source that reports it.",
    )
    published_utc: int | None = Field(
        default=None,
        alias="publishedUtc",
        description='Page date Google shows for the result. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. null when Google shows no date, shows only a relative age such as "3 days ago", or the source that answered cannot report it. Name publishedUtc in requireFields to be served only by a source that reports it.',
    )
    sitelinks: list[GoogleSearchSitelink] | None = Field(
        default=None,
        description="Links Google shows under the result into the same site. An empty array means Google showed none; null means the source that answered cannot report them. Name sitelinks in requireFields to be served only by a source that reports them.",
    )
    snippet: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    source_name: str | None = Field(
        default=None,
        alias="sourceName",
        description="The site or publisher name Google shows above the result, e.g. The New York Times. null when the source that answered cannot report it. Name sourceName in requireFields to be served only by a source that reports it.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class GoogleSearchSitelink(BaseModel):
    model_config = ConfigDict(extra="allow")

    link: str = Field(description="The sitelink's URL.")
    title: str = Field(description="The sitelink's text.")


class GoogleSearch100Data(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ai_overview: str | None = Field(
        default=None,
        alias="aiOverview",
        description="Google's AI Overview text for this query, when Google showed one. Absent when it did not, or when the source that served this call cannot return it; name aiOverview in requireFields to be served only by a source that can.",
    )
    query: str = Field(description="The search query these results answer.")
    results: list[GoogleSearch100Result] = Field(
        description="Organic results in Google's own order, position 1 first. Populated whenever the provider has data for the entity."
    )


class GoogleSearch100Result(BaseModel):
    model_config = ConfigDict(extra="allow")

    link: str = Field(
        description="The destination URL. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL. Populated whenever the provider has data for the entity."
    )
    position: int = Field(
        description="Absolute rank across the whole result set, counting from 1 - not restarted per page. Populated whenever the provider has data for the entity."
    )
    snippet: str = Field(description="Google's summary text for the result.")
    title: str = Field(
        description="The result's headline as Google renders it. Populated whenever the provider has data for the entity."
    )


class GoogleTrendingNowData(BaseModel):
    geo: str = Field(description="The place the list is for: the code you sent.")
    timeframe: str = Field(
        description="The window the list covers: the timeframe you sent, or 1d when you sent none."
    )
    trends: list[GoogleTrendingNowTrend] = Field(
        description="Every trend Google lists for the place, window and filters, in Google's order. Populated whenever the provider has data for the entity."
    )


class GoogleTrendingNowTrend(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    active: bool | None = Field(
        default=None,
        description="Whether the trend is still active, or null when the source does not report it.",
    )
    categories: list[str] | None = Field(
        default=None,
        description="The categories Google files the trend under, in the words the category input takes, or null when the source does not report them.",
    )
    ended_utc: float | None = Field(
        default=None,
        alias="endedUtc",
        description="When the trend ended, or null while it is still active or when the source does not report it. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    growth_percent: int = Field(
        alias="growthPercent",
        description="How much searches rose over the usual level, in percent. Google stops counting at 1000, which means 1,000% or more. Populated whenever the provider has data for the entity.",
    )
    query: str = Field(
        description="The search that is trending. Populated whenever the provider has data for the entity."
    )
    related_queries: list[str] = Field(
        alias="relatedQueries",
        description="The searches Google groups into this trend, the trending search itself included. Populated whenever the provider has data for the entity.",
    )
    search_volume: int = Field(
        alias="searchVolume",
        description="About how many searches the trend has had, as the lower end of the range Google shows: 20000 means 20,000 or more. Populated whenever the provider has data for the entity. Minimum: 0.",
    )
    started_utc: float = Field(
        alias="startedUtc",
        description="When the trend started. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )


class GoogleTrendsData(BaseModel):
    geo: str = Field(
        description="The place the series cover: the country or subdivision code you sent, or worldwide."
    )
    series: list[GoogleTrendsSerie] = Field(
        description="One series per search term, in the order you sent the terms. All series share one 0-100 scale. Populated whenever the provider has data for the entity."
    )
    timeframe: str = Field(
        description="The window the series cover: the timeframe you sent, or 12m when you sent none."
    )


class GoogleTrendsSerie(BaseModel):
    model_config = ConfigDict(extra="allow")

    keyword: str = Field(
        description="The search term this series charts. Populated whenever the provider has data for the entity."
    )
    points: list[GoogleTrendsPoint] = Field(
        description="One point per time bucket, oldest first. Populated whenever the provider has data for the entity."
    )


class GoogleTrendsPoint(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    partial: bool | None = Field(
        default=None,
        description="True when Google is still counting this bucket, normally the newest one, so it reads lower than it will end. Present only when the source reports it.",
    )
    start_utc: float = Field(
        alias="startUtc",
        description="Start of the time bucket. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    value: int = Field(
        description="Search interest in this bucket on Google's 0-100 scale, where 100 is the peak of any term in the response and 0 means there was not enough data. Populated whenever the provider has data for the entity. Range: 0 to 100."
    )


class GoogleTrendsRegionsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    geo: str = Field(
        description="The place broken down: the country code you sent, or worldwide."
    )
    regions: list[GoogleTrendsRegionsRegion] = Field(
        description="One row per country (worldwide) or per state or province (a country), for the places Google Trends holds data for. Places without enough searches are left out. Populated whenever the provider has data for the entity."
    )
    timeframe: str = Field(
        description="The window measured: the timeframe you sent, or 12m when you sent none."
    )
    value_type: Literal["index", "share"] | str = Field(
        alias="valueType",
        description="What each value means. index (one term): the place's search interest on a 0-100 scale, where 100 is the place where the term is most popular as a fraction of all its searches. share (several terms): the percentage of the place's searches for these terms that each term took, so a place's values add up to about 100.",
    )


class GoogleTrendsRegionsRegion(BaseModel):
    model_config = ConfigDict(extra="allow")

    geo: str = Field(
        description="The place's code: an ISO country code (SG) worldwide, or a subdivision code (US-WY) inside a country. Populated whenever the provider has data for the entity."
    )
    name: str = Field(
        description="The place's English name (Wyoming). Populated whenever the provider has data for the entity."
    )
    values: list[GoogleTrendsRegionsValue] = Field(
        description="One value per search term, in the order you sent the terms. Populated whenever the provider has data for the entity."
    )


class GoogleTrendsRegionsValue(BaseModel):
    model_config = ConfigDict(extra="allow")

    keyword: str = Field(
        description="The search term this value is for. Populated whenever the provider has data for the entity."
    )
    value: int = Field(
        description="The term's value in this place, read as valueType says: a 0-100 interest score for one term, or the term's percentage share for several. Populated whenever the provider has data for the entity. Range: 0 to 100."
    )


class GoogleTrendsRelatedData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    geo: str = Field(
        description="The place searched from: the geo you sent, or worldwide."
    )
    keyword: str = Field(description="The term you sent.")
    rising: list[GoogleTrendsRelatedRising] = Field(
        description="The related queries whose searches grew most against the window before, fastest first, up to 25. Can be empty when none grew enough. Populated whenever the provider has data for the entity."
    )
    search_type: str = Field(
        alias="searchType",
        description="The kind of Google search read: the searchType you sent, or web when you sent none.",
    )
    timeframe: str = Field(
        description="The window measured: the timeframe you sent, or 12m when you sent none."
    )
    top: list[GoogleTrendsRelatedTop] = Field(
        description="The queries most often searched together with the term, most searched first, up to 25. Google Trends works from a sample of searches, so two calls can list somewhat different queries. Populated whenever the provider has data for the entity."
    )


class GoogleTrendsRelatedRising(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    growth_percent: int | None = Field(
        default=None,
        alias="growthPercent",
        description="How much searches for the query grew, in percent (150 means up 150%). Null when Google Trends only says Breakout, which means 5,000% or more. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    query: str = Field(
        description="The related search query. Populated whenever the provider has data for the entity."
    )


class GoogleTrendsRelatedTop(BaseModel):
    model_config = ConfigDict(extra="allow")

    query: str = Field(
        description="The related search query. Populated whenever the provider has data for the entity."
    )
    score: int = Field(
        description="How often the query is searched compared with the most searched one in this list, which scores 100. Populated whenever the provider has data for the entity. Range: 0 to 100."
    )


class GoogleVideosData(BaseModel):
    query: str = Field(description="The query that was searched.")
    results: list[GoogleVideosResult] = Field(
        description="Video result records. Populated whenever the provider has data for the entity."
    )


class GoogleVideosResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    image: str | None = Field(
        default=None, description="Thumbnail image URL for the video."
    )
    link: str = Field(
        description="URL to the video. When Google withholds the destination this is a Google redirect link (google.com/goto?url=...), which google.resolve_links turns into the destination URL. Populated whenever the provider has data for the entity."
    )
    position: int | None = Field(
        default=None, description="1-based rank in the result list."
    )
    snippet: str | None = Field(default=None, description="Short description snippet.")
    source: str | None = Field(
        default=None, description="Host platform (e.g. YouTube, Vimeo)."
    )
    title: str = Field(
        description="Video title. Populated whenever the provider has data for the entity."
    )


class GoogleNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def ai_mode(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAiModeInput],
    ) -> RunResult[GoogleAiModeData]:
        """Google AI Mode

        Ask Google AI Mode a prompt and receive the cited answer it generates. AI
        Mode composes the answer at search time, so repeat calls on one prompt can
        differ in wording and in which sources are cited.

        Example:
            res = client.google.ai_mode(prompt="What is AnyAPI at getanyapi.com, and what does it offer?")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.ai_mode", dict(input), options
        )
        return parse_run_result(raw, GoogleAiModeData)

    def ai_overview(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAiOverviewInput],
    ) -> RunResult[GoogleAiOverviewData]:
        """Google AI Overview

        Ask Google Search a prompt and receive the AI Overview it generated for that
        scrape, with every source Google listed. Google regenerates the overview per
        search, so the same prompt can return different wording and a different
        source list.

        Example:
            res = client.google.ai_overview(prompt="How does photosynthesis work?")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.ai_overview", dict(input), options
        )
        return parse_run_result(raw, GoogleAiOverviewData)

    def ai_overview_preview(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAiOverviewPreviewInput],
    ) -> RunResult[GoogleAiOverviewPreviewData]:
        """Google AI Overview Preview

        Ask Google Search a prompt and receive the AI Overview as a searcher first
        sees it, before selecting Show more: the opening text and the sources linked
        inside it. When Google shows the whole overview without a Show more button,
        that is what you receive. For the complete expanded overview with every
        source Google listed, use google.ai_overview.

        Example:
            res = client.google.ai_overview_preview(prompt="How does photosynthesis work?")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.ai_overview_preview", dict(input), options
        )
        return parse_run_result(raw, GoogleAiOverviewPreviewData)

    def autocomplete(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAutocompleteInput],
    ) -> RunResult[GoogleAutocompleteData]:
        """Google Autocomplete

        Get Google search autocomplete suggestions for a partial query (keyword
        ideas).

        Example:
            res = client.google.autocomplete(query="best coff")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.autocomplete", dict(input), options
        )
        return parse_run_result(raw, GoogleAutocompleteData)

    def events(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleEventsInput],
    ) -> RunResult[GoogleEventsData]:
        """Google Events

        Search Google Events, the concerts, festivals, conferences, meetups and
        shows Google gathers from Ticketmaster, Eventbrite, Bandsintown, Songkick,
        venue sites and other listings, and get every event Google shows for the
        query in one call, usually 20 to 30: title, date and start time, venue with
        its Google Maps link, address, the event or ticket page and the site it is
        on, image, price or free when Google shows it, and category. Write the place
        into the query ("concerts in austin") or send location.

        Example:
            res = client.google.events(query="concerts in austin")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.events", dict(input), options
        )
        return parse_run_result(raw, GoogleEventsData)

    def images(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleImagesInput],
    ) -> RunResult[GoogleImagesData]:
        """Google Images

        Run a Google Images search and get structured results: image URLs,
        dimensions, titles, and source pages.

        Example:
            res = client.google.images(gl="us", hl="en", limit=5, query="golden retriever")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.images", dict(input), options
        )
        return parse_run_result(raw, GoogleImagesData)

    def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleJobInput]
    ) -> RunResult[GoogleJobData]:
        """Google Job

        Fetch one Google Jobs listing by the listingToken that google.jobs returns:
        title, company, location, the site it was found on, the description, apply
        links on every board that carries it, the posting details Google shows
        (posted, pay, job type, benefits), and the employer's ratings on review
        sites such as Glassdoor and Indeed when Google shows them. The description
        is usually the full text. When the search was served by a backup source, it
        is the text the search gave, without ratings.

        Example:
            res = client.google.job(listingToken="gcb1.eyJ2IjoxLCJvcCI6Imdvb2dsZV9qb2JzX2xpc3RpbmciLCJzY29wZSI6InctN2lTM2lzV09LSUhqZTMwaVR5NkEiLCJxIjoicmVnaXN0ZXJlZCBudXJzZSIsImZjIjoiRXN3QkNvd0JRVXBwVkRSMFRGVnBlamxoVFdaQ2FVZHpiMWh4Y0cxVE1TMDBlV2c1UWxWSFZpMWpjelpYVmtOaFpUSjBXbmRQT0ZCQ01VWXlURFl5TWs0NFgyOVFTM1pEVjFSaU5VRkZhR1JzYTBGTU1IUnRPR0Z2V1ZaemFGUk5XRlJRVTFSU2JETkZSaTFOVUV4eVkwcDJTbGd0YkZWUlZXTktjMHhMYjBWdWFHWjFPRFpZUldoUFFtVnlaRk5tYlhVU0YzbHNYMU5oZEdvM1FYRmhjbWt0WjFBME9UTlJMVkZ6R2lKQlJITnlPV1pVV2pGS05XbENSMnRyUTJkelNqbGhkelpIVnkxT1RscE1NbU5CIiwiZWkiOiJ5bF9TYXRqN0FxYXJpLWdQNDkzUS1RcyIsImlkIjoiMFRHZ0p6WW1XT0drWFZCR0FBQUFBQT09IiwidmVkIjoiMmFoVUtFd2pZaUlQeGlMLVhBeFdtMVFJSEhlTXVOTDhRcDR3Q2VnUUlKUkFCIn0")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.job", dict(input), options
        )
        return parse_run_result(raw, GoogleJobData)

    def jobs(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleJobsInput]
    ) -> RunResult[GoogleJobsData]:
        """Google Jobs

        Search Google Jobs, the job listings Google gathers from LinkedIn, Indeed,
        ZipRecruiter, company career sites and other boards, and get about 10
        listings per call: title, company, location, the site it was found on, the
        full description, apply links on every board that carries it, and the
        posting details Google shows (posted, pay, job type, benefits). Each listing
        carries a listingToken you can pass to google.job for the full description
        and employer ratings. When a backup source served the search, the
        description can be shortened and google.job adds neither the rest nor
        ratings. Send nextCursor back as cursor to walk further pages.

        Example:
            res = client.google.jobs(gl="us", hl="en", location="Chicago, IL", query="registered nurse")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.jobs", dict(input), options
        )
        return parse_run_result(raw, GoogleJobsData)

    def iter_jobs(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleJobsInput]
    ) -> Paginator[GoogleJobsItem, GoogleJobsData]:
        """Iterate Google Jobs results, following pagination cursors.

        Yields validated `GoogleJobsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "google.jobs",
            dict(input),
            "items",
            item_model=GoogleJobsItem,
            data_model=GoogleJobsData,
            bare=False,
            options=options,
        )

    def lens(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleLensInput]
    ) -> RunResult[GoogleLensData]:
        """Google Lens

        Reverse image search: find web pages and visual matches for an image URL.

        Example:
            res = client.google.lens(url="https://i.imgur.com/HBrB8p0.png")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.lens", dict(input), options
        )
        return parse_run_result(raw, GoogleLensData)

    def local_services(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleLocalServicesInput],
    ) -> RunResult[GoogleLocalServicesData]:
        """Google Local Services

        Find the businesses Google lists in Local Services ads for a service in a US
        city (plumbers, electricians, cleaners...): up to 20 per request, each with
        phone, star rating, review count, category, service area and Google profile
        link.

        Example:
            res = client.google.local_services(limit=5, location="Denver, CO", query="plumber")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.local_services", dict(input), options
        )
        return parse_run_result(raw, GoogleLocalServicesData)

    def news(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleNewsInput]
    ) -> RunResult[GoogleNewsData]:
        """Google News

        Search Google News by keyword and get recent news articles: headline,
        source, link, and publish time.

        Example:
            res = client.google.news(gl="us", hl="en", query="openai")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.news", dict(input), options
        )
        return parse_run_result(raw, GoogleNewsData)

    def patents(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GooglePatentsInput],
    ) -> RunResult[GooglePatentsData]:
        """Google Patents

        Search Google Patents with title, patent number, inventor, assignee, key
        dates, and PDF link.

        Example:
            res = client.google.patents(query="wireless charging")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.patents", dict(input), options
        )
        return parse_run_result(raw, GooglePatentsData)

    def resolve_links(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleResolveLinksInput],
    ) -> RunResult[GoogleResolveLinksData]:
        """Google Resolve Links

        Turn Google redirect links (google.com/goto?url=...) into the destination
        URLs they point to. Google search, video, jobs and AI Overview results carry
        such a link in place of the destination when Google withholds it. Send up to
        100 links in one call and get each one back in the order sent, with its
        destination, or resolved false when Google would not reveal it. One price
        per call whatever the number of links; a call usually answers in under 30
        seconds and can take about a minute.

        Example:
            res = client.google.resolve_links(urls=["https://www.google.com/goto?url=CAESXAHEIkXX-k1JDF6Qm-ZU80RgctK1e1kdU0lHAgJ3GmEYXJNuaDgsSFU8mZVr16FAhiZU72RhtPVNfgRmzgSrpkhv_3XB4FyHiTxWRGeAJxe08-tV3aHUReJ4kC6m", "https://www.google.com/goto?url=CAESWwHEIkXXUR3b8PmwqSp-vpUo7COcGYqs-lcvqN4jG_We2j1tLsoCdGeHmqS3QgYaD-ZgCuRLp_DiuWLobg_oiXpEk7o6rEZVKMB7sLza0I6uWpYgj3_rJwO5POs"])
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.resolve_links", dict(input), options
        )
        return parse_run_result(raw, GoogleResolveLinksData)

    def scholar(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleScholarInput],
    ) -> RunResult[GoogleScholarData]:
        """Google Scholar

        Search Google Scholar for academic papers with title, authors, citation
        count, and PDF link.

        Example:
            res = client.google.scholar(query="attention is all you need")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.scholar", dict(input), options
        )
        return parse_run_result(raw, GoogleScholarData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleSearchInput],
    ) -> RunResult[GoogleSearchData]:
        """Google Search

        Search Google and get the organic search results (SERP): title, link,
        snippet, and position for each result, about 10 per page.

        Example:
            res = client.google.search(gl="us", hl="en", limit=10, query="best coffee maker")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.search", dict(input), options
        )
        return parse_run_result(raw, GoogleSearchData)

    def search_100(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleSearch100Input],
    ) -> RunResult[GoogleSearch100Data]:
        """Google Search Top 30

        Run a Google web search and get up to about 30 ranked organic results in one
        call, with true absolute positions rather than per-page numbering. Google
        now requires sign-in from page 4 of its results, so this reads its first
        three pages and results stop around position 30. One charge per call; when a
        backup source has to answer, the call costs more. Three pages take longer
        than one, often half a minute, so use google.search when you want the first
        page back in a second. To get Google's AI Overview, add aiOverview to
        requireFields: not every source can return it.

        Example:
            res = client.google.search_100(gl="us", hl="en", query="best crm software")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.search_100", dict(input), options
        )
        return parse_run_result(raw, GoogleSearch100Data)

    def trending_now(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendingNowInput],
    ) -> RunResult[GoogleTrendingNowData]:
        """Google Trending Now

        What people in a country or region are searching for on Google right now:
        Google's own Trending Now list, with each trend's search volume, growth,
        start time and related searches. Choose the place with geo and how far back
        to look with timeframe (the past day when omitted), and narrow the list to
        one category or to trends still active. For how one term's popularity
        changes over time, use google.trends.

        Example:
            res = client.google.trending_now(geo="US", timeframe="1d")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trending_now", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendingNowData)

    def trends(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendsInput],
    ) -> RunResult[GoogleTrendsData]:
        """Google Trends

        Google Trends interest over time for up to 5 search terms compared on one
        0-100 scale, where 100 is the peak search interest of any term in the
        window. Returns one series per term, in the order you sent them, with a
        value for every time bucket. Choose the country or region with geo
        (worldwide when omitted) and the window with timeframe (the past 12 months
        when omitted); both are echoed in the response. Interest over time only, not
        related queries or regions.

        Example:
            res = client.google.trends(geo="US", keywords=["coffee", "tea"], timeframe="12m")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trends", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendsData)

    def trends_regions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendsRegionsInput],
    ) -> RunResult[GoogleTrendsRegionsData]:
        """Google Trends Regions

        Google Trends interest by region for up to 5 search terms: one row per
        country worldwide, or per state or province inside one country, with each
        term's value there. One term gives each place a 0-100 interest score;
        several give the share of searches each term took in that place. Choose the
        country with geo (worldwide when omitted) and the window with timeframe (the
        past 12 months when omitted); both are echoed in the response. Places
        without enough searches are left out. Regions only, not interest over time
        or cities.

        Example:
            res = client.google.trends_regions(geo="US", keywords=["coffee"], timeframe="12m")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trends_regions", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendsRegionsData)

    def trends_related(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendsRelatedInput],
    ) -> RunResult[GoogleTrendsRelatedData]:
        """Google Trends Related Queries

        What people also search for around one term on Google Trends: up to 25 top
        related queries, scored 0-100 against the most searched one, and up to 25
        rising queries with how much their searches grew in percent. Choose the
        country or region with geo (worldwide when omitted), the window with
        timeframe (the past 12 months when omitted), and Google web, image, news,
        YouTube or shopping searches with searchType; all are echoed in the
        response. Related queries only, not related topics or interest over time.

        Example:
            res = client.google.trends_related(geo="US", keyword="coffee", timeframe="12m")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trends_related", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendsRelatedData)

    def videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleVideosInput],
    ) -> RunResult[GoogleVideosData]:
        """Google Videos

        Search Google for video results (YouTube and others) with title, link,
        thumbnail, and source.

        Example:
            res = client.google.videos(gl="us", hl="en", query="lofi hip hop")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google.videos", dict(input), options
        )
        return parse_run_result(raw, GoogleVideosData)


class AsyncGoogleNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def ai_mode(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAiModeInput],
    ) -> RunResult[GoogleAiModeData]:
        """Google AI Mode

        Ask Google AI Mode a prompt and receive the cited answer it generates. AI
        Mode composes the answer at search time, so repeat calls on one prompt can
        differ in wording and in which sources are cited.

        Example:
            res = client.google.ai_mode(prompt="What is AnyAPI at getanyapi.com, and what does it offer?")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.ai_mode", dict(input), options
        )
        return parse_run_result(raw, GoogleAiModeData)

    async def ai_overview(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAiOverviewInput],
    ) -> RunResult[GoogleAiOverviewData]:
        """Google AI Overview

        Ask Google Search a prompt and receive the AI Overview it generated for that
        scrape, with every source Google listed. Google regenerates the overview per
        search, so the same prompt can return different wording and a different
        source list.

        Example:
            res = client.google.ai_overview(prompt="How does photosynthesis work?")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.ai_overview", dict(input), options
        )
        return parse_run_result(raw, GoogleAiOverviewData)

    async def ai_overview_preview(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAiOverviewPreviewInput],
    ) -> RunResult[GoogleAiOverviewPreviewData]:
        """Google AI Overview Preview

        Ask Google Search a prompt and receive the AI Overview as a searcher first
        sees it, before selecting Show more: the opening text and the sources linked
        inside it. When Google shows the whole overview without a Show more button,
        that is what you receive. For the complete expanded overview with every
        source Google listed, use google.ai_overview.

        Example:
            res = client.google.ai_overview_preview(prompt="How does photosynthesis work?")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.ai_overview_preview", dict(input), options
        )
        return parse_run_result(raw, GoogleAiOverviewPreviewData)

    async def autocomplete(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAutocompleteInput],
    ) -> RunResult[GoogleAutocompleteData]:
        """Google Autocomplete

        Get Google search autocomplete suggestions for a partial query (keyword
        ideas).

        Example:
            res = client.google.autocomplete(query="best coff")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.autocomplete", dict(input), options
        )
        return parse_run_result(raw, GoogleAutocompleteData)

    async def events(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleEventsInput],
    ) -> RunResult[GoogleEventsData]:
        """Google Events

        Search Google Events, the concerts, festivals, conferences, meetups and
        shows Google gathers from Ticketmaster, Eventbrite, Bandsintown, Songkick,
        venue sites and other listings, and get every event Google shows for the
        query in one call, usually 20 to 30: title, date and start time, venue with
        its Google Maps link, address, the event or ticket page and the site it is
        on, image, price or free when Google shows it, and category. Write the place
        into the query ("concerts in austin") or send location.

        Example:
            res = client.google.events(query="concerts in austin")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.events", dict(input), options
        )
        return parse_run_result(raw, GoogleEventsData)

    async def images(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleImagesInput],
    ) -> RunResult[GoogleImagesData]:
        """Google Images

        Run a Google Images search and get structured results: image URLs,
        dimensions, titles, and source pages.

        Example:
            res = client.google.images(gl="us", hl="en", limit=5, query="golden retriever")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.images", dict(input), options
        )
        return parse_run_result(raw, GoogleImagesData)

    async def job(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleJobInput]
    ) -> RunResult[GoogleJobData]:
        """Google Job

        Fetch one Google Jobs listing by the listingToken that google.jobs returns:
        title, company, location, the site it was found on, the description, apply
        links on every board that carries it, the posting details Google shows
        (posted, pay, job type, benefits), and the employer's ratings on review
        sites such as Glassdoor and Indeed when Google shows them. The description
        is usually the full text. When the search was served by a backup source, it
        is the text the search gave, without ratings.

        Example:
            res = client.google.job(listingToken="gcb1.eyJ2IjoxLCJvcCI6Imdvb2dsZV9qb2JzX2xpc3RpbmciLCJzY29wZSI6InctN2lTM2lzV09LSUhqZTMwaVR5NkEiLCJxIjoicmVnaXN0ZXJlZCBudXJzZSIsImZjIjoiRXN3QkNvd0JRVXBwVkRSMFRGVnBlamxoVFdaQ2FVZHpiMWh4Y0cxVE1TMDBlV2c1UWxWSFZpMWpjelpYVmtOaFpUSjBXbmRQT0ZCQ01VWXlURFl5TWs0NFgyOVFTM1pEVjFSaU5VRkZhR1JzYTBGTU1IUnRPR0Z2V1ZaemFGUk5XRlJRVTFSU2JETkZSaTFOVUV4eVkwcDJTbGd0YkZWUlZXTktjMHhMYjBWdWFHWjFPRFpZUldoUFFtVnlaRk5tYlhVU0YzbHNYMU5oZEdvM1FYRmhjbWt0WjFBME9UTlJMVkZ6R2lKQlJITnlPV1pVV2pGS05XbENSMnRyUTJkelNqbGhkelpIVnkxT1RscE1NbU5CIiwiZWkiOiJ5bF9TYXRqN0FxYXJpLWdQNDkzUS1RcyIsImlkIjoiMFRHZ0p6WW1XT0drWFZCR0FBQUFBQT09IiwidmVkIjoiMmFoVUtFd2pZaUlQeGlMLVhBeFdtMVFJSEhlTXVOTDhRcDR3Q2VnUUlKUkFCIn0")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.job", dict(input), options
        )
        return parse_run_result(raw, GoogleJobData)

    async def jobs(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleJobsInput]
    ) -> RunResult[GoogleJobsData]:
        """Google Jobs

        Search Google Jobs, the job listings Google gathers from LinkedIn, Indeed,
        ZipRecruiter, company career sites and other boards, and get about 10
        listings per call: title, company, location, the site it was found on, the
        full description, apply links on every board that carries it, and the
        posting details Google shows (posted, pay, job type, benefits). Each listing
        carries a listingToken you can pass to google.job for the full description
        and employer ratings. When a backup source served the search, the
        description can be shortened and google.job adds neither the rest nor
        ratings. Send nextCursor back as cursor to walk further pages.

        Example:
            res = client.google.jobs(gl="us", hl="en", location="Chicago, IL", query="registered nurse")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.jobs", dict(input), options
        )
        return parse_run_result(raw, GoogleJobsData)

    def iter_jobs(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleJobsInput]
    ) -> AsyncPaginator[GoogleJobsItem, GoogleJobsData]:
        """Iterate Google Jobs results, following pagination cursors.

        Yields validated `GoogleJobsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "google.jobs",
            dict(input),
            "items",
            item_model=GoogleJobsItem,
            data_model=GoogleJobsData,
            bare=False,
            options=options,
        )

    async def lens(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleLensInput]
    ) -> RunResult[GoogleLensData]:
        """Google Lens

        Reverse image search: find web pages and visual matches for an image URL.

        Example:
            res = client.google.lens(url="https://i.imgur.com/HBrB8p0.png")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.lens", dict(input), options
        )
        return parse_run_result(raw, GoogleLensData)

    async def local_services(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleLocalServicesInput],
    ) -> RunResult[GoogleLocalServicesData]:
        """Google Local Services

        Find the businesses Google lists in Local Services ads for a service in a US
        city (plumbers, electricians, cleaners...): up to 20 per request, each with
        phone, star rating, review count, category, service area and Google profile
        link.

        Example:
            res = client.google.local_services(limit=5, location="Denver, CO", query="plumber")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.local_services", dict(input), options
        )
        return parse_run_result(raw, GoogleLocalServicesData)

    async def news(
        self, *, options: RequestOptions | None = None, **input: Unpack[GoogleNewsInput]
    ) -> RunResult[GoogleNewsData]:
        """Google News

        Search Google News by keyword and get recent news articles: headline,
        source, link, and publish time.

        Example:
            res = client.google.news(gl="us", hl="en", query="openai")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.news", dict(input), options
        )
        return parse_run_result(raw, GoogleNewsData)

    async def patents(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GooglePatentsInput],
    ) -> RunResult[GooglePatentsData]:
        """Google Patents

        Search Google Patents with title, patent number, inventor, assignee, key
        dates, and PDF link.

        Example:
            res = client.google.patents(query="wireless charging")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.patents", dict(input), options
        )
        return parse_run_result(raw, GooglePatentsData)

    async def resolve_links(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleResolveLinksInput],
    ) -> RunResult[GoogleResolveLinksData]:
        """Google Resolve Links

        Turn Google redirect links (google.com/goto?url=...) into the destination
        URLs they point to. Google search, video, jobs and AI Overview results carry
        such a link in place of the destination when Google withholds it. Send up to
        100 links in one call and get each one back in the order sent, with its
        destination, or resolved false when Google would not reveal it. One price
        per call whatever the number of links; a call usually answers in under 30
        seconds and can take about a minute.

        Example:
            res = client.google.resolve_links(urls=["https://www.google.com/goto?url=CAESXAHEIkXX-k1JDF6Qm-ZU80RgctK1e1kdU0lHAgJ3GmEYXJNuaDgsSFU8mZVr16FAhiZU72RhtPVNfgRmzgSrpkhv_3XB4FyHiTxWRGeAJxe08-tV3aHUReJ4kC6m", "https://www.google.com/goto?url=CAESWwHEIkXXUR3b8PmwqSp-vpUo7COcGYqs-lcvqN4jG_We2j1tLsoCdGeHmqS3QgYaD-ZgCuRLp_DiuWLobg_oiXpEk7o6rEZVKMB7sLza0I6uWpYgj3_rJwO5POs"])
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.resolve_links", dict(input), options
        )
        return parse_run_result(raw, GoogleResolveLinksData)

    async def scholar(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleScholarInput],
    ) -> RunResult[GoogleScholarData]:
        """Google Scholar

        Search Google Scholar for academic papers with title, authors, citation
        count, and PDF link.

        Example:
            res = client.google.scholar(query="attention is all you need")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.scholar", dict(input), options
        )
        return parse_run_result(raw, GoogleScholarData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleSearchInput],
    ) -> RunResult[GoogleSearchData]:
        """Google Search

        Search Google and get the organic search results (SERP): title, link,
        snippet, and position for each result, about 10 per page.

        Example:
            res = client.google.search(gl="us", hl="en", limit=10, query="best coffee maker")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.search", dict(input), options
        )
        return parse_run_result(raw, GoogleSearchData)

    async def search_100(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleSearch100Input],
    ) -> RunResult[GoogleSearch100Data]:
        """Google Search Top 30

        Run a Google web search and get up to about 30 ranked organic results in one
        call, with true absolute positions rather than per-page numbering. Google
        now requires sign-in from page 4 of its results, so this reads its first
        three pages and results stop around position 30. One charge per call; when a
        backup source has to answer, the call costs more. Three pages take longer
        than one, often half a minute, so use google.search when you want the first
        page back in a second. To get Google's AI Overview, add aiOverview to
        requireFields: not every source can return it.

        Example:
            res = client.google.search_100(gl="us", hl="en", query="best crm software")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.search_100", dict(input), options
        )
        return parse_run_result(raw, GoogleSearch100Data)

    async def trending_now(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendingNowInput],
    ) -> RunResult[GoogleTrendingNowData]:
        """Google Trending Now

        What people in a country or region are searching for on Google right now:
        Google's own Trending Now list, with each trend's search volume, growth,
        start time and related searches. Choose the place with geo and how far back
        to look with timeframe (the past day when omitted), and narrow the list to
        one category or to trends still active. For how one term's popularity
        changes over time, use google.trends.

        Example:
            res = client.google.trending_now(geo="US", timeframe="1d")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trending_now", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendingNowData)

    async def trends(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendsInput],
    ) -> RunResult[GoogleTrendsData]:
        """Google Trends

        Google Trends interest over time for up to 5 search terms compared on one
        0-100 scale, where 100 is the peak search interest of any term in the
        window. Returns one series per term, in the order you sent them, with a
        value for every time bucket. Choose the country or region with geo
        (worldwide when omitted) and the window with timeframe (the past 12 months
        when omitted); both are echoed in the response. Interest over time only, not
        related queries or regions.

        Example:
            res = client.google.trends(geo="US", keywords=["coffee", "tea"], timeframe="12m")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trends", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendsData)

    async def trends_regions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendsRegionsInput],
    ) -> RunResult[GoogleTrendsRegionsData]:
        """Google Trends Regions

        Google Trends interest by region for up to 5 search terms: one row per
        country worldwide, or per state or province inside one country, with each
        term's value there. One term gives each place a 0-100 interest score;
        several give the share of searches each term took in that place. Choose the
        country with geo (worldwide when omitted) and the window with timeframe (the
        past 12 months when omitted); both are echoed in the response. Places
        without enough searches are left out. Regions only, not interest over time
        or cities.

        Example:
            res = client.google.trends_regions(geo="US", keywords=["coffee"], timeframe="12m")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trends_regions", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendsRegionsData)

    async def trends_related(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleTrendsRelatedInput],
    ) -> RunResult[GoogleTrendsRelatedData]:
        """Google Trends Related Queries

        What people also search for around one term on Google Trends: up to 25 top
        related queries, scored 0-100 against the most searched one, and up to 25
        rising queries with how much their searches grew in percent. Choose the
        country or region with geo (worldwide when omitted), the window with
        timeframe (the past 12 months when omitted), and Google web, image, news,
        YouTube or shopping searches with searchType; all are echoed in the
        response. Related queries only, not related topics or interest over time.

        Example:
            res = client.google.trends_related(geo="US", keyword="coffee", timeframe="12m")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.trends_related", dict(input), options
        )
        return parse_run_result(raw, GoogleTrendsRelatedData)

    async def videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleVideosInput],
    ) -> RunResult[GoogleVideosData]:
        """Google Videos

        Search Google for video results (YouTube and others) with title, link,
        thumbnail, and source.

        Example:
            res = client.google.videos(gl="us", hl="en", query="lofi hip hop")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google.videos", dict(input), options
        )
        return parse_run_result(raw, GoogleVideosData)
