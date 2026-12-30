# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the maps platform."""

from __future__ import annotations

from typing import Any, Literal, TYPE_CHECKING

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


class MapsContactsInput(TypedDict, total=False):
    """Input for Google Maps Contacts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryFilterWords: NotRequired[list[str]]
    """Optional list of Google Maps place-category names to keep; results are limited to places whose category matches one of these. Use lowercase category names as shown on Google Maps (e.g. ["dentist", "orthodontist"]). Omit to include all categories."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Two-letter language code for the results (e.g. en). Default: en."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-20, default 20). Range: 1 to 20."""
    location: Required[str]
    """Free-text location to search in, ideally city plus country (e.g. Denver, USA)."""
    placeMinimumStars: NotRequired[
        Literal["two", "twoAndHalf", "three", "threeAndHalf", "four", "fourAndHalf"]
    ]
    """Only return places with at least this average rating: two (2+), twoAndHalf (2.5+), three (3+), threeAndHalf (3.5+), four (4+), or fourAndHalf (4.5+). Places with no reviews are excluded. Omit for no rating filter."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """What you would type in the Google Maps search bar (e.g. dentist)."""
    requireFields: NotRequired[
        list[
            Literal[
                "city",
                "countryCode",
                "language",
                "neighborhood",
                "postalCode",
                "state",
                "street",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `city` or `postalCode`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a business that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    website: NotRequired[Literal["allPlaces", "withWebsite", "withoutWebsite"]]
    """Filter places by whether they list a website: allPlaces (default), withWebsite (only places that have a website), or withoutWebsite (only places without one). Contact enrichment pulls emails and social profiles from a place's website, so withWebsite targets leads that can be enriched."""


class MapsDirectionsInput(TypedDict, total=False):
    """Input for Google Maps Directions."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    destination: Required[str]
    """End point: an address, a place name, or lat,lng coordinates, e.g. JFK Airport, New York, NY."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    origin: Required[str]
    """Start point: an address, a place name, or lat,lng coordinates. Add the city and country for the best match, e.g. Times Square, New York, NY."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    travelMode: NotRequired[Literal["driving", "transit", "walking", "cycling"]]
    """How to travel: driving (the default, with live traffic), transit (public transport, with fares and transfers), walking, or cycling. Default: driving."""


class MapsPlaceInput(TypedDict, total=False):
    """Input for Google Maps Place Lookup."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryFilterWords: NotRequired[list[str]]
    """Optional list of Google Maps place-category names to keep; the match is limited to a place whose category is one of these. Use lowercase category names as shown on Google Maps (e.g. ["coffee shop"]). Omit to allow any category and stay on the cheapest price; a category filter routes to a dearer source."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Two-letter language code for the result details (e.g. en). Default: en."""
    location: NotRequired[str]
    """Optional free-text location to scope the search, ideally city plus state or country (e.g. San Francisco, CA). Narrows the query to the best match in that area."""
    placeMinimumStars: NotRequired[
        Literal["two", "twoAndHalf", "three", "threeAndHalf", "four", "fourAndHalf"]
    ]
    """Only match a place with at least this average rating: two (2+), twoAndHalf (2.5+), three (3+), threeAndHalf (3.5+), four (4+), or fourAndHalf (4.5+). Places with no reviews are excluded. Omit this field to stay on the cheapest price; a rating floor routes to a dearer source."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The business name or search text to look up, as you would type it into the Google Maps search bar (e.g. Blue Bottle Coffee)."""
    requireFields: NotRequired[
        list[
            Literal[
                "city",
                "claimed",
                "countryCode",
                "description",
                "image",
                "neighborhood",
                "permanentlyClosed",
                "plusCode",
                "postalCode",
                "priceLevel",
                "state",
                "street",
                "temporarilyClosed",
                "timezone",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `plusCode` or `postalCode`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a place that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    website: NotRequired[Literal["allPlaces", "withWebsite", "withoutWebsite"]]
    """Filter by whether the place lists a website: allPlaces (default), withWebsite (only if it has a website), or withoutWebsite (only if it has none). Omit this field, or send allPlaces, to stay on the cheapest price; withWebsite and withoutWebsite route to a dearer source."""


class MapsPostsInput(TypedDict, total=False):
    """Input for Google Maps Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque cursor from a previous response's nextCursor; omit it for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    placeId: Required[str]
    """The Google Maps place ID of the business (e.g. ChIJByq0twMKlVQRL5HMcgiC2GA). The Google Maps Search and Place SKUs return it as placeId."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class MapsReviewsInput(TypedDict, total=False):
    """Input for Google Maps Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Two-letter language code for the wording of `publishedAgo` and `ownerResponseAgo` (e.g. en). A source may still word them in English. Review texts keep the language they were written in. Default: en."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-100, default 100). Range: 1 to 100."""
    placeId: Required[str]
    """Google Maps place ID (e.g. ChIJN1t_tDeuEmsRUsoyG83frY4) or decimal CID as a string (e.g. 10281119596374313554). Fewer sources support CIDs, so some filters and output fields may be unavailable."""
    postedLimit: NotRequired[Literal["24h", "week", "month", "year"]]
    """Only return reviews posted within this window: 24h (past 24 hours), week (past 7 days), month (past month), or year (past year). Omit for no recency filter."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "avatarUrl",
                "isLocalGuide",
                "likes",
                "origin",
                "ownerResponseAgo",
                "ownerResponseAt",
                "placeId",
                "publishedAgo",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isLocalGuide` or `placeId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a review that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    reviewsFilterString: NotRequired[str]
    """Only return reviews that Google's review search matches for this keyword or phrase. It matches whole words, case-insensitive, so mail does not match email. Omit to return all reviews (e.g. parking)."""
    sort: NotRequired[
        Literal["newest", "mostRelevant", "highestRanking", "lowestRanking"]
    ]
    """Order in which reviews are returned (e.g. newest). Default: newest."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class MapsSearchInput(TypedDict, total=False):
    """Input for Google Maps Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Two-letter language code for the results (e.g. en). Default: en."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-20, default 20). Pricing depends on the selected provider and may be flat per request. Range: 1 to 20."""
    location: Required[str]
    """Free-text location to search in, ideally city plus country (e.g. Austin, USA)."""
    placeMinimumStars: NotRequired[
        Literal["two", "twoAndHalf", "three", "threeAndHalf", "four", "fourAndHalf"]
    ]
    """Only return places with at least this average rating: two (2+), twoAndHalf (2.5+), three (3+), threeAndHalf (3.5+), four (4+), or fourAndHalf (4.5+). Places with no reviews are excluded. Omit this field to stay on the cheapest price; a rating floor routes to a dearer source."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """What you would type in the Google Maps search bar (e.g. coffee shop)."""
    requireFields: NotRequired[
        list[
            Literal[
                "cid",
                "city",
                "countryCode",
                "hours",
                "image",
                "permanentlyClosed",
                "postalCode",
                "priceLevel",
                "state",
                "street",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `cid` or `street`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a place that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    website: NotRequired[Literal["allPlaces", "withWebsite", "withoutWebsite"]]
    """Filter places by whether they list a website: allPlaces (default), withWebsite (only places that have a website), or withoutWebsite (only places without one). Omit this field, or send allPlaces, to stay on the cheapest price; withWebsite and withoutWebsite route to a dearer source."""


class MapsSearchNearbyInput(TypedDict, total=False):
    """Input for Google Maps Nearby Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    coordinates: Required[dict[str, Any]]
    """The exact map centre to search around. Use maps.search instead if you only have a place name."""
    cursor: NotRequired[str | None]
    """Opaque cursor from a previous response's nextCursor. Pass it back to get the next page of places."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Two-letter language code for the results (e.g. en). Default: en."""
    limit: NotRequired[int]
    """Accepted but does not change the page: every call returns one full Google Maps viewport of about 20 places, never trimmed, so nextCursor continues exactly where this response ended. Price is flat per request. Range: 1 to 20. Default: 20."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """What you would type in the Google Maps search bar (e.g. coffee shop)."""
    requireFields: NotRequired[
        list[
            Literal[
                "city",
                "countryCode",
                "domain",
                "neighborhood",
                "postalCode",
                "state",
                "street",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged. Name the output fields this request must be able to return, for example `street` or `countryCode`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. A named field can still be absent on a place that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    zoom: NotRequired[float]
    """Google Maps viewport zoom. Lower covers a wider area, higher focuses more tightly around the coordinates. Range: 3 to 21. Default: 13.1."""


class MapsContactsData(BaseModel):
    items: list[MapsContactsItem] = Field(
        description="Matching business records, each enriched with contact details scraped from the business website. Populated whenever the provider has data for the entity."
    )


class MapsContactsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None, description="Full formatted street address."
    )
    categories: list[str] | None = Field(
        default=None, description="Every Google Maps category listed for the business."
    )
    category: str | None = Field(default=None, description="Primary business category.")
    cid: str | None = Field(default=None, description="Google customer/place id (cid).")
    city: str | None = Field(default=None, description="City the business is in.")
    country_code: str | None = Field(
        default=None, alias="countryCode", description="Two-letter country code."
    )
    domain: str | None = Field(
        default=None, description="Registrable domain of the business website."
    )
    emails: list[str] | None = Field(
        default=None, description="Email addresses scraped from the business website."
    )
    facebooks: list[str] | None = Field(
        default=None, description="Facebook profile URLs found on the business website."
    )
    image: str | None = Field(default=None, description="Primary business photo URL.")
    instagrams: list[str] | None = Field(
        default=None,
        description="Instagram profile URLs found on the business website.",
    )
    language: str | None = Field(
        default=None,
        description="Two-letter language code of the listing Google served.",
    )
    latitude: float | None = Field(
        default=None, description="Latitude of the business in decimal degrees."
    )
    linked_ins: list[str] | None = Field(
        default=None,
        alias="linkedIns",
        description="LinkedIn profile URLs found on the business website.",
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the business in decimal degrees."
    )
    name: str = Field(
        description="Business name. Populated whenever the provider has data for the entity."
    )
    neighborhood: str | None = Field(
        default=None, description="Neighborhood the business is in."
    )
    phone: str | None = Field(
        default=None,
        description="Business phone number in E.164 format, when listed on Google Maps.",
    )
    phones: list[str] | None = Field(
        default=None,
        description="Additional phone numbers scraped from the business website.",
    )
    place_id: str = Field(
        alias="placeId",
        description="Google Maps place id (stable identifier for the business). Populated whenever the provider has data for the entity.",
    )
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="Postal code of the business."
    )
    rank: int | None = Field(
        default=None,
        description="One-based position of the business in the Google Maps result order.",
    )
    rating: float | None = Field(
        default=None, description="Average star rating out of 5."
    )
    review_count: float | None = Field(
        default=None, alias="reviewCount", description="Total number of reviews."
    )
    state: str | None = Field(
        default=None, description="State or region the business is in."
    )
    street: str | None = Field(
        default=None, description="Street portion of the address."
    )
    tiktoks: list[str] | None = Field(
        default=None, description="TikTok profile URLs found on the business website."
    )
    twitters: list[str] | None = Field(
        default=None,
        description="X/Twitter profile URLs found on the business website.",
    )
    url: str = Field(
        description="Canonical Google Maps URL for the business. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="The business website URL, when listed."
    )
    youtubes: list[str] | None = Field(
        default=None, description="YouTube channel URLs found on the business website."
    )


class MapsDirectionsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    destination: MapsDirectionsDestination = Field(
        description="The end point as Google Maps resolved it."
    )
    google_maps_url: str | None = Field(
        alias="googleMapsUrl",
        description="Google Maps link that opens these directions.",
    )
    origin: MapsDirectionsOrigin = Field(
        description="The start point as Google Maps resolved it."
    )
    routes: list[MapsDirectionsRoute] = Field(
        description="Up to three route alternatives, best first. Populated whenever the provider has data for the entity."
    )
    travel_mode: str = Field(
        alias="travelMode",
        description="Travel mode the routes are for: driving, transit, walking, or cycling.",
    )


class MapsDirectionsDestination(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    lat: float | None = Field(
        default=None,
        description="Latitude in decimal degrees, null when Google matched no place.",
    )
    lng: float | None = Field(
        default=None,
        description="Longitude in decimal degrees, null when Google matched no place.",
    )
    name: str = Field(
        description="Full name or address Google Maps resolved the end point to."
    )
    place_id: str | None = Field(
        default=None,
        alias="placeId",
        description="Google place id of the resolved point, null when Google matched no place.",
    )


class MapsDirectionsOrigin(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    lat: float | None = Field(
        default=None,
        description="Latitude in decimal degrees, null when Google matched no place.",
    )
    lng: float | None = Field(
        default=None,
        description="Longitude in decimal degrees, null when Google matched no place.",
    )
    name: str = Field(
        description="Full name or address Google Maps resolved the start point to."
    )
    place_id: str | None = Field(
        default=None,
        alias="placeId",
        description="Google place id of the resolved point, null when Google matched no place.",
    )


class MapsDirectionsRoute(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    arrival_utc: int | None = Field(
        default=None,
        alias="arrivalUtc",
        description="Transit only: arrival time. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    departure_utc: int | None = Field(
        default=None,
        alias="departureUtc",
        description="Transit only: departure time. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    distance_meters: int = Field(
        alias="distanceMeters", description="Total route length in meters."
    )
    distance_text: str | None = Field(
        default=None,
        alias="distanceText",
        description="Total length as Google Maps shows it, e.g. 382 miles.",
    )
    duration_in_traffic_seconds: int | None = Field(
        default=None,
        alias="durationInTrafficSeconds",
        description="Driving only: travel time in seconds with current traffic, null for other modes.",
    )
    duration_in_traffic_text: str | None = Field(
        default=None,
        alias="durationInTrafficText",
        description="Driving only: travel time with current traffic as Google Maps shows it.",
    )
    duration_seconds: int = Field(
        alias="durationSeconds",
        description="Travel time for the route in seconds, as Google Maps shows it for the route.",
    )
    duration_text: str | None = Field(
        default=None,
        alias="durationText",
        description="Travel time as Google Maps shows it, e.g. 5 hr 59 min.",
    )
    fare_amount: float | None = Field(
        default=None,
        alias="fareAmount",
        description="Transit only: total fare, null when Google shows none.",
    )
    fare_currency: str | None = Field(
        default=None,
        alias="fareCurrency",
        description="Transit only: ISO 4217 currency of the fare, e.g. USD.",
    )
    fare_text: str | None = Field(
        default=None,
        alias="fareText",
        description="Transit only: fare as Google Maps shows it, e.g. $11.75.",
    )
    has_tolls: bool | None = Field(
        default=None,
        alias="hasTolls",
        description="Driving only: whether the route uses toll roads, null when Google does not say.",
    )
    num_transfers: int | None = Field(
        default=None,
        alias="numTransfers",
        description="Transit only: number of changes between vehicles.",
    )
    rank: int = Field(
        description="1-based rank of the route among the alternatives; 1 is the route Google Maps recommends."
    )
    steps: list[MapsDirectionsStep] | None = Field(
        default=None, description="Turn-by-turn steps of the route in order."
    )
    summary: str | None = Field(
        default=None, description="Main roads or lines the route takes, e.g. I-5 S."
    )
    traffic_level: str | None = Field(
        default=None,
        alias="trafficLevel",
        description="Driving only: current traffic on the route, e.g. light, moderate, heavy.",
    )


class MapsDirectionsStep(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    distance_meters: int | None = Field(
        default=None,
        alias="distanceMeters",
        description="Length of the step in meters.",
    )
    distance_text: str | None = Field(
        default=None,
        alias="distanceText",
        description="Length of the step as Google Maps shows it, e.g. 0.2 mi.",
    )
    duration_seconds: int | None = Field(
        default=None,
        alias="durationSeconds",
        description="Time for the step in seconds.",
    )
    duration_text: str | None = Field(
        default=None,
        alias="durationText",
        description="Time for the step as Google Maps shows it, e.g. 3 min.",
    )
    end_lat: float | None = Field(
        default=None, alias="endLat", description="Latitude where the step ends."
    )
    end_lng: float | None = Field(
        default=None, alias="endLng", description="Longitude where the step ends."
    )
    instruction: str | None = Field(
        default=None, description="Turn-by-turn instruction, e.g. Head toward 8th Ave."
    )
    maneuver: str | None = Field(
        default=None, description="Maneuver code, e.g. straight, turn-left, ramp-right."
    )
    start_lat: float | None = Field(
        default=None, alias="startLat", description="Latitude where the step starts."
    )
    start_lng: float | None = Field(
        default=None, alias="startLng", description="Longitude where the step starts."
    )
    travel_mode: str | None = Field(
        default=None,
        alias="travelMode",
        description="Mode of this step: driving, walking, cycling, or a transit vehicle leg.",
    )


class MapsPlaceData(BaseModel):
    items: list[MapsPlaceItem] = Field(
        description="The best-matching place for the query, with available address, contact, category, rating, opening-hours, and coordinate details. Up to one element (empty when nothing matched). Populated whenever the provider has data for the entity."
    )


class MapsPlaceItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None,
        description="Full formatted street address. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    categories: list[str] | None = Field(
        default=None, description="Every Google Maps category listed for the place."
    )
    category: str | None = Field(
        default=None,
        description="Primary Google Maps category (e.g. Coffee shop). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    city: str | None = None
    claimed: bool | None = Field(
        default=None,
        description="Whether the business owner has claimed the listing on Google. Absent when the source that answered does not report it; name claimed in requireFields to be served only by a source that does.",
    )
    country_code: str | None = Field(
        default=None, alias="countryCode", description="Two-letter country code."
    )
    description: str | None = Field(
        default=None,
        description="Google's one-line description of the place. Absent when Google shows none or the source that answered does not report it.",
    )
    hours: list[MapsPlaceHour] | None = Field(
        default=None,
        description="Opening hours by day: each element is an object with the day name and its hours.",
    )
    image: str | None = Field(
        default=None, description="URL of the primary place photo."
    )
    latitude: float | None = Field(
        default=None,
        description="Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    longitude: float | None = Field(
        default=None,
        description="Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    name: str = Field(
        description="Business or place name. If no place has the name you asked for, this can be Google's closest match, a different business: compare it before you rely on the result. Populated whenever the provider has data for the entity."
    )
    neighborhood: str | None = None
    permanently_closed: bool | None = Field(
        default=None,
        alias="permanentlyClosed",
        description="Whether the place is permanently closed. Absent when the source that answered does not report it.",
    )
    phone: str | None = Field(default=None, description="Formatted phone number.")
    place_id: str | None = Field(
        default=None,
        alias="placeId",
        description="Google Maps place id. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    plus_code: str | None = Field(
        default=None, alias="plusCode", description="Google Plus Code for the location."
    )
    postal_code: str | None = Field(default=None, alias="postalCode")
    price_level: str | None = Field(
        default=None,
        alias="priceLevel",
        description="Price level indicator (e.g. a price range). Absent when the source that answered does not report it.",
    )
    rating: float | None = Field(default=None, description="Average star rating.")
    reviews_count: int | None = Field(
        default=None, alias="reviewsCount", description="Total number of reviews."
    )
    state: str | None = Field(default=None, description="State or region name.")
    street: str | None = Field(
        default=None, description="Street portion of the address."
    )
    temporarily_closed: bool | None = Field(
        default=None,
        alias="temporarilyClosed",
        description="Whether the place is temporarily closed. Absent when the source that answered does not report it; name temporarilyClosed in requireFields to be served only by a source that does.",
    )
    timezone: str | None = Field(
        default=None,
        description="IANA time zone of the place, e.g. America/Los_Angeles. Absent when the source that answered does not report it; name timezone in requireFields to be served only by a source that does.",
    )
    url: str = Field(
        description="Google Maps URL for the place. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(default=None, description="Business website URL.")


class MapsPlaceHour(BaseModel):
    model_config = ConfigDict(extra="allow")


class MapsPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[MapsPostsItem] = Field(
        description="Posts on this page, newest first, up to 10. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more pages.",
    )


class MapsPostsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    end_utc: float | None = Field(
        default=None,
        alias="endUtc",
        description="End of the offer or event the post announces. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null on posts that are not offers or events.",
    )
    images: list[str] = Field(
        description="Image URLs attached to the post; empty when it has none."
    )
    link_text: str | None = Field(
        default=None,
        alias="linkText",
        description='The call-to-action button text, e.g. "Learn more" or "View Offer", or null when the post has none.',
    )
    link_url: str | None = Field(
        default=None,
        alias="linkUrl",
        description="The post's call-to-action link (an offer page, the business's site), or null when it has none.",
    )
    start_utc: float | None = Field(
        default=None,
        alias="startUtc",
        description="Start of the offer or event the post announces. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null on posts that are not offers or events.",
    )
    text: str | None = Field(
        default=None,
        description="Post text, or null when the post has only an image. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str | None = Field(
        default=None,
        description="Post title, set on offer and event posts; null on plain updates.",
    )
    url: str = Field(
        description="Link to the post on Google. Populated whenever the provider has data for the entity."
    )


class MapsReviewsData(BaseModel):
    items: list[MapsReviewsItem] = Field(
        description="Review records: reviewer, star rating, review text (empty when the reviewer left only a rating), publish date, likes, and owner response where present. Populated whenever the provider has data for the entity."
    )


class MapsReviewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None,
        description="Reviewer display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Google Maps contributor page URL for the reviewer.",
    )
    avatar_url: str | None = Field(
        default=None, alias="avatarUrl", description="Reviewer profile photo URL."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    is_local_guide: bool | None = Field(
        default=None,
        alias="isLocalGuide",
        description="Whether the reviewer is a Google Local Guide.",
    )
    likes: int | None = Field(
        default=None, description="Number of likes on the review."
    )
    origin: str | None = Field(
        default=None, description="Source of the review (e.g. Google)."
    )
    owner_response: str | None = Field(
        default=None,
        alias="ownerResponse",
        description="Owner's reply text; empty when there is none.",
    )
    owner_response_ago: str | None = Field(
        default=None,
        alias="ownerResponseAgo",
        description="How long ago the owner replied, as Google shows it (e.g. '4 days ago'). Left out when there is no reply or the source does not report it.",
    )
    owner_response_at: str | None = Field(
        default=None,
        alias="ownerResponseAt",
        description="ISO 8601 timestamp of the owner's reply; empty when there is none. One source knows it only for the first few reviews of a call and omits it on later replies; name it in requireFields to be served by a source that returns it for every reply.",
    )
    place_id: str | None = Field(
        default=None,
        alias="placeId",
        description="Google Maps place ID for the reviewed business, when available. If you send a decimal CID, this can be the corresponding Google place ID rather than the CID.",
    )
    published_ago: str | None = Field(
        default=None,
        alias="publishedAgo",
        description="Human-relative publish time (e.g. '7 hours ago').",
    )
    rating: float | None = Field(
        default=None, description="Star rating the reviewer gave (1-5)."
    )
    review_id: str = Field(
        alias="reviewId",
        description="Stable Google review id. Populated whenever the provider has data for the entity.",
    )
    reviewer_id: str | None = Field(
        default=None,
        alias="reviewerId",
        description="Stable Google id of the reviewer.",
    )
    reviewer_reviews_count: int | None = Field(
        default=None,
        alias="reviewerReviewsCount",
        description="Total number of reviews the reviewer has written.",
    )
    text: str | None = Field(
        default=None,
        description="Review text; empty string when the reviewer left only a star rating.",
    )
    url: str | None = Field(
        default=None,
        description="Direct URL to the review on Google Maps. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class MapsSearchData(BaseModel):
    items: list[MapsSearchItem] = Field(
        description="Matching Google Maps place records. Populated whenever the provider has data for the entity."
    )


class MapsSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None, description="Full formatted street address."
    )
    categories: list[str] | None = Field(
        default=None, description="Every Google Maps category listed for the place."
    )
    category: str | None = Field(
        default=None, description="Primary place category (e.g. Coffee shop)."
    )
    cid: str | None = Field(default=None, description="Google customer/place id (cid).")
    city: str | None = Field(default=None, description="City the place is in.")
    country_code: str | None = Field(
        default=None, alias="countryCode", description="Two-letter country code."
    )
    hours: list[MapsSearchHour] | None = Field(
        default=None,
        description="Opening hours by day: each element is an object with the day name and its hours. null when the serving source does not return hours; name `hours` in `requireFields` to be served by one that does.",
    )
    image: str | None = Field(default=None, description="Primary place photo URL.")
    latitude: float | None = Field(
        default=None, description="Latitude of the place in decimal degrees."
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the place in decimal degrees."
    )
    name: str = Field(
        description="Place name. Populated whenever the provider has data for the entity."
    )
    permanently_closed: bool | None = Field(
        default=None,
        alias="permanentlyClosed",
        description="True when the place is marked permanently closed.",
    )
    phone: str | None = Field(
        default=None, description="Business phone number in E.164 format, when listed."
    )
    place_id: str = Field(
        alias="placeId",
        description="Google Maps place id (stable identifier for the place). Populated whenever the provider has data for the entity.",
    )
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="Postal code of the place."
    )
    price_level: str | None = Field(
        default=None,
        alias="priceLevel",
        description="Relative price level indicator (e.g. $, $10-20).",
    )
    rating: float | None = Field(
        default=None, description="Average star rating out of 5."
    )
    review_count: float | None = Field(
        default=None, alias="reviewCount", description="Total number of reviews."
    )
    state: str | None = Field(
        default=None, description="State or region the place is in."
    )
    street: str | None = Field(default=None, description="Street line of the address.")
    timezone: str | None = Field(
        default=None,
        description="IANA time zone of the place, e.g. America/Los_Angeles. Absent or null when the serving source does not report it.",
    )
    url: str = Field(
        description="Canonical Google Maps URL for the place. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="The place's own website URL, when listed."
    )


class MapsSearchHour(BaseModel):
    model_config = ConfigDict(extra="allow")


class MapsSearchNearbyData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[MapsSearchNearbyItem] = Field(
        description="Matching Google Maps place records, nearest the requested coordinates first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of places, or null when this search is complete. Pass it back as cursor to continue.",
    )


class MapsSearchNearbyItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None, description="Full formatted street address."
    )
    categories: list[str] | None = Field(
        default=None, description="Every Google Maps category listed for the place."
    )
    category: str | None = Field(
        default=None, description="Primary place category (e.g. Coffee shop)."
    )
    cid: str | None = Field(default=None, description="Google customer/place id (cid).")
    city: str | None = Field(default=None, description="City the place is in.")
    country_code: str | None = Field(
        default=None, alias="countryCode", description="Two-letter country code."
    )
    description: str | None = Field(
        default=None, description="Google's one-line description of the place."
    )
    domain: str | None = Field(
        default=None, description="Registrable domain of the place website."
    )
    image: str | None = Field(
        default=None, description="Thumbnail photo URL for the place."
    )
    latitude: float | None = Field(
        default=None, description="Latitude of the place in decimal degrees."
    )
    longitude: float | None = Field(
        default=None, description="Longitude of the place in decimal degrees."
    )
    name: str = Field(
        description="Place name. Populated whenever the provider has data for the entity."
    )
    neighborhood: str | None = Field(
        default=None, description="Neighborhood the place is in."
    )
    phone: str | None = Field(
        default=None, description="Business phone number, when listed."
    )
    place_id: str = Field(
        alias="placeId",
        description="Google Maps place id (stable identifier for the place). Populated whenever the provider has data for the entity.",
    )
    postal_code: str | None = Field(
        default=None, alias="postalCode", description="Postal code of the place."
    )
    rank: int | None = Field(
        default=None,
        description="One-based position of the place in the Google Maps result order.",
    )
    rating: float | None = Field(
        default=None, description="Average Google rating out of 5."
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of Google reviews the place has.",
    )
    state: str | None = Field(
        default=None,
        description="State or region the place is in, spelled in full (e.g. Texas).",
    )
    street: str | None = Field(default=None, description="Street line of the address.")
    url: str = Field(
        description="Canonical Google Maps URL for the place. Populated whenever the provider has data for the entity."
    )
    website: str | None = Field(
        default=None, description="The place's own website URL, when listed."
    )


class MapsNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def contacts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsContactsInput],
    ) -> RunResult[MapsContactsData]:
        """Google Maps Contacts

        Search Google Maps for businesses and enrich each result with contact
        details (emails, phones, and social profiles from their websites), up to 20
        records per request.

        Example:
            res = client.maps.contacts(limit=3, location="Austin, TX", placeMinimumStars="four", query="coffee shop", website="withWebsite")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.contacts", dict(input), options
        )
        return parse_run_result(raw, MapsContactsData)

    def directions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsDirectionsInput],
    ) -> RunResult[MapsDirectionsData]:
        """Google Maps Directions

        Get Google Maps directions between two places by car, transit, walking or
        bicycle: the resolved start and end points, and up to three route
        alternatives with distance, duration, live traffic time, tolls, transit fare
        and transfers, and turn-by-turn steps.

        Example:
            res = client.maps.directions(destination="Los Angeles, CA", origin="San Francisco, CA", travelMode="driving")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.directions", dict(input), options
        )
        return parse_run_result(raw, MapsDirectionsData)

    def place(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsPlaceInput]
    ) -> RunResult[MapsPlaceData]:
        """Google Maps Place Lookup

        Look up a place on Google Maps by name or search query (optionally scoped to
        a location) and get the best-matching place with available address, contact,
        rating, and coordinate details as normalized JSON. If no place has that
        name, the result can be Google's closest match, a different business:
        compare the returned name before you rely on it.

        Example:
            res = client.maps.place(location="San Francisco, CA", query="Blue Bottle Coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.place", dict(input), options
        )
        return parse_run_result(raw, MapsPlaceData)

    def posts(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsPostsInput]
    ) -> RunResult[MapsPostsData]:
        """Google Maps Posts

        Get the posts, offers and events a business has published on its Google Maps
        profile, newest first, by place ID: text, title, date, images, offer or
        event dates and the call-to-action link, a page at a time.

        Example:
            res = client.maps.posts(placeId="ChIJByq0twMKlVQRL5HMcgiC2GA")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.posts", dict(input), options
        )
        return parse_run_result(raw, MapsPostsData)

    def iter_posts(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsPostsInput]
    ) -> Paginator[MapsPostsItem, MapsPostsData]:
        """Iterate Google Maps Posts results, following pagination cursors.

        Yields validated `MapsPostsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "maps.posts",
            dict(input),
            "items",
            item_model=MapsPostsItem,
            data_model=MapsPostsData,
            bare=False,
            options=options,
        )

    def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsReviewsInput],
    ) -> RunResult[MapsReviewsData]:
        """Google Maps Reviews

        Get Google reviews for a business or place: up to 100 Google Maps reviews
        with rating, text, author, and date, by place ID.

        Example:
            res = client.maps.reviews(limit=3, placeId="ChIJN1t_tDeuEmsRUsoyG83frY4")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.reviews", dict(input), options
        )
        return parse_run_result(raw, MapsReviewsData)

    def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsSearchInput]
    ) -> RunResult[MapsSearchData]:
        """Google Maps Search

        Search Google Maps places and local businesses by query and location: name,
        rating, address, and contact details, up to 20 places per call.

        Example:
            res = client.maps.search(limit=3, location="Austin, TX", query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.search", dict(input), options
        )
        return parse_run_result(raw, MapsSearchData)

    def search_nearby(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsSearchNearbyInput],
    ) -> RunResult[MapsSearchNearbyData]:
        """Google Maps Nearby Search

        Search Google Maps around an exact latitude and longitude and get up to 20
        normalized places per call, each with the address broken into street, city,
        state, postal code and country (name those fields in requireFields when they
        must be present). Use this when you have coordinates and want the map
        viewport centred on them; use maps.search when you only have a place name.
        Pass the returned nextCursor back as cursor for the next 20 places.

        Example:
            res = client.maps.search_nearby(coordinates={"latitude": 30.2672, "longitude": -97.7431}, limit=20, query="coffee shop")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.search_nearby", dict(input), options
        )
        return parse_run_result(raw, MapsSearchNearbyData)

    def iter_search_nearby(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsSearchNearbyInput],
    ) -> Paginator[MapsSearchNearbyItem, MapsSearchNearbyData]:
        """Iterate Google Maps Nearby Search results, following pagination cursors.

        Yields validated `MapsSearchNearbyItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "maps.search_nearby",
            dict(input),
            "items",
            item_model=MapsSearchNearbyItem,
            data_model=MapsSearchNearbyData,
            bare=False,
            options=options,
        )


class AsyncMapsNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def contacts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsContactsInput],
    ) -> RunResult[MapsContactsData]:
        """Google Maps Contacts

        Search Google Maps for businesses and enrich each result with contact
        details (emails, phones, and social profiles from their websites), up to 20
        records per request.

        Example:
            res = client.maps.contacts(limit=3, location="Austin, TX", placeMinimumStars="four", query="coffee shop", website="withWebsite")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.contacts", dict(input), options
        )
        return parse_run_result(raw, MapsContactsData)

    async def directions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsDirectionsInput],
    ) -> RunResult[MapsDirectionsData]:
        """Google Maps Directions

        Get Google Maps directions between two places by car, transit, walking or
        bicycle: the resolved start and end points, and up to three route
        alternatives with distance, duration, live traffic time, tolls, transit fare
        and transfers, and turn-by-turn steps.

        Example:
            res = client.maps.directions(destination="Los Angeles, CA", origin="San Francisco, CA", travelMode="driving")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.directions", dict(input), options
        )
        return parse_run_result(raw, MapsDirectionsData)

    async def place(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsPlaceInput]
    ) -> RunResult[MapsPlaceData]:
        """Google Maps Place Lookup

        Look up a place on Google Maps by name or search query (optionally scoped to
        a location) and get the best-matching place with available address, contact,
        rating, and coordinate details as normalized JSON. If no place has that
        name, the result can be Google's closest match, a different business:
        compare the returned name before you rely on it.

        Example:
            res = client.maps.place(location="San Francisco, CA", query="Blue Bottle Coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.place", dict(input), options
        )
        return parse_run_result(raw, MapsPlaceData)

    async def posts(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsPostsInput]
    ) -> RunResult[MapsPostsData]:
        """Google Maps Posts

        Get the posts, offers and events a business has published on its Google Maps
        profile, newest first, by place ID: text, title, date, images, offer or
        event dates and the call-to-action link, a page at a time.

        Example:
            res = client.maps.posts(placeId="ChIJByq0twMKlVQRL5HMcgiC2GA")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.posts", dict(input), options
        )
        return parse_run_result(raw, MapsPostsData)

    def iter_posts(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsPostsInput]
    ) -> AsyncPaginator[MapsPostsItem, MapsPostsData]:
        """Iterate Google Maps Posts results, following pagination cursors.

        Yields validated `MapsPostsItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "maps.posts",
            dict(input),
            "items",
            item_model=MapsPostsItem,
            data_model=MapsPostsData,
            bare=False,
            options=options,
        )

    async def reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsReviewsInput],
    ) -> RunResult[MapsReviewsData]:
        """Google Maps Reviews

        Get Google reviews for a business or place: up to 100 Google Maps reviews
        with rating, text, author, and date, by place ID.

        Example:
            res = client.maps.reviews(limit=3, placeId="ChIJN1t_tDeuEmsRUsoyG83frY4")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.reviews", dict(input), options
        )
        return parse_run_result(raw, MapsReviewsData)

    async def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[MapsSearchInput]
    ) -> RunResult[MapsSearchData]:
        """Google Maps Search

        Search Google Maps places and local businesses by query and location: name,
        rating, address, and contact details, up to 20 places per call.

        Example:
            res = client.maps.search(limit=3, location="Austin, TX", query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.search", dict(input), options
        )
        return parse_run_result(raw, MapsSearchData)

    async def search_nearby(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsSearchNearbyInput],
    ) -> RunResult[MapsSearchNearbyData]:
        """Google Maps Nearby Search

        Search Google Maps around an exact latitude and longitude and get up to 20
        normalized places per call, each with the address broken into street, city,
        state, postal code and country (name those fields in requireFields when they
        must be present). Use this when you have coordinates and want the map
        viewport centred on them; use maps.search when you only have a place name.
        Pass the returned nextCursor back as cursor for the next 20 places.

        Example:
            res = client.maps.search_nearby(coordinates={"latitude": 30.2672, "longitude": -97.7431}, limit=20, query="coffee shop")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "maps.search_nearby", dict(input), options
        )
        return parse_run_result(raw, MapsSearchNearbyData)

    def iter_search_nearby(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[MapsSearchNearbyInput],
    ) -> AsyncPaginator[MapsSearchNearbyItem, MapsSearchNearbyData]:
        """Iterate Google Maps Nearby Search results, following pagination cursors.

        Yields validated `MapsSearchNearbyItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "maps.search_nearby",
            dict(input),
            "items",
            item_model=MapsSearchNearbyItem,
            data_model=MapsSearchNearbyData,
            bare=False,
            options=options,
        )
