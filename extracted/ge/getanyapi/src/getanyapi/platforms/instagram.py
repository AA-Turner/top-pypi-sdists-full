# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the instagram platform."""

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


class InstagramAccountAboutInput(TypedDict, total=False):
    """Input for Instagram About This Account."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramAudioReelsInput(TypedDict, total=False):
    """Input for Instagram Reels by Audio."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    audioId: Required[str]
    """Audio identifier from the Instagram audio page URL."""
    cursor: NotRequired[str]
    """Pagination cursor returned by a previous response."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "facebookViews",
                "locationId",
                "locationLat",
                "locationLng",
                "locationName",
                "paidPartnership",
                "productType",
                "reshares",
                "taggedUsers",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `reshares`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a reel that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramBasicProfileInput(TypedDict, total=False):
    """Input for Instagram Basic Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["bioLinks", "isBusiness", "posts", "title", "url"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `posts`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: Required[str]
    """Instagram numeric user id (the account's internal all-digits id, e.g. 314216), NOT the @handle or profile URL. Passing a handle here returns no profile."""


class InstagramCommentLikersInput(TypedDict, total=False):
    """Input for Instagram Comment Likers."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    commentId: Required[str]
    """Instagram's numeric comment id, as instagram.post_comments returns it in a comment's id. An id that is not a number is refused as invalid input, with no charge."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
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


class InstagramCommentRepliesInput(TypedDict, total=False):
    """Input for Instagram Comment Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    commentId: Required[str]
    """Instagram comment ID (a comment's id from the Instagram Post Comments endpoint)."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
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
    url: Required[str]
    """Full Instagram post or reel URL the comment belongs to, carrying the media shortcode: /p/, /reel/, /reels/, or /tv/. A profile URL such as https://www.instagram.com/username names no post, so it is refused as invalid input, with no charge."""


class InstagramEmbedInput(TypedDict, total=False):
    """Input for Instagram Profile Embed."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramFindHashtagsInput(TypedDict, total=False):
    """Input for Instagram Hashtag Finder."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to find hashtags for, in any language, with or without a leading #. One call returns one page of results; there is no next page."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramFollowersInput(TypedDict, total=False):
    """Input for Instagram Followers."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit it for the first page. A page holds up to 200 followers, depending on the source. Verified accounts usually have only one page. With fullCoverage:true, send fullCoverage:true again with the cursor, or the page is refused as invalid input with no charge."""
    fullCoverage: NotRequired[bool]
    """Ask for more followers of an account whose list stops after one page of about 50, as it usually does for verified accounts. In tests the first page returned about 80 to 100 followers instead, and nextCursor sometimes led to one more short page; this never returns the whole list. For other accounts, leave it off and page with nextCursor, which costs less and goes further. Each page is billed separately, at a higher price than a request without fullCoverage. Send it on every page of a walk, including cursor pages. Default: false."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["private"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `private`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now. On this endpoint, a source marked `byName` in `lanes` serves only requests that name it in `source`: a request that does not name it is never answered by it, even when every other source fails, except a next page continuing a cursor it issued. Its results can differ from the other sources', so name it after testing it."""
    username: Required[str]
    """The Instagram username, user ID, or profile URL whose followers to list (e.g. natgeo)."""


class InstagramFollowingInput(TypedDict, total=False):
    """Input for Instagram Following."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit it for the first page. A page holds up to 200 accounts, depending on the source."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["private"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `private`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now. On this endpoint, a source marked `byName` in `lanes` serves only requests that name it in `source`: a request that does not name it is never answered by it, even when every other source fails, except a next page continuing a cursor it issued. Its results can differ from the other sources', so name it after testing it."""
    username: Required[str]
    """The Instagram username, user ID, or profile URL whose following list to fetch (e.g. natgeo)."""


class InstagramHashtagAnalyticsInput(TypedDict, total=False):
    """Input for Instagram Hashtag Analytics."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    hashtag: Required[str]
    """The Instagram hashtag to analyze, with or without the # symbol (e.g. streetphotography). Spaces are removed, since a hashtag cannot contain one."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Deprecated. Has no effect. Range: 1 to 20."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramHashtagRecentPostsInput(TypedDict, total=False):
    """Input for Instagram Hashtag Recent Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    hashtag: Required[str]
    """Hashtag to monitor, without the leading #. Spaces are removed, since a hashtag cannot contain one."""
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


class InstagramHashtagTopPostsInput(TypedDict, total=False):
    """Input for Instagram Hashtag Top Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    hashtag: Required[str]
    """Hashtag to fetch, without the leading #. Spaces are removed, since a hashtag cannot contain one."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "audioId",
                "coauthors",
                "facebookLikes",
                "facebookViews",
                "locationId",
                "locationLat",
                "locationLng",
                "locationName",
                "paidPartnership",
                "productType",
                "reshares",
                "soundAuthor",
                "soundTitle",
                "taggedUsers",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `soundTitle`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramHighlightDetailInput(TypedDict, total=False):
    """Input for Instagram Highlight Detail."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: Required[str]
    """The highlight to retrieve: its numeric id (e.g. 18201653992314974), the highlight:<id> form, or its highlight URL (https://www.instagram.com/stories/highlights/<id>/). instagram.user_highlights returns the id of each highlight."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["createdUtc", "locations", "mentions"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `createdUtc`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramLocationDetailsInput(TypedDict, total=False):
    """Input for Instagram Location Details."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    locationId: Required[str]
    """Instagram's numeric location id, as instagram.search_locations returns it. An id that is not a number is refused as invalid input, with no charge."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramLocationPostsInput(TypedDict, total=False):
    """Input for Instagram Location Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    locationId: Required[str]
    """Instagram location id, as returned by instagram.search_locations."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["captionEdited", "carouselCount", "hasAudio"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `carouselCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sort: NotRequired[Literal["ranked", "recent"]]
    """Order the posts by Instagram's top ranking or by newest first. Defaults to ranked."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramMediaTranscriptInput(TypedDict, total=False):
    """Input for Instagram Media Transcript."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["durationSeconds"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `durationSeconds`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a video that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Instagram post or reel URL. A link to the video file itself (cdninstagram.com or fbcdn.net) names no post, so it is refused as invalid input, with no charge: send the post's link, or send the file link to instagram.reel_transcript, which reads it."""


class InstagramPostInput(TypedDict, total=False):
    """Input for Instagram Post."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    hostVideo: NotRequired[bool]
    """Set true to also get the post's video on a hosted MP4 link that plays without an Instagram session. The file is downloaded and stored for you, and the response adds `hostedUrl`, `expiresUtc` and `bytes`. It is charged as an extra on top of the price, the same on every source that offers it. Only some sources do, so asking for it can change which source serves you and the price of the call. A post with no video, or a post that does not exist, is refused with no charge rather than billed for a file that cannot exist. Omit it and nothing is downloaded, nothing is stored, and nothing extra is charged. Default: false."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "altText",
                "audioId",
                "carouselCount",
                "coauthors",
                "countsHidden",
                "displayedViews",
                "durationSeconds",
                "facebookLikes",
                "facebookViews",
                "hasAudio",
                "height",
                "locationAddress",
                "locationId",
                "locationLat",
                "locationLng",
                "media",
                "paidPartnership",
                "plays",
                "reposts",
                "reshares",
                "saves",
                "soundAuthor",
                "soundTitle",
                "taggedUsers",
                "username",
                "width",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `plays`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    requirePlayCount: NotRequired[bool]
    """Deprecated; send `requireFields: ["plays"]` instead, which does exactly the same thing. Set true to be served only by a source that reports a reel's play count. Omit it and routing is unchanged, with the cheapest source serving, which does not carry play counts, so `plays` is absent from its responses. This can raise your price: opting in routes to a source that reports the count, and you are quoted and charged its price. It stays accepted so callers that already send it keep working."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full Instagram post or reel URL, carrying the media shortcode: /p/, /reel/, /reels/, or /tv/. A profile URL such as https://www.instagram.com/username names no post, so it is rejected instead of charged for an empty result - send that account's handle to instagram.profile, or its posts to instagram.user_posts."""


class InstagramPostCommentsInput(TypedDict, total=False):
    """Input for Instagram Post Comments."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["replies", "userId"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `replies`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a comment that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full Instagram post or reel URL, carrying the media shortcode: /p/, /reel/, /reels/, or /tv/. A profile URL such as https://www.instagram.com/username names no post, so it is rejected instead of charged for an empty result - send that account's handle to instagram.user_posts to list its posts."""


class InstagramPostLikersInput(TypedDict, total=False):
    """Input for Instagram Post Likers."""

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
    """Canonical URL of a public Instagram post or reel, carrying the media shortcode: /p/, /reel/, /reels/, or /tv/. A profile URL such as https://www.instagram.com/username names no post, so it is refused as invalid input, with no charge - send that account's handle to instagram.user_posts to list its posts."""


class InstagramProfileInput(TypedDict, total=False):
    """Input for Instagram Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "caption",
                "category",
                "coauthors",
                "comments",
                "contactMethod",
                "countsHidden",
                "createdUtc",
                "durationSeconds",
                "hashtags",
                "highlightsCount",
                "id",
                "isBusiness",
                "isPinned",
                "latestPosts",
                "likes",
                "media",
                "mentions",
                "paidPartnership",
                "posts",
                "productType",
                "taggedUsers",
                "username",
                "views",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `contactMethod`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramProfileContactInput(TypedDict, total=False):
    """Input for Instagram Profile Contact Info."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "bioLinks",
                "contactMethod",
                "followers",
                "following",
                "isBusiness",
                "posts",
                "title",
                "url",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isBusiness`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramReelTranscriptInput(TypedDict, total=False):
    """Input for Instagram Reel Transcript."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    hostVideo: NotRequired[bool]
    """Set true to also get the reel's MP4 on a hosted link you can play without an Instagram session. Charged as an extra on top of the transcript (e.g. true). A photo post has no file to host, so a request that sets this on one is refused with no charge; send it without hostVideo to get the post record instead. Default: false."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """The URL of a public Instagram reel or video post (e.g. https://www.instagram.com/reel/C8yKXdRxKqK/), or an Instagram CDN media URL you already hold."""
    wordTimestamps: NotRequired[bool]
    """Set true to include a precise timestamp for every word in the transcript (e.g. true). Default: false."""


class InstagramReelsSearchInput(TypedDict, total=False):
    """Input for Instagram Reels Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor. Results are relevance-ranked, not chronological. Overlap with recent pages is removed, but older reels may reappear during a long search. nextCursor is null when a page contains only reels seen in recent pages."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword (e.g. "crossfit")."""
    requireFields: NotRequired[
        list[
            Literal[
                "captionLanguage",
                "captionsUrl",
                "facebookLikes",
                "facebookViews",
                "reposts",
                "saves",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `saves`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a reel that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramSearchInput(TypedDict, total=False):
    """Input for Instagram Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-20, default 20). Range: 1 to 20. Default: 20."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to search Instagram for; one or more words without special punctuation (e.g. coffee roastery)."""
    requireFields: NotRequired[
        list[Literal["bio", "followers", "following", "postsCount"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `postsCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    type: NotRequired[Literal["user"]]
    """What to search for. Only user (profiles) is served: search hashtags with instagram.find_hashtags and places with instagram.search_locations. Default: user."""


class InstagramSearchAudioInput(TypedDict, total=False):
    """Input for Instagram Audio Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Words to search Instagram's audio for, such as a song title, an artist, or a phrase. One call returns one page of up to about 13 results; there is no next page."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramSearchFollowersInput(TypedDict, total=False):
    """Input for Instagram Search Followers."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Name or username text to look for among this account's followers (e.g. museum). Instagram matches loosely, and on large accounts it does not search followers at all, so the most recent followers come back instead."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The Instagram username whose followers to search, without the leading @ (e.g. nysmuseums)."""


class InstagramSearchFollowingInput(TypedDict, total=False):
    """Input for Instagram Search Following."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Name or username text to look for among the accounts this user follows (e.g. skin). Instagram matches loosely, so close matches are returned too."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """The Instagram username whose following list to search, without the leading @ (e.g. moogooskincare)."""


class InstagramSearchHashtagInput(TypedDict, total=False):
    """Input for Instagram Hashtag Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response."""
    datePosted: NotRequired[
        Literal["last-hour", "last-day", "last-week", "last-month", "last-year"]
    ]
    """Restrict results to posts published within this window."""
    hashtag: Required[str]
    """Hashtag to search, without the leading #. Spaces are removed, since a hashtag cannot contain one."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    mediaType: NotRequired[Literal["all", "reel"]]
    """Filter by media type. One of all, reel."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["previewComments"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `previewComments`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramSearchLocationsInput(TypedDict, total=False):
    """Input for Instagram Location Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Place name, address or city to search for."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramSearchProfilesInput(TypedDict, total=False):
    """Input for Instagram Profile Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor returned by a previous response."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Bio or caption keyword/phrase to search for."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramSearchProfilesContactInput(TypedDict, total=False):
    """Input for Instagram Profile Search with Contact."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor returned by a previous response."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Most profiles to return on this page, 1 to 12. Range: 1 to 12. Default: 8."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword or phrase, matched against usernames and display names."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramShopAboutInput(TypedDict, total=False):
    """Input for Instagram Shop About."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username of the shop, without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramSimilarProfilesInput(TypedDict, total=False):
    """Input for Instagram Similar Profiles."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramStoriesFullInput(TypedDict, total=False):
    """Input for Instagram Stories (full)."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["audioId", "soundAuthor", "soundTitle"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `soundTitle`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a story that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """Instagram username or handle without the @."""


class InstagramStoriesThinInput(TypedDict, total=False):
    """Input for Instagram Stories (basic)."""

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
    username: Required[str]
    """Instagram username/handle to fetch currently live stories for (without the @)."""


class InstagramStoryInput(TypedDict, total=False):
    """Input for Instagram Story."""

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
    """The story's link, such as https://www.instagram.com/stories/nasa/4029751009399397766/, or its numeric id alone. Short share links (instagram.com/s/...) are not accepted and are refused with no charge. A story stays available for 24 hours after it is posted."""


class InstagramSuggestedProfilesInput(TypedDict, total=False):
    """Input for Instagram Suggested Profiles."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramTaggedPostsInput(TypedDict, total=False):
    """Input for Instagram Tagged Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "captionLanguage",
                "carouselCount",
                "countsHidden",
                "displayName",
                "facebookLikes",
                "facebookViews",
                "likes",
                "locationAddress",
                "locationCity",
                "media",
                "reposts",
                "reshares",
                "saves",
                "sponsors",
                "totalCount",
                "views",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `reshares`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramTrendingReelsInput(TypedDict, total=False):
    """Input for Instagram Trending Reels."""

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


class InstagramUserHighlightsInput(TypedDict, total=False):
    """Input for Instagram User Highlights."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["createdUtc", "mediaCount"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `mediaCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a highlight that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: NotRequired[str]
    """Instagram numeric user id (optional, faster than handle)."""


class InstagramUserPostsInput(TypedDict, total=False):
    """Input for Instagram User Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    handle: Required[str]
    """Instagram username without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "audioId",
                "carouselCount",
                "coauthors",
                "countsHidden",
                "durationSeconds",
                "facebookLikes",
                "facebookViews",
                "isPinned",
                "locationAddress",
                "locationId",
                "locationLat",
                "locationLng",
                "locationName",
                "paidPartnership",
                "productType",
                "reshares",
                "soundAuthor",
                "soundTitle",
                "taggedUsers",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `locationName`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramUserReelsInput(TypedDict, total=False):
    """Input for Instagram User Reels."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor (max_id) from a previous response's nextCursor."""
    handle: NotRequired[str]
    """Instagram handle."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "countsHidden",
                "displayedViews",
                "durationSeconds",
                "facebookLikes",
                "facebookViews",
                "isPinned",
                "locationAddress",
                "locationId",
                "locationLat",
                "locationLng",
                "locationName",
                "paidPartnership",
                "productType",
                "reposts",
                "reshares",
                "saves",
                "soundAuthor",
                "soundTitle",
                "taggedUsers",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `soundTitle`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a reel that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: NotRequired[str]
    """Instagram user id (faster than handle when known)."""


class InstagramUserReelsLoggedInInput(TypedDict, total=False):
    """Input for Instagram User Reels (Logged In)."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor (max_id) from a previous response's nextCursor."""
    handle: NotRequired[str]
    """Instagram handle."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["facebookLikes"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `facebookLikes`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a reel that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: NotRequired[str]
    """Instagram user id (faster than handle when known)."""


class InstagramUserRepostsInput(TypedDict, total=False):
    """Input for Instagram User Reposts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["facebookLikes"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `facebookLikes`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: Required[str]
    """Instagram's numeric account id, as returned by instagram.profile."""


class InstagramWebReelsSearchInput(TypedDict, total=False):
    """Input for Instagram Reels Web Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    datePosted: NotRequired[Literal["last-week", "last-month", "last-year"]]
    """Recency hint, not a hard filter. Reel discovery runs on top of Google search, so this window narrows Google's index by when it discovered or last crawled the reel, which is not the same as when the reel was published to Instagram. Returned reels can have a createdUtc outside the requested window, and the narrowest window, last-week, often returns older reels or no results. Check createdUtc yourself if you need exact publication-time precision."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """1-based results page of about 10 reels. Results are what a web search index has crawled, not Instagram's live ranking, and paging tops out around 110 reels per query (11 pages of 10). Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword (e.g. "crossfit")."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class InstagramAccountAboutData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    country: str | None = Field(
        default=None,
        description="Country the account is based in, as Instagram names it. Null when the account does not share it.",
    )
    former_usernames_count: int | None = Field(
        default=None,
        alias="formerUsernamesCount",
        description="How many former usernames Instagram's About page lists for the account; 0 when it lists none. The former usernames themselves are not returned.",
    )
    joined: str | None = Field(
        default=None,
        description='Month and year the account joined Instagram, as Instagram shows it, such as "January 2020". Instagram does not show the day. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    username: str = Field(
        description="The account's current username. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None, description="True when the account carries a verified badge."
    )


class InstagramAudioReelsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool = Field(alias="hasMore")
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of reels, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    reels: list[InstagramAudioReelsReel] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramAudioReelsReel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the reel's author.",
    )
    caption: str | None = Field(default=None, description="Reel caption text.")
    code: str
    comments: int = Field(
        description="Instagram comments on the reel, excluding the Facebook comments of a reel shared to Facebook."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the reel was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the reel's author.",
    )
    duration_seconds: float | None = Field(
        default=None, alias="durationSeconds", description="Reel duration in seconds."
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the reel on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the reel on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None, description="Thumbnail image URL for the reel."
    )
    likes: int
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Null when the post is not tagged at a location or this source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the post is not tagged at a location or this source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the post is not tagged at a location or this source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the post is not tagged at a location or this source does not report it.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when this source does not report it.",
    )
    plays: int = Field(
        description="Instagram's own play count for the reel, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews."
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when this source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when this source does not report it.",
    )
    tagged_users: list[InstagramAudioReelsTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when this source does not report it.",
    )
    verified: bool | None = Field(
        default=None,
        description="True when the author's account carries a verified badge.",
    )


class InstagramAudioReelsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramBasicProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    bio: str
    bio_links: list[InstagramBasicProfileBioLink] | None = Field(
        default=None,
        alias="bioLinks",
        description="Every link the account publishes in its bio, in the order Instagram returns them. Null when this source does not report them.",
    )
    display_name: str = Field(
        alias="displayName",
        description="Populated whenever the provider has data for the entity.",
    )
    external_url: str = Field(alias="externalUrl")
    followers: int
    following: int
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    is_business: bool | None = Field(
        default=None,
        alias="isBusiness",
        description="Whether Instagram flags the account as a business account. Null when this source does not report it.",
    )
    posts: int | None = Field(
        default=None,
        description="Total number of posts on the account. Null when this source does not report it.",
    )
    private: bool
    user_id: str = Field(
        alias="userId",
        description="Populated whenever the provider has data for the entity.",
    )
    verified: bool


class InstagramBasicProfileBioLink(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None,
        description="Display label for the link, empty when the account set none.",
    )
    url: str = Field(
        description="Destination URL, exactly as the account published it."
    )


class InstagramCommentLikersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    likers: list[InstagramCommentLikersLiker] = Field(
        description="One page of accounts that liked the comment, up to 50 per call. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of likers, or null when there are no more. Pass it back as cursor to continue.",
    )


class InstagramCommentLikersLiker(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Profile picture URL, as Instagram's CDN serves it.",
    )
    display_name: str = Field(
        alias="displayName", description="Account display name. Can be empty."
    )
    private: bool = Field(description="Whether the account is private.")
    user_id: str = Field(
        alias="userId", description="Instagram's numeric account id, as a string."
    )
    username: str = Field(
        description="Instagram username without the leading @. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(
        description="Whether the account carries Instagram's verified badge."
    )


class InstagramCommentRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[InstagramCommentRepliesComment] = Field(
        description="Replies to the requested comment, oldest first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of replies, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class InstagramCommentRepliesComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Username of the account that wrote the reply, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the replying account's profile avatar image.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="The reply's Instagram comment ID, as a string. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes on the reply. Omitted when no like count is reported for the reply.",
    )
    text: str = Field(
        description="The reply's text content. Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the replying account.",
    )
    verified: bool = Field(
        description="Whether the reply's author has a verified badge."
    )


class InstagramEmbedData(BaseModel):
    model_config = ConfigDict(extra="allow")

    html: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramFindHashtagsData(BaseModel):
    hashtags: list[InstagramFindHashtagsHashtag] = Field(
        description="Hashtags matching the keyword in Instagram's order, usually around 55 per search. Populated whenever the provider has data for the entity."
    )


class InstagramFindHashtagsHashtag(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str = Field(
        description="Instagram hashtag id, as a string so every digit is exact. Populated whenever the provider has data for the entity."
    )
    name: str = Field(
        description="Hashtag without the #. Pass it to instagram.search_hashtag or instagram.hashtag_analytics. Populated whenever the provider has data for the entity."
    )
    posts_count: int | None = Field(
        default=None,
        alias="postsCount",
        description="Number of posts using the hashtag. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Link to the hashtag's page on Instagram. Populated whenever the provider has data for the entity."
    )


class InstagramFollowersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[InstagramFollowersItem] = Field(
        description="One page of follower records for the target account, up to 200 depending on the source, in the order the source returns them. See nextCursor for the rest. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of followers; pass it back as cursor. Null or empty when the source has no more followers to give: usually after one page of about 50 for verified accounts, and sometimes before the count shown on the profile.",
    )


class InstagramFollowersItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    handle: str = Field(
        description="The follower's username, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The follower's numeric Instagram user ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the follower's profile picture, kept whole because its query carries the CDN signature. Empty when the upstream omits it.",
    )
    name: str | None = Field(
        default=None,
        description="The follower's display name. Empty when the account has none.",
    )
    private: bool | None = Field(
        default=None, description="Whether the follower's account is private."
    )
    url: str | None = Field(
        default=None,
        description="Canonical URL of the follower's profile, with tracking query params stripped. Empty when the lane does not return it.",
    )
    verified: bool | None = Field(
        default=None, description="Whether the follower's account is verified."
    )


class InstagramFollowingData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[InstagramFollowingItem] = Field(
        description="One page of the accounts the target user follows, up to 200 depending on the source, in the order the source returns them. See nextCursor for the rest. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of results; pass it back as cursor. Null or empty when the source has no more accounts to give, which can be before the count shown on the profile.",
    )


class InstagramFollowingItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    handle: str = Field(
        description="The followed account's username, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The followed account's numeric Instagram user ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the followed account's profile picture, kept whole because its query carries the CDN signature. Empty when the upstream omits it.",
    )
    name: str | None = Field(
        default=None,
        description="The followed account's display name. Empty when the account has none.",
    )
    private: bool | None = Field(
        default=None, description="Whether the followed account is private."
    )
    url: str | None = Field(
        default=None,
        description="Canonical URL of the followed account's profile, with tracking query params stripped. Empty when the lane does not return it.",
    )
    verified: bool | None = Field(
        default=None, description="Whether the followed account is verified."
    )


class InstagramHashtagAnalyticsData(BaseModel):
    items: list[InstagramHashtagAnalyticsItem] = Field(
        description="Hashtag record: hashtag name and total post count. Populated whenever the provider has data for the entity."
    )


class InstagramHashtagAnalyticsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = Field(
        default=None,
        description="Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    name: str = Field(
        description="Hashtag (without #). Populated whenever the provider has data for the entity."
    )
    posts_count: int | None = Field(
        default=None, alias="postsCount", description="Total posts using the hashtag."
    )
    posts_formatted: str | None = Field(
        default=None,
        alias="postsFormatted",
        description="Human-formatted post count (e.g. 793.54 M). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramHashtagRecentPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramHashtagRecentPostsPost] = Field(
        description="Posts under the hashtag, newest first. Engagement counts are usually zero because the posts are minutes old. Populated whenever the provider has data for the entity."
    )


class InstagramHashtagRecentPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the author.",
    )
    caption: str = Field(
        description="Post caption text, including its hashtags. Populated whenever the provider has data for the entity."
    )
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of items in the carousel. Absent on a single-image post.",
    )
    comments: int | None = Field(
        default=None,
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares comments as includes_facebook: that source's count also includes them, because its data does not separate them. Usually zero on a post this new.",
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Display name of the author."
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    height: int | None = Field(
        default=None, description="Original pixel height of the media."
    )
    id: str = Field(
        description="Instagram media id. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None, description="Like count. Usually zero on a post this new."
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at.",
    )
    location_lat: float | None = Field(
        default=None, alias="locationLat", description="Latitude of the tagged place."
    )
    location_lng: float | None = Field(
        default=None, alias="locationLng", description="Longitude of the tagged place."
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Place name tagged on the post. Absent when the poster tagged none, which is most posts.",
    )
    media: list[InstagramHashtagRecentPostsMedia] | None = Field(
        default=None,
        description="Cover media for the post. A carousel reports its full size in carouselCount.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="True when the post is tagged as a paid partnership.",
    )
    private: bool | None = Field(
        default=None, description="True when the author's account is private."
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram product type of the media, for example feed, clips or igtv.",
    )
    shortcode: str = Field(
        description="Short code in the post permalink. Populated whenever the provider has data for the entity."
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound.',
    )
    url: str = Field(
        description="Canonical permalink to the post. Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None, alias="userId", description="Instagram user id of the author."
    )
    username: str = Field(
        description="Username of the account that posted. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="True when the author's account carries a verified badge.",
    )
    width: int | None = Field(
        default=None, description="Original pixel width of the media."
    )


class InstagramHashtagRecentPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type_: str = Field(
        alias="type",
        description="One of photo or video. Videos are rare in this feed; Instagram keeps reels on a separate tab.",
    )
    url: str = Field(description="Image URL. For a video this is the cover frame.")


class InstagramHashtagTopPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramHashtagTopPostsPost] = Field(
        description="Top-ranked posts for the hashtag, ordered by Instagram's engagement model rather than by time. Populated whenever the provider has data for the entity."
    )


class InstagramHashtagTopPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the sound; pass it to instagram.audio_reels as audioId to list reels that use it. Null when the post has no sound or this source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    caption: str = Field(
        description="Post caption text, including its hashtags. Populated whenever the provider has data for the entity."
    )
    coauthors: list[InstagramHashtagTopPostsCoauthor] | None = Field(
        default=None,
        description="Accounts listed as coauthors of the post. Null when this source does not report it.",
    )
    comments: int | None = Field(
        default=None,
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares comments as includes_facebook: that source's count also includes them, because its data does not separate them.",
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Absent or null when the serving source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account. Absent or null when the serving source does not report it.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Absent on photo posts.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the post on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the post on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Instagram media id. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None,
        description="Instagram likes on the post, excluding the Facebook likes of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares likes as includes_facebook: that source's count also includes them, because its data does not separate them. Absent when the account hides it.",
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Null when the post is not tagged at a location or this source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the post is not tagged at a location or this source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the post is not tagged at a location or this source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the post is not tagged at a location or this source does not report it.",
    )
    media: list[InstagramHashtagTopPostsMedia] | None = Field(
        default=None, description="Photo and video attachments on the post."
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when this source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when this source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when this source does not report it.",
    )
    shortcode: str = Field(
        description="Short code in the post permalink. Populated whenever the provider has data for the entity."
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Null when the post has no sound or this source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound. "Original audio" means the creator\'s own audio rather than a licensed track. Null when the post has no sound or this source does not report it.',
    )
    tagged_users: list[InstagramHashtagTopPostsTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when this source does not report it.",
    )
    url: str = Field(
        description="Canonical permalink to the post. Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account. Absent or null when the serving source does not report it.",
    )
    username: str = Field(
        description="Username of the account that posted. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None, description="True when the posting account is verified."
    )
    views: int | None = Field(
        default=None,
        description="Instagram's own play count for the post, without the Facebook plays of a cross-posted reel. On a few reels it can be higher than Instagram's own count, because some sources give only a total here; instagram.post returns the exact count as plays. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews. Present on video posts.",
    )


class InstagramHashtagTopPostsCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Coauthor's profile picture URL, as Instagram's CDN serves it.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramHashtagTopPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration of this item in seconds. Absent or null on photos, or when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item. Absent or null when the serving source does not report it.",
    )
    type_: str = Field(alias="type", description="One of photo or video.")
    url: str = Field(description="Image URL. For a video this is the cover frame.")
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item. Absent or null when the serving source does not report it.",
    )


class InstagramHashtagTopPostsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramHighlightDetailData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the account that owns the highlight.",
    )
    cover_url: str = Field(
        alias="coverUrl",
        description="URL of the highlight cover image. Populated whenever the provider has data for the entity.",
    )
    created_utc: float | None = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the highlight was created, or null when the source does not report it. Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="Highlight identifier. Populated whenever the provider has data for the entity."
    )
    items: list[InstagramHighlightDetailItem] | None = Field(
        default=None,
        description="The media items inside the highlight, in the order the upstream returned them.",
    )
    media_count: int = Field(
        alias="mediaCount", description="Number of media items in the highlight."
    )
    owner_handle: str = Field(
        alias="ownerHandle",
        description="Handle of the account that owns the highlight. Populated whenever the provider has data for the entity.",
    )
    title: str = Field(
        description="Highlight title. Populated whenever the provider has data for the entity."
    )


class InstagramHighlightDetailItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    code: str | None = Field(default=None, description="Instagram media shortcode.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds, when the item is a video.",
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="True when the media carries an audio track.",
    )
    height: int | None = Field(default=None, description="Media pixel height.")
    id: str | None = Field(default=None, description="Media identifier.")
    image: str | None = Field(
        default=None, description="Direct URL to the media image (highest resolution)."
    )
    links: list[str] = Field(
        description="Web addresses the link stickers on the item open, without Instagram's redirect or click-tracking parameters. Empty when it carries none."
    )
    locations: list[InstagramHighlightDetailLocation] | None = Field(
        default=None,
        description="Places tagged with a location sticker on the item. Empty when it tags none; null when the source does not report locations.",
    )
    media_type: int | None = Field(
        default=None, alias="mediaType", description="Media type: 1 = image, 2 = video."
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Usernames of the accounts tagged with a mention sticker on the item, without the leading @. Empty when it tags none; null when the source does not report mentions.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="True when the item is tagged as a paid partnership.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram product type of the media, for example story.",
    )
    stickers: list[InstagramHighlightDetailSticker] = Field(
        description="Link stickers placed on the item. Empty when it carries none."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Direct URL to the media video, when the item is a video.",
    )
    width: int | None = Field(default=None, description="Media pixel width.")


class InstagramHighlightDetailLocation(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str | None = Field(default=None, description="Instagram location identifier.")
    lat: float | None = Field(default=None, description="Latitude in decimal degrees.")
    lng: float | None = Field(default=None, description="Longitude in decimal degrees.")
    name: str | None = Field(default=None, description="Location name.")


class InstagramHighlightDetailSticker(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = Field(default=None, description="Sticker identifier.")
    link_title: str | None = Field(
        default=None, alias="linkTitle", description="Text shown on a link sticker."
    )
    link_url: str | None = Field(
        default=None,
        alias="linkUrl",
        description="Web address the link sticker opens, without Instagram's redirect or click-tracking parameters.",
    )


class InstagramLocationDetailsData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None,
        description="Street address. Usually present for businesses and absent for cities and regions.",
    )
    business_username: str | None = Field(
        default=None,
        alias="businessUsername",
        description="Username of the Instagram business account linked to the place, without the leading @.",
    )
    category: str = Field(
        description="Kind of place, such as City, Coffee shop or Monument."
    )
    id: str = Field(
        description="Instagram location id. Pass it to instagram.location_posts as locationId. Populated whenever the provider has data for the entity."
    )
    latitude: float = Field(description="Latitude in decimal degrees.")
    longitude: float = Field(description="Longitude in decimal degrees.")
    name: str = Field(
        description="Place name as Instagram shows it. Populated whenever the provider has data for the entity."
    )
    phone: str | None = Field(
        default=None, description="Phone number listed for the place."
    )
    postal_code: str | None = Field(
        default=None,
        alias="postalCode",
        description="Postal code. On a city or region page it can be a list or range of codes rather than one value.",
    )
    posts_count: int = Field(
        alias="postsCount", description="Number of posts tagged at the location."
    )
    slug: str = Field(description="URL slug of the location's Instagram page.")


class InstagramLocationPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when there are no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramLocationPostsPost] = Field(
        description="Public posts tagged at the location. Populated whenever the provider has data for the entity."
    )


class InstagramLocationPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    alt_text: str | None = Field(
        default=None,
        alias="altText",
        description="Instagram's generated accessibility description of the media.",
    )
    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the sound; pass it to instagram.audio_reels as audioId to list reels that use it. Absent when the post has no sound.",
    )
    author: str = Field(
        description="Username of the account that posted it, without the leading @. Populated whenever the provider has data for the entity."
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="The author's numeric Instagram account id, as a string.",
    )
    author_private: bool | None = Field(
        default=None,
        alias="authorPrivate",
        description="Whether the author's account is private.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the author carries Instagram's verified badge.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Author's profile picture URL, as Instagram's CDN serves it.",
    )
    caption: str = Field(description="Post caption text.")
    caption_edited: bool | None = Field(
        default=None,
        alias="captionEdited",
        description="Whether the caption has been edited since posting.",
    )
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of slides, present on carousel posts only.",
    )
    coauthors: list[InstagramLocationPostsCoauthor] | None = Field(
        default=None, description="Accounts listed as coauthors of the post."
    )
    comments: int = Field(
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares comments as includes_facebook: that source's count also includes them, because its data does not separate them."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="Whether the video carries an audio track.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    height: int | None = Field(default=None, description="Media height in pixels.")
    id: str = Field(
        description="The post's numeric Instagram media ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Post image or video thumbnail URL, as Instagram's CDN serves it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    likes: int = Field(
        description="Instagram likes on the post, excluding the Facebook likes of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares likes as includes_facebook: that source's count also includes them, because its data does not separate them."
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at.",
    )
    media_type: str | None = Field(
        default=None,
        alias="mediaType",
        description="What the post is: photo, video or carousel.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container.",
    )
    shortcode: str | None = Field(
        default=None,
        description="The post's short code, the segment Instagram puts in its URL.",
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound.',
    )
    tagged_users: list[InstagramLocationPostsTaggedUser] | None = Field(
        default=None, alias="taggedUsers", description="Accounts tagged in the media."
    )
    url: str = Field(
        description="Canonical URL of the post. Populated whenever the provider has data for the entity."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Direct video file URL, present on video posts and reels only.",
    )
    width: int | None = Field(default=None, description="Media width in pixels.")


class InstagramLocationPostsCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Coauthor's profile picture URL, as Instagram's CDN serves it.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramLocationPostsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramMediaTranscriptData(BaseModel):
    transcripts: list[InstagramMediaTranscriptTranscript] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramMediaTranscriptTranscript(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Length of the transcribed video in seconds, with fractional seconds. Null when this source does not report it.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    shortcode: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramPostData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    alt_text: str | None = Field(
        default=None,
        alias="altText",
        description="Instagram's generated accessibility description of the media. Null when this source does not report it.",
    )
    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the sound; pass it to instagram.audio_reels as audioId to list other reels using it. Null when the media has no sound or this source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account.",
    )
    bytes: int | None = Field(
        default=None,
        description="Size of the hosted MP4 in bytes. Present only when the request set `hostVideo` to true.",
    )
    caption: str | None = Field(
        default=None,
        description="Caption text of the post, including its hashtags and @mentions. Empty when the post has no caption. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of slides, present on carousel posts only. Null when the serving source does not report it.",
    )
    coauthors: list[InstagramPostCoauthor] | None = Field(
        default=None,
        description="Accounts listed as coauthors of the post. Null when the serving source does not report it.",
    )
    comments: int | None = Field(
        default=None,
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook.",
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Null when this source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account.",
    )
    display_url: str = Field(
        alias="displayUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    displayed_views: int | None = Field(
        default=None,
        alias="displayedViews",
        description="The view count Instagram's app shows on the reel or video, which can be much smaller than plays. Null on a photo, or when the serving source does not report it.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Null on a photo, or when this source does not report it.",
    )
    expires_utc: int | None = Field(
        default=None,
        alias="expiresUtc",
        description="When `hostedUrl` stops working, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Present only when the request set `hostVideo` to true.",
    )
    facebook_comments: int | None = Field(
        default=None,
        alias="facebookComments",
        description="Comments on the reel on Facebook when it is cross-posted there. Absent or null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the reel on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the reel on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="True when the media carries an audio track.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Empty when the caption uses none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    hosted_url: str | None = Field(
        default=None,
        alias="hostedUrl",
        description="AnyAPI-hosted MP4 of this post's video, playable without an Instagram session. Present only when the request set `hostVideo` to true.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    likes: int = Field(
        description="Instagram likes on the post, excluding the Facebook likes of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares likes as includes_facebook: that source's count also includes them, because its data does not separate them."
    )
    location_address: str | None = Field(
        default=None,
        alias="locationAddress",
        description="Street address of the place the post is tagged at, as Instagram lists it. Absent when the place lists none. Null when the serving source does not report it.",
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram id of the tagged place, when the post tags one.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the post tags no place or this source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the post tags no place or this source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the tagged place, when the post tags one.",
    )
    media: list[InstagramPostMedia] | None = Field(
        default=None,
        description="Every photo and video in the post, one per carousel slide in order, or the single media item of a non-carousel post. Null when the serving source does not report it.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts mentioned in the caption, each including its leading @, in caption order. Empty when the caption mentions none.",
    )
    owner: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="True when the post is tagged as a paid partnership. Null when this source does not report it.",
    )
    plays: int | None = Field(
        default=None,
        description="Instagram's own play count for the reel or video, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller and is displayedViews. Absent when Instagram does not expose a play count for this media. Null or absent when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram product type of the media, for example feed, clips or igtv.",
    )
    reposts: int | None = Field(
        default=None,
        description="Number of times the post has been reposted to other accounts' profiles. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared. Null when this source does not report it.",
    )
    saves: int | None = Field(
        default=None,
        description="Number of times the post has been saved. Null when the serving source does not report it.",
    )
    shortcode: str
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited author of the sound. Null when the media has no sound or this source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound. "Original audio" means the creator\'s own audio rather than a licensed track. Null when the media has no sound or this source does not report it.',
    )
    tagged_users: list[InstagramPostTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when the serving source does not report it.",
    )
    type_: str = Field(alias="type")
    url: str | None = Field(
        default=None,
        description="Canonical permalink to the post. Absent or null when the serving source does not report it.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account.",
    )
    verified: bool | None = Field(
        default=None,
        description="True when the posting account carries a verified badge.",
    )
    video_url: str = Field(alias="videoUrl")


class InstagramPostCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the coauthor account. Absent when the serving source does not report it.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramPostMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration of this item in seconds. Absent on photos, or when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class InstagramPostTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramPostCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[InstagramPostCommentsComment] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of comments, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class InstagramPostCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the commenting account's profile avatar image.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        description="Number of likes on the comment. Null when the source does not report it."
    )
    replies: int | None = Field(
        default=None,
        description="Number of replies to the comment, which tells you whether instagram.comment_replies has anything to fetch. Null when this source does not report it.",
    )
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the commenting account. Null when this source does not report it.",
    )
    verified: bool


class InstagramPostLikersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    likers: list[InstagramPostLikersLiker] = Field(
        description="One page of accounts that liked the post. A single call returns one page; it does not walk the whole liker list. Populated whenever the provider has data for the entity."
    )
    total_likes: int = Field(
        alias="totalLikes",
        description="Total number of likes on the post, which can exceed the number of likers returned in this page.",
    )


class InstagramPostLikersLiker(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Profile picture URL, as Instagram's CDN serves it.",
    )
    display_name: str = Field(alias="displayName", description="Account display name.")
    latest_story_utc: float | None = Field(
        default=None,
        alias="latestStoryUtc",
        description="Timestamp of the account's most recent story. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    private: bool = Field(description="Whether the account is private.")
    user_id: str = Field(
        alias="userId", description="Instagram's numeric account id, as a string."
    )
    username: str = Field(
        description="Instagram username without the leading @. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(
        description="Whether the account carries Instagram's verified badge."
    )


class InstagramProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Profile picture URL. Often the highest resolution the account exposes, but it can be a 150 by 150 pixel version. Populated whenever the provider has data for the entity.",
    )
    bio: str = Field(
        description="Profile biography text. Populated whenever the provider has data for the entity."
    )
    bio_links: list[InstagramProfileBioLink] | None = Field(
        default=None,
        alias="bioLinks",
        description="Every link the account publishes in its bio, in the order Instagram returns them. Business accounts often list several here while externalUrl carries only the first. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    category: str | None = Field(
        default=None,
        description='Instagram\'s category label for the account (for example "Government Agencies" or "Coffee shop"). Absent when the account publishes no category. Null when the serving source does not report it; name category in requireFields to get it.',
    )
    contact_method: str | None = Field(
        default=None,
        alias="contactMethod",
        description="The contact button Instagram shows on the profile, for example CALL, TEXT, EMAIL, or UNKNOWN. Absent when the account exposes no contact button. Instagram no longer publishes the underlying email or phone number to unauthenticated callers.",
    )
    display_name: str = Field(
        alias="displayName",
        description="Account display name. Populated whenever the provider has data for the entity.",
    )
    external_url: str | None = Field(
        default=None,
        alias="externalUrl",
        description="The single website link on the profile. Absent when the account publishes no link. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    followers: int = Field(description="Follower count.")
    following: int = Field(description="Number of accounts this account follows.")
    handle: str = Field(
        description="Instagram username without the leading @. Populated whenever the provider has data for the entity."
    )
    highlights_count: int | None = Field(
        default=None,
        alias="highlightsCount",
        description="Number of story highlights pinned on the profile. Null when this source does not report it.",
    )
    is_business: bool | None = Field(
        default=None,
        alias="isBusiness",
        description="Whether Instagram flags the account as a business account. Null when the serving source does not report it; name isBusiness in requireFields to get it.",
    )
    latest_posts: list[InstagramProfileLatestPost] | None = Field(
        default=None,
        alias="latestPosts",
        description="The account's most recent posts, up to about 12. Best-effort: returned when you name latestPosts in requireFields, or whenever the serving source has them, and absent otherwise. Each post has the same fields as instagram.user_posts returns, except that verified, likes, comments and createdUtc are absent when the source does not report them. Empty when the account is private or has not posted.",
    )
    posts: int | None = Field(
        description="Total number of posts on the account. On some responses this is rounded from the count Instagram displays (for example 1.2M), so it can be approximate; name posts in requireFields for an exact count. Null when the serving source does not report it."
    )
    private: bool = Field(description="Whether the account is private.")
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    verified: bool = Field(
        description="Whether the account carries Instagram's verified badge."
    )


class InstagramProfileBioLink(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None,
        description="Display label for the link, empty when the account set none.",
    )
    url: str = Field(
        description="Destination URL, exactly as the account published it."
    )


class InstagramProfileLatestPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    alt_text: str | None = Field(
        default=None,
        alias="altText",
        description="Instagram's generated accessibility description of the media. Absent or null when the serving source does not report it.",
    )
    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the post's sound, licensed track or original audio, the audioId instagram.audio_reels takes to list other reels using it. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account.",
    )
    caption: str
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of slides, present on carousel posts only. Null when the serving source does not report it.",
    )
    coauthors: list[InstagramProfileCoauthor] | None = Field(
        default=None,
        description="Accounts listed as coauthors of the post. Null when the serving source does not report it.",
    )
    comments: int | None = Field(
        default=None,
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook.",
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Null when the serving source does not report it.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Absent on photo posts.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the post on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the post on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #.",
    )
    id: str = Field(description="Instagram media id.")
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether the post is pinned to the top of a profile grid. On a collaboration post this can be true because a coauthor pinned it to their own profile. Null when the serving source does not report it.",
    )
    likes: int | None = None
    location_address: str | None = Field(
        default=None,
        alias="locationAddress",
        description="Street address of the place the post is tagged at, as Instagram lists it. Absent when the place lists none. Null when the serving source does not report it.",
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Absent when the post has no location. Null when the serving source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the serving source does not report it.",
    )
    media: list[InstagramProfileMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when the serving source does not report it.",
    )
    shortcode: str | None = Field(
        default=None,
        description="Instagram's short code of the post, the last part of its url. Absent or null when the serving source does not report it.",
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound on a reel or a post with music. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound. Null when the serving source does not report it.',
    )
    tagged_users: list[InstagramProfileTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when the serving source does not report it.",
    )
    url: str
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account. Null when the serving source does not report it.",
    )
    username: str = Field(
        description="Username of the account that posted. A profile feed includes collaborator posts, so this is not always the requested handle."
    )
    verified: bool | None = Field(
        default=None, description="True when the posting account is verified."
    )
    views: int | None = Field(
        default=None,
        description="Instagram's own play count for the post, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews. Present on video posts and reels only.",
    )


class InstagramProfileCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the coauthor account. Absent when the serving source does not report it.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramProfileMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration of this item in seconds. Absent or null on photos, or when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class InstagramProfileTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge. Absent or null when the serving source does not report it.",
    )


class InstagramProfileContactData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bio: str | None = Field(default=None, description="Profile biography text.")
    bio_links: list[InstagramProfileContactBioLink] | None = Field(
        default=None,
        alias="bioLinks",
        description="Every link the account publishes in its bio, in the order Instagram returns them. Null when this source does not report them.",
    )
    contact_method: str | None = Field(
        default=None,
        alias="contactMethod",
        description="The contact button Instagram shows on the profile, for example CALL, TEXT, EMAIL, or UNKNOWN. Absent when the account exposes no contact button. Null when the serving source does not report it.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    emails: list[str] = Field(
        description="Every email address found for the account: the contact-button address plus any address written into the bio, deduplicated. Empty when the account publishes none. Populated whenever the provider has data for the entity."
    )
    external_url: str | None = Field(
        default=None,
        alias="externalUrl",
        description="The website link on the profile. Absent when the account publishes no link.",
    )
    followers: int | None = Field(
        default=None,
        description="Follower count. Null when this source does not report it.",
    )
    following: int | None = Field(
        default=None,
        description="Number of accounts this account follows. Null when this source does not report it.",
    )
    handle: str = Field(
        description="Instagram username without the leading @. Populated whenever the provider has data for the entity."
    )
    is_business: bool | None = Field(
        default=None,
        alias="isBusiness",
        description="Whether Instagram flags the account as a business account. Null when this source does not report it.",
    )
    phones: list[str] | None = Field(
        default=None,
        description="Phone numbers found for the account. A number read from the bio (written with + and a country code) is in E.164 form; a contact number a source supplies is as the source writes it, and a number found both ways appears once when the source writes it with its country code. Empty when none is found.",
    )
    posts: int | None = Field(
        default=None,
        description="Total number of posts on the account. Null when this source does not report it.",
    )
    private: bool | None = Field(
        default=None, description="Whether the account is private."
    )
    public_email: str | None = Field(
        default=None,
        alias="publicEmail",
        description="The address behind the profile's Email contact button, as the account owner entered it. Absent when the account publishes no contact email. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    public_phone: str | None = Field(
        default=None,
        alias="publicPhone",
        description="The number behind the profile's Call or Text contact button, as the account owner entered it. Absent when the account publishes no contact phone.",
    )
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramProfileContactBioLink(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None,
        description="Display label for the link, empty when the account set none.",
    )
    url: str = Field(
        description="Destination URL, exactly as the account published it."
    )


class InstagramReelTranscriptData(BaseModel):
    items: list[InstagramReelTranscriptItem] = Field(
        description="Record for the requested reel (one item), with the full transcript text, timed segments, source video metadata, and the hosted video link when hostVideo was asked for. Populated whenever the provider has data for the entity."
    )


class InstagramReelTranscriptItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bytes: int | None = Field(
        default=None,
        description="Size of the hosted MP4 in bytes. Present only when hostVideo was true.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Absent when there is no transcript, which is what measures it.",
    )
    expires_utc: float | None = Field(
        default=None,
        alias="expiresUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. After this moment the hosted MP4 is deleted. Present only when hostVideo was true.",
    )
    hosted_url: str | None = Field(
        default=None,
        alias="hostedUrl",
        description="A direct link to the downloaded MP4, hosted by AnyAPI and playable without an Instagram session. Present only when hostVideo was true.",
    )
    id: str = Field(
        description="The reel's numeric Instagram media ID, as a string. Empty when the request supplied a CDN media URL, which carries no post record. Populated whenever the provider has data for the entity."
    )
    language: str | None = Field(
        default=None,
        description='Detected spoken language (ISO 639-1 code, e.g. "en"). Absent when there is no transcript.',
    )
    like_count: int | None = Field(
        default=None,
        alias="likeCount",
        description="Number of likes on the reel. Absent when the lane that served the lookup does not carry a like count.",
    )
    media_type: str | None = Field(
        default=None,
        alias="mediaType",
        description="What kind of media this is, as Instagram labels it (for example a video or an image post). On a photo post this is how you tell that the empty transcript is the answer rather than silence.",
    )
    owner_username: str | None = Field(
        default=None,
        alias="ownerUsername",
        description="Username of the reel's owner, without the @ prefix. Empty when the request supplied a CDN media URL.",
    )
    segments: list[InstagramReelTranscriptSegment] | None = Field(
        default=None,
        description="Time-aligned transcript segments in playback order, one per sentence, each with its text, speaker label, and start/end offsets in seconds. A segment starts when its first word is spoken and ends when its last one finishes. Empty when the reel has no detectable spoken audio.",
    )
    shortcode: str | None = Field(
        default=None,
        description="The reel's short code, the part of its instagram.com URL after /reel/. Empty when the request supplied a CDN media URL.",
    )
    source: Literal["audio_asr", "no_audio", "transcript_unavailable"] | str | None = (
        Field(
            default=None,
            description='Why the transcript reads the way it does. "audio_asr" means the words come from speech recognition over the reel\'s audio; a reel with only music in it transcribes to an empty text this way, and its audio time is charged. "no_audio" means there was nothing to listen to: the video has no audio track, or the post is a photo with no video. The transcript is empty because that is the answer, and only the request price is charged, with no audio time. "transcript_unavailable" means recognition did not complete for this reel, so the transcript is empty for that reason rather than because the reel has no speech in it; the rest of the record is still what we resolved, and no audio time is charged.',
        )
    )
    text: str = Field(
        description="The full speech transcript. Empty when the reel has no detectable spoken audio, or when the post is a photo with no video to transcribe. Populated whenever the provider has data for the entity."
    )
    thumbnail_url: str | None = Field(
        default=None,
        alias="thumbnailUrl",
        description="A link to the reel's cover image on Instagram. This link is signed by Instagram and stops working after a short time.",
    )
    url: str = Field(
        description="The reel URL the request asked for, returned as sent. Populated whenever the provider has data for the entity."
    )


class InstagramReelTranscriptSegment(BaseModel):
    model_config = ConfigDict(extra="allow")

    end: float | None = Field(
        default=None,
        description="Segment end offset in seconds from the start of the video.",
    )
    speaker: str | None = Field(
        default=None,
        description='Which speaker said this segment, as a stable label within this transcript (e.g. "0", "1").',
    )
    start: float | None = Field(
        default=None,
        description="Segment start offset in seconds from the start of the video.",
    )
    text: str | None = Field(
        default=None, description="The segment's transcribed text."
    )
    words: list[InstagramReelTranscriptWord] | None = Field(
        default=None,
        description="Every word in the segment with its own timing. Present only when wordTimestamps was true.",
    )


class InstagramReelTranscriptWord(BaseModel):
    model_config = ConfigDict(extra="allow")

    end: float | None = Field(
        default=None,
        description="Word end offset in seconds from the start of the video.",
    )
    start: float | None = Field(
        default=None,
        description="Word start offset in seconds from the start of the video.",
    )
    text: str | None = Field(default=None, description="The word as spoken.")


class InstagramReelsSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of reels, or null when this lane has no more. Pass it back as cursor to continue. Instagram relevance-ranks reels search, so a later page can repeat reels from an earlier one.",
    )
    reels: list[InstagramReelsSearchReel] = Field(
        description="Reels matching the search. Populated whenever the provider has data for the entity."
    )


class InstagramReelsSearchReel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the post's sound, licensed track or original audio, the audioId instagram.audio_reels takes to list other reels using it. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the author.",
    )
    caption: str = Field(
        description="Reel caption text. Populated whenever the provider has data for the entity."
    )
    caption_language: str | None = Field(
        default=None,
        alias="captionLanguage",
        description="Language Instagram detected for the caption, as a code such as en. Absent when Instagram detected none. Null when the serving source does not report it.",
    )
    captions_url: str | None = Field(
        default=None,
        alias="captionsUrl",
        description="Signed link to the reel's auto-generated caption track (SRT). Null when the reel has no caption track, or when the serving source does not report it.",
    )
    comments: int = Field(
        description="Instagram comments on the reel, excluding the Facebook comments of a reel shared to Facebook, except from a source whose capabilities.fieldMeanings declares comments as includes_facebook: that source's count also includes them, because its data does not separate them."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the reel was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Display name of the author."
    )
    duration_seconds: float = Field(
        alias="durationSeconds", description="Reel duration in seconds."
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the reel on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the reel on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="True when the reel carries an audio track.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str | None = Field(default=None, description="Reel media identifier.")
    likes: int = Field(
        description="Instagram likes on the reel, excluding the Facebook likes of a reel shared to Facebook."
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Absent when the post has no location. Null when the serving source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the serving source does not report it.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool = Field(
        alias="paidPartnership", description="True when the reel is a paid partnership."
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram product type of the media, for example clips.",
    )
    reposts: int | None = Field(
        default=None,
        description="Number of times the post has been reposted to other accounts' profiles. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    saves: int | None = Field(
        default=None,
        description="Number of times the post has been saved. Null when the serving source does not report it.",
    )
    shortcode: str = Field(
        description="Instagram media shortcode. Populated whenever the provider has data for the entity."
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound on a reel or a post with music. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    thumbnail: str = Field(
        description="URL of the reel thumbnail image. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical URL of the reel. Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None, alias="userId", description="Instagram user id of the author."
    )
    username: str = Field(
        description="Username of the account that posted the reel. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(description="True when the posting account is verified.")
    video_url: str | None = Field(
        default=None, alias="videoUrl", description="Direct URL to the reel video."
    )
    views: int | None = Field(
        default=None,
        description="Instagram's own play count for the reel, without the Facebook plays of a cross-posted reel. On a few reels it can be higher than Instagram's own count, because some sources give only a total here; instagram.post returns the exact count as plays. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews.",
    )


class InstagramSearchData(BaseModel):
    items: list[InstagramSearchItem] = Field(
        description="Matching Instagram profile records for the query. Populated whenever the provider has data for the entity."
    )


class InstagramSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bio: str | None = Field(
        default=None,
        description="The account's bio text. Empty when the account has none; null when the serving source does not report it.",
    )
    followers: int | None = Field(
        default=None,
        description="The account's follower count. May be 0 when the lane does not return it in search results; null when the serving source does not report it.",
    )
    following: int | None = Field(
        default=None,
        description="The number of accounts the account follows. May be 0 when the lane does not return it in search results; null when the serving source does not report it.",
    )
    handle: str = Field(
        description="The account's username, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The account's numeric Instagram user ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the account's profile picture, kept whole because its query carries the CDN signature. Empty when the upstream omits it.",
    )
    name: str | None = Field(
        default=None,
        description="The account's display name. Empty when the account has none.",
    )
    posts_count: int | None = Field(
        default=None,
        alias="postsCount",
        description="The account's post count. Null when the serving source does not report it.",
    )
    url: str = Field(
        description="Canonical URL of the account's profile, with tracking query params stripped. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None, description="Whether the account is verified."
    )


class InstagramSearchAudioData(BaseModel):
    items: list[InstagramSearchAudioItem] = Field(
        description="Matching audio in Instagram's order: licensed tracks first, then creators' original sounds. Instagram returns some results even for a query that matches nothing well, so check the titles. Populated whenever the provider has data for the entity."
    )


class InstagramSearchAudioItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    artist: str | None = Field(
        default=None,
        description="The track's artist as Instagram displays it, or the username of the creator who recorded an original sound. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    duration_seconds: float | None = Field(
        default=None, alias="durationSeconds", description="Audio length in seconds."
    )
    id: str = Field(
        description="Audio id. Pass it as audioId to instagram.audio_reels to list the reels using this audio. Populated whenever the provider has data for the entity."
    )
    kind: Literal["track", "original sound"] | str = Field(
        description='"track" for licensed music, "original sound" for audio a creator recorded. Populated whenever the provider has data for the entity.'
    )
    title: str | None = Field(
        default=None,
        description='Track title. An original sound is usually titled "Original audio". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )


class InstagramSearchFollowersData(BaseModel):
    items: list[InstagramSearchFollowersItem] = Field(
        description="Followers of the account that Instagram returned for the query, in Instagram's own order. On smaller accounts these are matches from the whole follower list, and Instagram's matching is loose, so some may not contain the exact query text. On large accounts Instagram does not search followers, so these are the account's most recent followers, whatever the query. Populated whenever the provider has data for the entity."
    )


class InstagramSearchFollowersItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    handle: str = Field(
        description="The follower's username, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The follower's numeric Instagram user ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the follower's profile picture. Instagram signs this URL in its query string, so use it as returned. Empty when the source omits it.",
    )
    name: str | None = Field(
        default=None,
        description="The follower's display name. Empty when the account has none.",
    )
    private: bool | None = Field(
        default=None, description="Whether the follower's account is private."
    )
    url: str | None = Field(
        default=None, description="Canonical URL of the follower's profile."
    )
    verified: bool | None = Field(
        default=None, description="Whether the follower's account is verified."
    )


class InstagramSearchFollowingData(BaseModel):
    items: list[InstagramSearchFollowingItem] = Field(
        description="Accounts the user follows that Instagram matched to the query, in Instagram's own order. Instagram's matching is loose, so some results may not contain the exact query text. Populated whenever the provider has data for the entity."
    )


class InstagramSearchFollowingItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    handle: str = Field(
        description="The followed account's username, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The followed account's numeric Instagram user ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the followed account's profile picture. Instagram signs this URL in its query string, so use it as returned. Empty when the source omits it.",
    )
    name: str | None = Field(
        default=None,
        description="The followed account's display name. Empty when the account has none.",
    )
    private: bool | None = Field(
        default=None, description="Whether the followed account is private."
    )
    url: str | None = Field(
        default=None, description="Canonical URL of the followed account's profile."
    )
    verified: bool | None = Field(
        default=None, description="Whether the followed account is verified."
    )


class InstagramSearchHashtagData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramSearchHashtagPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramSearchHashtagPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account.",
    )
    caption: str = Field(description="Post caption text, including its hashtags.")
    comments: int | None = Field(
        default=None,
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account.",
    )
    display_url: str = Field(
        alias="displayUrl",
        description="Poster image URL. For a video this is the cover frame. Populated whenever the provider has data for the entity.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Absent on photo posts.",
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="True when the media carries an audio track.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Instagram media id. Populated whenever the provider has data for the entity."
    )
    is_ad: bool | None = Field(
        default=None,
        alias="isAd",
        description="True when the post is a paid advertisement.",
    )
    likes: int | None = Field(
        default=None, description="Like count. Absent when the account hides it."
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="True when the post is tagged as a paid partnership. Null when this source does not report it.",
    )
    preview_comments: list[InstagramSearchHashtagPreviewComment] | None = Field(
        default=None,
        alias="previewComments",
        description="The few comments Instagram previews under the post, not the full thread (instagram.post_comments lists that). Null when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram product type of the media, for example feed, clips or igtv.",
    )
    shortcode: str = Field(
        description="Short code in the post permalink. Populated whenever the provider has data for the entity."
    )
    type_: str = Field(
        alias="type",
        description="Instagram media typename, for example XDTGraphVideo or XDTGraphImage.",
    )
    url: str = Field(
        description="Canonical permalink to the post. Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account.",
    )
    username: str | None = Field(
        default=None,
        description="Username of the account that posted. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    verified: bool | None = Field(
        default=None, description="True when the posting account is verified."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only on video posts.",
    )


class InstagramSearchHashtagPreviewComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Username of the commenting account, without the leading @."
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the commenting account.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When the comment was posted, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(description="Comment id.")
    likes: int | None = Field(
        default=None, description="Number of likes on the comment."
    )
    text: str = Field(description="Comment text.")
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the commenting account.",
    )
    verified: bool | None = Field(
        default=None,
        description="Whether the commenting account carries Instagram's verified badge.",
    )


class InstagramSearchLocationsData(BaseModel):
    locations: list[InstagramSearchLocationsLocation] = Field(
        description="Instagram locations matching the keyword, best match first. Populated whenever the provider has data for the entity."
    )


class InstagramSearchLocationsLocation(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    address: str | None = Field(
        default=None, description="Street address of the place."
    )
    city: str | None = Field(default=None, description="City the place sits in.")
    id: str = Field(
        description="Instagram location id. Pass it to instagram.location_posts as locationId. Populated whenever the provider has data for the entity."
    )
    latitude: float = Field(description="Latitude in decimal degrees.")
    longitude: float = Field(description="Longitude in decimal degrees.")
    name: str = Field(
        description="Full place name, usually including city and country. Populated whenever the provider has data for the entity."
    )
    short_name: str | None = Field(
        default=None,
        alias="shortName",
        description="Place name without the city and country suffix.",
    )


class InstagramSearchProfilesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of profiles, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    profiles: list[InstagramSearchProfilesProfile] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramSearchProfilesProfile(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        alias="avatarUrl",
        description="Profile picture URL. Null when the serving source does not report it. Populated whenever the provider has data for the entity.",
    )
    bio: str | None = Field(
        description="The account's biography text. Null when the serving source does not report it. Populated whenever the provider has data for the entity."
    )
    bio_links: list[InstagramSearchProfilesBioLink] | None = Field(
        default=None,
        alias="bioLinks",
        description="Every link the account publishes in its bio, in the order Instagram returns them. Null when this source does not report them.",
    )
    category: str | None = Field(
        default=None,
        description='Instagram\'s category label for the account (for example "Coffee shop"). Null when the account publishes none or this source does not report it.',
    )
    display_name: str = Field(
        alias="displayName",
        description="Populated whenever the provider has data for the entity.",
    )
    external_url: str | None = Field(
        default=None,
        alias="externalUrl",
        description="External link the account lists in its bio.",
    )
    followers: int | None = Field(
        description="Follower count. Null when the serving source does not report it."
    )
    following: int | None = Field(
        description="Number of accounts this account follows. Null when the serving source does not report it."
    )
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    id: str | None = Field(
        description="Instagram's numeric account id. Null when the serving source does not report it. Populated whenever the provider has data for the entity."
    )
    is_business: bool | None = Field(
        default=None,
        alias="isBusiness",
        description="Whether Instagram flags the account as a business account. Null when this source does not report it.",
    )
    posts: int | None = Field(
        description="Total number of posts on the account. Null when the serving source does not report it."
    )
    private: bool | None = Field(
        description="Whether the account is private. Null when the serving source does not report it."
    )
    url: str | None = Field(default=None, description="Canonical URL of the profile.")
    verified: bool | None = Field(
        description="Whether the account is verified. Null when the serving source does not report it."
    )


class InstagramSearchProfilesBioLink(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None,
        description="Display label for the link, empty when the account set none.",
    )
    url: str = Field(
        description="Destination URL, exactly as the account published it."
    )


class InstagramSearchProfilesContactData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of profiles, or null when there are no more. Pass it back as cursor to continue.",
    )
    profiles: list[InstagramSearchProfilesContactProfile] = Field(
        description="Matching public profiles with the contact details each account publishes. Populated whenever the provider has data for the entity."
    )


class InstagramSearchProfilesContactProfile(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Profile picture URL. Populated whenever the provider has data for the entity.",
    )
    bio: str = Field(
        description="Profile bio text. Empty when the search did not return it, which is usual at present. Use instagram.profile with the handle."
    )
    country: str | None = Field(
        default=None,
        description="Country the account is based in, from the account's About panel. Absent when Instagram does not show it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    display_name: str = Field(
        alias="displayName",
        description="Display name on the profile. Populated whenever the provider has data for the entity.",
    )
    email: str | None = Field(
        default=None,
        description="Public contact email the account lists. Absent when the account does not publish one. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    external_url: str | None = Field(
        default=None,
        alias="externalUrl",
        description="External link the account lists in its bio.",
    )
    followers: int = Field(
        description="Follower count. 0 usually means the search did not report it, not that the account has no followers. Use instagram.profile with the handle."
    )
    following: int = Field(
        description="Number of accounts this profile follows. 0 usually means the search did not report it."
    )
    handle: str = Field(
        description="Instagram username, without the @. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="Instagram account id. Populated whenever the provider has data for the entity."
    )
    joined: str | None = Field(
        default=None,
        description='Month and year the account joined Instagram, as shown on its About panel, for example "October 2013". Absent when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    phone: str | None = Field(
        default=None,
        description="Public contact phone number the account lists, in international format. Absent when the account does not publish one.",
    )
    posts: int | None = Field(
        description="Number of posts on the profile. Null when the serving source does not report it."
    )
    url: str | None = Field(default=None, description="Canonical URL of the profile.")
    verified: bool = Field(description="Whether the account has a verified badge.")


class InstagramShopAboutData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    business_address: str | None = Field(
        default=None,
        alias="businessAddress",
        description="The business address the shop lists.",
    )
    email: str | None = Field(
        default=None, description="The business email the shop lists."
    )
    image: str | None = Field(
        default=None,
        description="The shop's logo image URL (a signed Instagram CDN link that expires).",
    )
    name: str | None = Field(
        default=None, description="The business name the shop lists."
    )
    phone: str | None = Field(
        default=None,
        description="The business phone number the shop lists, as written.",
    )
    privacy_policy_url: str | None = Field(
        default=None,
        alias="privacyPolicyUrl",
        description="The shop's privacy policy URL.",
    )
    website_url: str | None = Field(
        default=None,
        alias="websiteUrl",
        description="The shop's website or checkout URL.",
    )


class InstagramSimilarProfilesData(BaseModel):
    profiles: list[InstagramSimilarProfilesProfile] = Field(
        description="Accounts Instagram's website lists as related to the requested profile. Populated whenever the provider has data for the entity."
    )


class InstagramSimilarProfilesProfile(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Profile picture URL, as Instagram's CDN serves it.",
    )
    display_name: str = Field(alias="displayName", description="Account display name.")
    private: bool | None = Field(
        description="Whether the account is private. Null when the source does not report it."
    )
    user_id: str = Field(
        alias="userId", description="Instagram's numeric account id, as a string."
    )
    username: str = Field(
        description="Instagram username without the leading @. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(
        description="Whether the account carries Instagram's verified badge."
    )


class InstagramStoriesFullData(BaseModel):
    items: list[InstagramStoriesFullItem] = Field(
        description="Currently live story records for the requested account, with media, type, dimensions, posting time, and expiry. Populated whenever the provider has data for the entity."
    )


class InstagramStoriesFullItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the sound; pass it to instagram.audio_reels as audioId to list reels using it. Null when the story has no music sticker or this source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the story owner.",
    )
    code: str | None = Field(
        default=None,
        description="Instagram media shortcode. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the story owner.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Null on a photo story, or when this source does not report it.",
    )
    expires_utc: float | None = Field(
        default=None,
        alias="expiresUtc",
        description="Expiry UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    height: int | None = Field(
        default=None,
        description="Media pixel height. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Story identifier. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Direct URL to the story image (highest resolution). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    media_type: int | None = Field(
        default=None,
        alias="mediaType",
        description="Media type: 1 = image, 2 = video. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="True when the story is tagged as a paid partnership.",
    )
    private: bool | None = Field(
        default=None, description="True when the owner's account is private."
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram product type of the media, for example story.",
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited author of the sound. Null when the story has no music sticker or this source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description="Name of the sound on the story's music sticker. \"Original audio\" means the creator's own audio rather than a licensed track. Null when the story has no music sticker or this source does not report it.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the story owner.",
    )
    username: str | None = Field(
        default=None,
        description="Owner username. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    verified: bool | None = Field(
        default=None,
        description="True when the owner's account carries a verified badge.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Direct URL to the story video, when the story is a video. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    width: int | None = Field(
        default=None,
        description="Media pixel width. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class InstagramStoriesThinData(BaseModel):
    items: list[InstagramStoriesThinItem] = Field(
        description="The account's currently live stories, each with its media URL, owner, posting time, and permalink. Populated whenever the provider has data for the entity."
    )


class InstagramStoriesThinItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the story owner.",
    )
    created_utc: float | None = Field(
        default=None, alias="createdUtc", description="Posting time (Unix seconds)."
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the story owner.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Null on a photo story, or when this source does not report it.",
    )
    id: str = Field(
        description="Story identifier. Populated whenever the provider has data for the entity."
    )
    media_url: str | None = Field(
        default=None,
        alias="mediaUrl",
        description="Direct URL to the story image or video. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    permalink: str | None = Field(
        default=None,
        description="Public link to the story. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    username: str | None = Field(
        default=None,
        description="Owner username. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    verified: bool | None = Field(
        default=None,
        description="True when the owner's account carries a verified badge.",
    )


class InstagramStoryData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the account that posted the story.",
    )
    code: str | None = Field(
        default=None, description="Instagram media shortcode of the story."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the account that posted the story.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video length in seconds. Null on an image story.",
    )
    id: str = Field(
        description="Story identifier. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the story image, or of the video's cover frame. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    links: list[str] | None = Field(
        default=None,
        description="Web links placed on the story. Empty when it carries none.",
    )
    media_type: Literal["image", "video"] | str | None = Field(
        default=None,
        alias="mediaType",
        description="Whether the story is an image or a video. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Usernames of the accounts tagged with a mention sticker on the story, without the leading @. Empty when it tags none.",
    )
    private: bool | None = Field(
        default=None, description="True when the posting account is private."
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description='Instagram\'s product type for the media, "story" for a story.',
    )
    stickers: list[InstagramStorySticker] | None = Field(
        default=None,
        description="Interactive stickers placed on the story. Empty when it carries none.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Numeric id of the account that posted the story.",
    )
    username: str | None = Field(
        default=None,
        description="Username of the account that posted the story. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    verified: bool | None = Field(
        default=None,
        description="True when the posting account carries a verified badge.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Direct URL to the story video. Null on an image story.",
    )


class InstagramStorySticker(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = Field(default=None, description="Sticker identifier.")
    link_title: str | None = Field(
        default=None, alias="linkTitle", description="Text shown on a link sticker."
    )
    link_url: str | None = Field(
        default=None, alias="linkUrl", description="Destination of a link sticker."
    )
    type_: str | None = Field(
        default=None, alias="type", description="Sticker kind as Instagram names it."
    )


class InstagramSuggestedProfilesData(BaseModel):
    profiles: list[InstagramSuggestedProfilesProfile] = Field(
        description="Accounts Instagram suggests as similar to the requested profile. Populated whenever the provider has data for the entity."
    )


class InstagramSuggestedProfilesProfile(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(
        alias="avatarUrl",
        description="Profile picture URL, as Instagram's CDN serves it.",
    )
    display_name: str = Field(alias="displayName", description="Account display name.")
    private: bool | None = Field(
        description="Whether the account is private. Null when the source does not report it."
    )
    user_id: str = Field(
        alias="userId", description="Instagram's numeric account id, as a string."
    )
    username: str = Field(
        description="Instagram username without the leading @. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(
        description="Whether the account carries Instagram's verified badge."
    )


class InstagramTaggedPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of tagged posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramTaggedPostsPost] = Field(
        description="Posts that tag the requested account, newest first. Populated whenever the provider has data for the entity."
    )
    total_count: int | None = Field(
        default=None,
        alias="totalCount",
        description="Total number of posts the account is tagged in, as Instagram counts them. Null when the serving source does not report it.",
    )


class InstagramTaggedPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the post's sound, licensed track or original audio, the audioId instagram.audio_reels takes to list other reels using it. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    author: str = Field(
        description="Username of the account that posted and applied the tag, without the @ prefix. Populated whenever the provider has data for the entity."
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the posting account's profile avatar image.",
    )
    caption: str = Field(
        description="The post's caption text. Empty when the post has none. Populated whenever the provider has data for the entity."
    )
    caption_language: str | None = Field(
        default=None,
        alias="captionLanguage",
        description="Language Instagram detected for the caption, as a code such as en. Absent when Instagram detected none. Null when the serving source does not report it.",
    )
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of slides, present on carousel posts only. Null when the serving source does not report it.",
    )
    comments: int = Field(
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account. Null when the serving source does not report it.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video length in seconds, present on video posts and reels only.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the post on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the post on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="The post's numeric Instagram media ID, as a string. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        description="Number of likes on the post. Null when the source does not report it, including when the owner hides like counts."
    )
    location_address: str | None = Field(
        default=None,
        alias="locationAddress",
        description="Street address of the place the post is tagged at, as Instagram lists it. Absent when the place lists none. Null when the serving source does not report it.",
    )
    location_city: str | None = Field(
        default=None,
        alias="locationCity",
        description="City of the place the post is tagged at, as Instagram lists it. Absent when the place lists none. Null when the serving source does not report it.",
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Absent when the post has no location. Null when the serving source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the serving source does not report it.",
    )
    media: list[InstagramTaggedPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post, one per carousel slide. Null when the serving source does not report it.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when the serving source does not report it.",
    )
    reposts: int | None = Field(
        default=None,
        description="Number of times the post has been reposted to other accounts' profiles. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when the serving source does not report it.",
    )
    saves: int | None = Field(
        default=None,
        description="Number of times the post has been saved. Null when the serving source does not report it.",
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound on a reel or a post with music. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound. Null when the serving source does not report it.',
    )
    sponsors: list[InstagramTaggedPostsSponsor] | None = Field(
        default=None,
        description="Brand accounts the post names as its paid-partnership sponsors. Empty when it names none. Null when the serving source does not report it.",
    )
    tagged_users: list[InstagramTaggedPostsTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when the serving source does not report it.",
    )
    url: str = Field(
        description="Canonical URL of the post, with tracking query params stripped. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="True when the posting account carries a verified badge.",
    )
    views: int | None = Field(
        default=None,
        description="Instagram's own play count for the post, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews. Absent when the serving source does not report one.",
    )


class InstagramTaggedPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration of this item in seconds. Absent on photos, or when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class InstagramTaggedPostsSponsor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramTaggedPostsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramTrendingReelsData(BaseModel):
    reels: list[InstagramTrendingReelsReel] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramTrendingReelsReel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the author.",
    )
    caption: str
    comments: int = Field(
        description="Instagram comments on the reel, excluding the Facebook comments of a reel shared to Facebook."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="When Instagram says the reel was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="True when the reel carries an audio track.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    height: int | None = Field(
        default=None, description="Original pixel height of the media."
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None, description="Thumbnail image URL for the reel."
    )
    likes: int
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @.",
    )
    private: bool | None = Field(
        default=None, description="True when the author's account is private."
    )
    shortcode: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None, alias="userId", description="Instagram user id of the author."
    )
    verified: bool | None = Field(
        default=None,
        description="True when the author's account carries a verified badge.",
    )
    video_url: str | None = Field(
        default=None, alias="videoUrl", description="Direct URL to the reel video."
    )
    width: int | None = Field(
        default=None, description="Original pixel width of the media."
    )


class InstagramUserHighlightsData(BaseModel):
    highlights: list[InstagramUserHighlightsHighlight] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramUserHighlightsHighlight(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the account that owns the highlight.",
    )
    cover_url: str = Field(
        alias="coverUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Null when this source does not report it.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    media_count: int | None = Field(
        default=None,
        alias="mediaCount",
        description="Number of media items in the highlight. Null when this source does not report it.",
    )
    owner_handle: str = Field(
        alias="ownerHandle",
        description="Populated whenever the provider has data for the entity.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the account that owns the highlight.",
    )


class InstagramUserPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramUserPostsPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramUserPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    alt_text: str | None = Field(
        default=None,
        alias="altText",
        description="Instagram's generated accessibility description of the media. Absent or null when the serving source does not report it.",
    )
    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the post's sound, licensed track or original audio, the audioId instagram.audio_reels takes to list other reels using it. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account.",
    )
    caption: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of slides, present on carousel posts only. Null when the serving source does not report it.",
    )
    coauthors: list[InstagramUserPostsCoauthor] | None = Field(
        default=None,
        description="Accounts listed as coauthors of the post. Null when the serving source does not report it.",
    )
    comments: int = Field(
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Absent on photo posts.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the post on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the post on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Instagram media id. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether the post is pinned to the top of a profile grid. On a collaboration post this can be true because a coauthor pinned it to their own profile. Null when the serving source does not report it.",
    )
    likes: int = Field(
        description="Instagram likes on the post, excluding the Facebook likes of a post shared to Facebook, except from a source whose capabilities.fieldMeanings declares likes as includes_facebook: that source's count also includes them, because its data does not separate them."
    )
    location_address: str | None = Field(
        default=None,
        alias="locationAddress",
        description="Street address of the place the post is tagged at, as Instagram lists it. Absent when the place lists none. Null when the serving source does not report it.",
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Absent when the post has no location. Null when the serving source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the serving source does not report it.",
    )
    media: list[InstagramUserPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when the serving source does not report it.",
    )
    shortcode: str | None = Field(
        default=None,
        description="Instagram's short code of the post, the last part of its url. Absent or null when the serving source does not report it.",
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound on a reel or a post with music. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound. Null when the serving source does not report it.',
    )
    tagged_users: list[InstagramUserPostsTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when the serving source does not report it.",
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account. Null when the serving source does not report it.",
    )
    username: str = Field(
        description="Username of the account that posted. A profile feed includes collaborator posts, so this is not always the requested handle. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(description="True when the posting account is verified.")
    views: int | None = Field(
        default=None,
        description="Instagram's own play count for the post, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews. Present on video posts and reels only.",
    )


class InstagramUserPostsCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the coauthor account. Absent when the serving source does not report it.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramUserPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration of this item in seconds. Absent or null on photos, or when the serving source does not report it.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class InstagramUserPostsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge. Absent or null when the serving source does not report it.",
    )


class InstagramUserReelsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of reels, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    reels: list[InstagramUserReelsReel] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramUserReelsReel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the reel's sound, licensed track or original audio, the audioId instagram.audio_reels takes to list other reels using it. Absent or null when the reel has no sound or the serving source does not report it.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account.",
    )
    caption: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    coauthors: list[InstagramUserReelsCoauthor] | None = Field(
        default=None,
        description="Accounts listed as coauthors of the post. Null when the serving source does not report it.",
    )
    comments: int = Field(
        description="Instagram comments on the reel, excluding the Facebook comments of a reel shared to Facebook."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the reel was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account.",
    )
    displayed_views: int | None = Field(
        default=None,
        alias="displayedViews",
        description="The view count Instagram's app shows on the reels tab, which can be much smaller than views. Null when the serving source does not report it; none of AnyAPI's own sources do.",
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Reel duration in seconds. Null when the serving source does not report it.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the reel on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the reel on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Instagram media id. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether the post is pinned to the top of a profile grid. On a collaboration post this can be true because a coauthor pinned it to their own profile. Null when the serving source does not report it.",
    )
    likes: int = Field(
        description="Instagram likes on the reel, excluding the Facebook likes of a reel shared to Facebook, except from a source whose capabilities.fieldMeanings declares likes as includes_facebook: that source's count also includes them, because its data does not separate them."
    )
    location_address: str | None = Field(
        default=None,
        alias="locationAddress",
        description="Street address of the place the post is tagged at, as Instagram lists it. Absent when the place lists none. Null when the serving source does not report it.",
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Absent when the post has no location. Null when the serving source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the serving source does not report it.",
    )
    media: list[InstagramUserReelsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when the serving source does not report it.",
    )
    reposts: int | None = Field(
        default=None,
        description="Number of times the post has been reposted to other accounts' profiles. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when the serving source does not report it.",
    )
    saves: int | None = Field(
        default=None,
        description="Number of times the post has been saved. Null when the serving source does not report it.",
    )
    shortcode: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound on a reel or a post with music. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound. Null when the serving source does not report it.',
    )
    tagged_users: list[InstagramUserReelsTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when the serving source does not report it.",
    )
    url: str | None = Field(
        default=None,
        description="Canonical permalink to the reel. Absent or null when the serving source does not report it.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account.",
    )
    username: str = Field(
        description="Username of the account that posted the reel. A reels tab includes collaborator reels, so this is not always the requested handle. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(description="True when the posting account is verified.")
    views: int = Field(
        description="Instagram's own play count for the reel, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; displayedViews holds that figure when the serving source reports it."
    )


class InstagramUserReelsCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the coauthor account. Absent when the serving source does not report it.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramUserReelsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class InstagramUserReelsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge. Absent or null when the serving source does not report it.",
    )


class InstagramUserReelsLoggedInData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of reels, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    reels: list[InstagramUserReelsLoggedInReel] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class InstagramUserReelsLoggedInReel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Profile picture URL of the posting account.",
    )
    caption: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    captions_url: str | None = Field(
        default=None,
        alias="captionsUrl",
        description="Signed link to the reel's auto-generated caption track (SRT). Null when the reel has no caption track.",
    )
    coauthors: list[InstagramUserReelsLoggedInCoauthor] | None = Field(
        default=None,
        description="Accounts listed as coauthors of the post. Null when the serving source does not report it.",
    )
    comments: int = Field(
        description="Instagram comments, excluding Facebook comments of a cross-posted reel."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts. Null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the reel was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name of the posting account.",
    )
    duration_seconds: float = Field(
        alias="durationSeconds", description="Reel duration in seconds."
    )
    facebook_comments: int | None = Field(
        default=None,
        alias="facebookComments",
        description="Comments on the reel on Facebook when it is cross-posted there. Null when the reel is not cross-posted to Facebook.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the reel on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when the reel is not cross-posted to Facebook.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the reel on Facebook when it is cross-posted there. Null when the reel is not cross-posted to Facebook.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Instagram media id. Populated whenever the provider has data for the entity."
    )
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether the post is pinned to the top of a profile grid. On a collaboration post this can be true because a coauthor pinned it to their own profile. Null when the serving source does not report it.",
    )
    likes: int = Field(
        description="Instagram likes, excluding Facebook likes of a cross-posted reel."
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at. Absent when the post has no location. Null when the serving source does not report it.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees. Null when the serving source does not report it.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at. Null when the serving source does not report it.",
    )
    media: list[InstagramUserReelsLoggedInMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership. Null when the serving source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container. Null when the serving source does not report it.",
    )
    reposts: int | None = Field(
        default=None,
        description="Number of times the reel has been reposted to other accounts' profiles, as Instagram reports it to a logged-in viewer. Null when the serving source does not report it.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it. Null when the serving source does not report it.",
    )
    saves: int | None = Field(
        default=None,
        description="Number of times the reel has been saved, as Instagram reports it to a logged-in viewer. Null when the serving source does not report it.",
    )
    shared_to_facebook: bool | None = Field(
        default=None,
        alias="sharedToFacebook",
        description="True when the reel is cross-posted to Facebook and Instagram reports its Facebook figures. Null when the serving source does not report it.",
    )
    shortcode: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound. Null when the serving source does not report it.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound on a reel or a post with music. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound. Null when the serving source does not report it.',
    )
    tagged_users: list[InstagramUserReelsLoggedInTaggedUser] | None = Field(
        default=None,
        alias="taggedUsers",
        description="Accounts tagged in the media. Null when the serving source does not report it.",
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram user id of the posting account.",
    )
    username: str = Field(
        description="Username of the account that posted the reel. A reels tab includes collaborator reels, so this is not always the requested handle. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(description="True when the posting account is verified.")
    views: int = Field(
        description="Instagram's own play count for the reel, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews."
    )


class InstagramUserReelsLoggedInCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramUserReelsLoggedInMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = Field(
        default=None,
        description="Pixel height of the media item, when the lane reports it.",
    )
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media item, when the lane reports it.",
    )


class InstagramUserReelsLoggedInTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramUserRepostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of reposts, or null when there are no more. Pass it back as cursor to continue.",
    )
    posts: list[InstagramUserRepostsPost] = Field(
        description="Posts the account has reposted to its feed, newest first. Populated whenever the provider has data for the entity."
    )


class InstagramUserRepostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    alt_text: str | None = Field(
        default=None,
        alias="altText",
        description="Instagram's generated accessibility description of the media.",
    )
    audio_id: str | None = Field(
        default=None,
        alias="audioId",
        description="Instagram audio id of the sound; pass it to instagram.audio_reels as audioId to list reels that use it. Absent when the post has no sound.",
    )
    author: str = Field(
        description="Username of the account that posted it, without the leading @. Populated whenever the provider has data for the entity."
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="The author's numeric Instagram account id, as a string.",
    )
    author_name: str | None = Field(
        default=None, alias="authorName", description="The author's display name."
    )
    author_private: bool | None = Field(
        default=None,
        alias="authorPrivate",
        description="Whether the author's account is private.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the author carries Instagram's verified badge.",
    )
    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Author's profile picture URL, as Instagram's CDN serves it.",
    )
    caption: str = Field(description="Post caption text.")
    caption_edited: bool | None = Field(
        default=None,
        alias="captionEdited",
        description="Whether the caption has been edited since posting.",
    )
    carousel_count: int | None = Field(
        default=None,
        alias="carouselCount",
        description="Number of slides, present on carousel posts only.",
    )
    coauthors: list[InstagramUserRepostsCoauthor] | None = Field(
        default=None, description="Accounts listed as coauthors of the post."
    )
    comments: int = Field(
        description="Instagram comments on the post, excluding the Facebook comments of a post shared to Facebook."
    )
    counts_hidden: bool | None = Field(
        default=None,
        alias="countsHidden",
        description="Whether the author has hidden the like and view counts.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the post was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    facebook_likes: int | None = Field(
        default=None,
        alias="facebookLikes",
        description="Likes of the post on Facebook when it is cross-posted there, as the serving source reports them; a large count may be capped rather than exact. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    facebook_views: int | None = Field(
        default=None,
        alias="facebookViews",
        description="Plays of the post on Facebook when it is cross-posted there. Null when it is not cross-posted to Facebook or the serving source does not report it.",
    )
    has_audio: bool | None = Field(
        default=None,
        alias="hasAudio",
        description="Whether the video carries an audio track.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    height: int | None = Field(default=None, description="Media height in pixels.")
    id: str = Field(
        description="The post's numeric Instagram media ID, as a string. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Post image or video thumbnail URL, as Instagram's CDN serves it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    likes: int = Field(
        description="Instagram likes on the post, excluding the Facebook likes of a post shared to Facebook."
    )
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at.",
    )
    media_type: str | None = Field(
        default=None,
        alias="mediaType",
        description="What the post is: photo, video or carousel.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        default=None,
        alias="paidPartnership",
        description="Whether the post is tagged as a paid partnership.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the post, such as feed, clips or carousel_container.",
    )
    reshares: int | None = Field(
        default=None,
        description="Number of times the post has been reshared, when Instagram reports it.",
    )
    shortcode: str | None = Field(
        default=None,
        description="The post's short code, the segment Instagram puts in its URL.",
    )
    sound_author: str | None = Field(
        default=None,
        alias="soundAuthor",
        description="Credited artist of a licensed track, or the username of the account whose original audio it is. Absent when the post has no sound.",
    )
    sound_title: str | None = Field(
        default=None,
        alias="soundTitle",
        description='Name of the sound. "Original audio" means the creator\'s own audio rather than a licensed track. Absent when the post has no sound.',
    )
    tagged_users: list[InstagramUserRepostsTaggedUser] | None = Field(
        default=None, alias="taggedUsers", description="Accounts tagged in the media."
    )
    url: str = Field(
        description="Canonical URL of the post. Populated whenever the provider has data for the entity."
    )
    video_duration_seconds: float | None = Field(
        default=None,
        alias="videoDurationSeconds",
        description="Video length in seconds, present on video posts and reels only.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Direct video file URL, present on video posts and reels only.",
    )
    views: int | None = Field(
        default=None,
        description="Instagram's own play count for the post, without the Facebook plays of a cross-posted reel. This is not the view count Instagram's app shows, which can be much smaller; instagram.post returns that figure as displayedViews. Present on video posts and reels only.",
    )
    width: int | None = Field(default=None, description="Media width in pixels.")


class InstagramUserRepostsCoauthor(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")
    verified: bool | None = Field(
        default=None,
        description="Whether the account carries Instagram's verified badge.",
    )


class InstagramUserRepostsTaggedUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_name: str | None = Field(
        default=None, alias="displayName", description="Account display name."
    )
    user_id: str | None = Field(
        default=None,
        alias="userId",
        description="Instagram's numeric account id, as a string.",
    )
    username: str = Field(description="Instagram username without the leading @.")


class InstagramWebReelsSearchData(BaseModel):
    reels: list[InstagramWebReelsSearchReel] = Field(
        description="Reels matching the search. Populated whenever the provider has data for the entity."
    )


class InstagramWebReelsSearchReel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    caption: str = Field(
        description="Reel caption text. Populated whenever the provider has data for the entity."
    )
    comments: int = Field(
        description="Instagram comments on the reel, excluding the Facebook comments of a reel shared to Facebook."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="When Instagram says the reel was published, as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Instagram holds two dates for some reels, the day the reel first appeared and a later one, and a source can return either.",
    )
    duration_seconds: float | None = Field(
        alias="durationSeconds",
        description="Reel duration in seconds. Null when the source does not report it.",
    )
    hashtags: list[str] | None = Field(
        default=None,
        description="Hashtags carried in the caption, each including its leading #. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    likes: int = Field(description="Number of likes on the reel.")
    location_id: str | None = Field(
        default=None,
        alias="locationId",
        description="Instagram location id the post is tagged at.",
    )
    location_lat: float | None = Field(
        default=None,
        alias="locationLat",
        description="Latitude of the tagged location, in decimal degrees.",
    )
    location_lng: float | None = Field(
        default=None,
        alias="locationLng",
        description="Longitude of the tagged location, in decimal degrees.",
    )
    location_name: str | None = Field(
        default=None,
        alias="locationName",
        description="Name of the location the post is tagged at.",
    )
    mentions: list[str] | None = Field(
        default=None,
        description="Accounts @mentioned in the caption, each including its leading @. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    paid_partnership: bool | None = Field(
        alias="paidPartnership",
        description="True when the reel is a paid partnership. Null when this source does not report it.",
    )
    product_type: str | None = Field(
        default=None,
        alias="productType",
        description="Instagram's own surface label for the reel, such as clips.",
    )
    shortcode: str = Field(
        description="Instagram media shortcode. Populated whenever the provider has data for the entity."
    )
    thumbnail: str = Field(
        description="URL of the reel thumbnail image. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical URL of the reel. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="Username of the account that posted the reel. Populated whenever the provider has data for the entity."
    )
    verified: bool = Field(description="True when the posting account is verified.")


class InstagramNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def account_about(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramAccountAboutInput],
    ) -> RunResult[InstagramAccountAboutData]:
        """Instagram About This Account

        Get what Instagram's About this account page shows for a handle: when the
        account joined, the country it is based in, how many times it changed its
        username, and whether it is verified.

        Example:
            res = client.instagram.account_about(handle="meta")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.account_about", dict(input), options
        )
        return parse_run_result(raw, InstagramAccountAboutData)

    def audio_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramAudioReelsInput],
    ) -> RunResult[InstagramAudioReelsData]:
        """Instagram Reels by Audio

        List Instagram reels that use a given audio track by audio id.

        Example:
            res = client.instagram.audio_reels(audioId="1392969992841787")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.audio_reels", dict(input), options
        )
        return parse_run_result(raw, InstagramAudioReelsData)

    def iter_audio_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramAudioReelsInput],
    ) -> Paginator[InstagramAudioReelsReel, InstagramAudioReelsData]:
        """Iterate Instagram Reels by Audio results, following pagination cursors.

        Yields validated `InstagramAudioReelsReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.audio_reels",
            dict(input),
            "reels",
            item_model=InstagramAudioReelsReel,
            data_model=InstagramAudioReelsData,
            bare=False,
            options=options,
        )

    def basic_profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramBasicProfileInput],
    ) -> RunResult[InstagramBasicProfileData]:
        """Instagram Basic Profile

        Fetch an Instagram account's core public profile fields (followers, posts,
        bio, verification) by user id.

        Example:
            res = client.instagram.basic_profile(userId="314216")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.basic_profile", dict(input), options
        )
        return parse_run_result(raw, InstagramBasicProfileData)

    def comment_likers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentLikersInput],
    ) -> RunResult[InstagramCommentLikersData]:
        """Instagram Comment Likers

        List the accounts that liked an Instagram comment, one page of up to 50
        likers per call with cursor pagination, with each liker's handle, display
        name, verified and private flags and avatar.

        Example:
            res = client.instagram.comment_likers(commentId="18094024946698045")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.comment_likers", dict(input), options
        )
        return parse_run_result(raw, InstagramCommentLikersData)

    def iter_comment_likers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentLikersInput],
    ) -> Paginator[InstagramCommentLikersLiker, InstagramCommentLikersData]:
        """Iterate Instagram Comment Likers results, following pagination cursors.

        Yields validated `InstagramCommentLikersLiker` items from the `likers` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.comment_likers",
            dict(input),
            "likers",
            item_model=InstagramCommentLikersLiker,
            data_model=InstagramCommentLikersData,
            bare=False,
            options=options,
        )

    def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentRepliesInput],
    ) -> RunResult[InstagramCommentRepliesData]:
        """Instagram Comment Replies

        List the replies to an Instagram comment with cursor pagination (text,
        author, likes).

        Example:
            res = client.instagram.comment_replies(commentId="18126632131325044", url="https://www.instagram.com/p/C8rKmYvsrck/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.comment_replies", dict(input), options
        )
        return parse_run_result(raw, InstagramCommentRepliesData)

    def iter_comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentRepliesInput],
    ) -> Paginator[InstagramCommentRepliesComment, InstagramCommentRepliesData]:
        """Iterate Instagram Comment Replies results, following pagination cursors.

        Yields validated `InstagramCommentRepliesComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.comment_replies",
            dict(input),
            "comments",
            item_model=InstagramCommentRepliesComment,
            data_model=InstagramCommentRepliesData,
            bare=False,
            options=options,
        )

    def embed(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramEmbedInput],
    ) -> RunResult[InstagramEmbedData]:
        """Instagram Profile Embed

        Fetch the public embed HTML for an Instagram profile by handle.

        Example:
            res = client.instagram.embed(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.embed", dict(input), options
        )
        return parse_run_result(raw, InstagramEmbedData)

    def find_hashtags(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFindHashtagsInput],
    ) -> RunResult[InstagramFindHashtagsData]:
        """Instagram Hashtag Finder

        Find Instagram hashtags by keyword: get the matching tags, usually around 55
        per search, each with its name, link, post count, and tag id. To list the
        posts under a hashtag you already know, use instagram.search_hashtag.

        Example:
            res = client.instagram.find_hashtags(query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.find_hashtags", dict(input), options
        )
        return parse_run_result(raw, InstagramFindHashtagsData)

    def followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowersInput],
    ) -> RunResult[InstagramFollowersData]:
        """Instagram Followers

        List the followers of any public Instagram account by username: follower
        usernames, names, and profile details. Pass nextCursor back as cursor to
        page through the list. Verified accounts usually return only one page of
        about 50; set fullCoverage to get more of them (about 80 to 100 in tests),
        billed per page at a higher price. A long list can end before the count
        shown on the profile.

        Example:
            res = client.instagram.followers(username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.followers", dict(input), options
        )
        return parse_run_result(raw, InstagramFollowersData)

    def iter_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowersInput],
    ) -> Paginator[InstagramFollowersItem, InstagramFollowersData]:
        """Iterate Instagram Followers results, following pagination cursors.

        Yields validated `InstagramFollowersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.followers",
            dict(input),
            "items",
            item_model=InstagramFollowersItem,
            data_model=InstagramFollowersData,
            bare=False,
            options=options,
        )

    def following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowingInput],
    ) -> RunResult[InstagramFollowingData]:
        """Instagram Following

        List the accounts a public Instagram user follows: usernames, names, and
        profile details. Pass nextCursor back as cursor to page through the list. A
        long list can end before the count shown on the profile.

        Example:
            res = client.instagram.following(username="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.following", dict(input), options
        )
        return parse_run_result(raw, InstagramFollowingData)

    def iter_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowingInput],
    ) -> Paginator[InstagramFollowingItem, InstagramFollowingData]:
        """Iterate Instagram Following results, following pagination cursors.

        Yields validated `InstagramFollowingItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.following",
            dict(input),
            "items",
            item_model=InstagramFollowingItem,
            data_model=InstagramFollowingData,
            bare=False,
            options=options,
        )

    def hashtag_analytics(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagAnalyticsInput],
    ) -> RunResult[InstagramHashtagAnalyticsData]:
        """Instagram Hashtag Analytics

        Get the total post count for any Instagram hashtag.

        Example:
            res = client.instagram.hashtag_analytics(hashtag="travel", limit=5)
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.hashtag_analytics", dict(input), options
        )
        return parse_run_result(raw, InstagramHashtagAnalyticsData)

    def hashtag_recent_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagRecentPostsInput],
    ) -> RunResult[InstagramHashtagRecentPostsData]:
        """Instagram Hashtag Recent Posts

        Instagram posts published under a hashtag, newest first, read from its live
        chronological feed rather than a web search index. Built for monitoring:
        results arrive within a couple of minutes of posting, so engagement counts
        are usually still zero and reels do not appear (Instagram keeps those on a
        separate tab). For engagement-ranked results use
        instagram.hashtag_top_posts; for older relevance-ranked results use
        instagram.search_hashtag.

        Example:
            res = client.instagram.hashtag_recent_posts(hashtag="skincare")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.hashtag_recent_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramHashtagRecentPostsData)

    def iter_hashtag_recent_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagRecentPostsInput],
    ) -> Paginator[InstagramHashtagRecentPostsPost, InstagramHashtagRecentPostsData]:
        """Iterate Instagram Hashtag Recent Posts results, following pagination cursors.

        Yields validated `InstagramHashtagRecentPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.hashtag_recent_posts",
            dict(input),
            "posts",
            item_model=InstagramHashtagRecentPostsPost,
            data_model=InstagramHashtagRecentPostsData,
            bare=False,
            options=options,
        )

    def hashtag_top_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagTopPostsInput],
    ) -> RunResult[InstagramHashtagTopPostsData]:
        """Instagram Hashtag Top Posts

        Instagram's own top-ranked posts for a hashtag, read from its live hashtag
        feed rather than a web search index, with view, like, and comment counts.
        Reels-heavy and engagement-ranked, so it answers what is performing on a tag
        right now. For older relevance-ranked results with date and media-type
        filters use instagram.search_hashtag; for the chronological feed use
        instagram.hashtag_recent_posts.

        Example:
            res = client.instagram.hashtag_top_posts(hashtag="skincare")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.hashtag_top_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramHashtagTopPostsData)

    def iter_hashtag_top_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagTopPostsInput],
    ) -> Paginator[InstagramHashtagTopPostsPost, InstagramHashtagTopPostsData]:
        """Iterate Instagram Hashtag Top Posts results, following pagination cursors.

        Yields validated `InstagramHashtagTopPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.hashtag_top_posts",
            dict(input),
            "posts",
            item_model=InstagramHashtagTopPostsPost,
            data_model=InstagramHashtagTopPostsData,
            bare=False,
            options=options,
        )

    def highlight_detail(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHighlightDetailInput],
    ) -> RunResult[InstagramHighlightDetailData]:
        """Instagram Highlight Detail

        Fetch the details and media items of a single Instagram story highlight by
        id or highlight URL.

        Example:
            res = client.instagram.highlight_detail(id="18201653992314974")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.highlight_detail", dict(input), options
        )
        return parse_run_result(raw, InstagramHighlightDetailData)

    def location_details(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramLocationDetailsInput],
    ) -> RunResult[InstagramLocationDetailsData]:
        """Instagram Location Details

        Look up one Instagram location by id: its name, category, coordinates,
        number of tagged posts and page slug, plus the street address, postal code,
        phone and linked business account when Instagram lists them.

        Example:
            res = client.instagram.location_details(locationId="407473226252797")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.location_details", dict(input), options
        )
        return parse_run_result(raw, InstagramLocationDetailsData)

    def location_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramLocationPostsInput],
    ) -> RunResult[InstagramLocationPostsData]:
        """Instagram Location Posts

        List public Instagram posts tagged at a location, ranked or most recent,
        with cursor pagination.

        Example:
            res = client.instagram.location_posts(locationId="103912118089363", sort="recent")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.location_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramLocationPostsData)

    def iter_location_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramLocationPostsInput],
    ) -> Paginator[InstagramLocationPostsPost, InstagramLocationPostsData]:
        """Iterate Instagram Location Posts results, following pagination cursors.

        Yields validated `InstagramLocationPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.location_posts",
            dict(input),
            "posts",
            item_model=InstagramLocationPostsPost,
            data_model=InstagramLocationPostsData,
            bare=False,
            options=options,
        )

    def media_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramMediaTranscriptInput],
    ) -> RunResult[InstagramMediaTranscriptData]:
        """Instagram Media Transcript

        Get the spoken-audio transcript text for an Instagram post or reel by URL,
        for videos of up to two minutes. For longer videos, use
        instagram.reel_transcript.

        Example:
            res = client.instagram.media_transcript(url="https://www.instagram.com/reel/DHsD6HGqJhp/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.media_transcript", dict(input), options
        )
        return parse_run_result(raw, InstagramMediaTranscriptData)

    def post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostInput],
    ) -> RunResult[InstagramPostData]:
        """Instagram Post

        Fetch a single Instagram post or reel by URL (media URLs, like count, owner,
        type) as normalized JSON. Turn on hostVideo to also get the post's video on
        a hosted MP4 link that plays without an Instagram session, charged as an
        extra on top of the price. If you want the spoken words as well,
        instagram.reel_transcript transcribes the same reel.

        Example:
            res = client.instagram.post(url="https://www.instagram.com/reel/DWzrfE2kaY8/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.post", dict(input), options
        )
        return parse_run_result(raw, InstagramPostData)

    def post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostCommentsInput],
    ) -> RunResult[InstagramPostCommentsData]:
        """Instagram Post Comments

        Get Instagram comments: list the comments on an Instagram post or reel by
        URL, with text, author, and likes.

        Example:
            res = client.instagram.post_comments(url="https://www.instagram.com/reel/DWzrfE2kaY8/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.post_comments", dict(input), options
        )
        return parse_run_result(raw, InstagramPostCommentsData)

    def iter_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostCommentsInput],
    ) -> Paginator[InstagramPostCommentsComment, InstagramPostCommentsData]:
        """Iterate Instagram Post Comments results, following pagination cursors.

        Yields validated `InstagramPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.post_comments",
            dict(input),
            "comments",
            item_model=InstagramPostCommentsComment,
            data_model=InstagramPostCommentsData,
            bare=False,
            options=options,
        )

    def post_likers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostLikersInput],
    ) -> RunResult[InstagramPostLikersData]:
        """Instagram Post Likers

        List the accounts that liked a public Instagram post, one page of likers per
        call, with each liker's handle, display name, verified flag and avatar.

        Example:
            res = client.instagram.post_likers(url="https://www.instagram.com/reel/DWzrfE2kaY8/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.post_likers", dict(input), options
        )
        return parse_run_result(raw, InstagramPostLikersData)

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramProfileInput],
    ) -> RunResult[InstagramProfileData]:
        """Instagram Profile

        Get an Instagram profile and user info by username: followers, following,
        post count, bio, links, and verified status for any public account.

        Example:
            res = client.instagram.profile(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.profile", dict(input), options
        )
        return parse_run_result(raw, InstagramProfileData)

    def profile_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramProfileContactInput],
    ) -> RunResult[InstagramProfileContactData]:
        """Instagram Profile Contact Info

        Look up the contact email and phone number an Instagram creator or business
        publishes on its profile, including the address behind the profile's Email
        button that public profile lookups do not return.

        Example:
            res = client.instagram.profile_contact(handle="eminenceorganics")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.profile_contact", dict(input), options
        )
        return parse_run_result(raw, InstagramProfileContactData)

    def reel_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramReelTranscriptInput],
    ) -> RunResult[InstagramReelTranscriptData]:
        """Instagram Reel Transcript

        Transcribe any public Instagram reel or video post: the full speech
        transcript, speaker labels, and word-level timestamps, from a reel, /p/, or
        /tv/ URL or an Instagram CDN media URL you already hold. A video post is
        transcribed exactly like a reel. A photo post comes back found with its
        record and an empty transcript, charged the request price only.
        Transcription runs on MAI-Transcribe, chosen for its accuracy and its
        speaker labels. Turn on hostVideo to also get the MP4 on a hosted link that
        plays without an Instagram session. If you only want the text,
        instagram.media_transcript is the cheaper transcript-only option; if you
        only want the file, instagram.post is where you go.

        Example:
            res = client.instagram.reel_transcript(hostVideo=True, url="https://www.instagram.com/reel/CfY6jCIgH-P/", wordTimestamps=False)
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.reel_transcript", dict(input), options
        )
        return parse_run_result(raw, InstagramReelTranscriptData)

    def reels_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramReelsSearchInput],
    ) -> RunResult[InstagramReelsSearchData]:
        """Instagram Reels Search

        Search Instagram Reels by keyword: matching reels with view, like, and
        comment counts, caption, creator, and duration, ranked by relevance. To
        narrow by recency, use instagram.web_reels_search.

        Example:
            res = client.instagram.reels_search(query="travel")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.reels_search", dict(input), options
        )
        return parse_run_result(raw, InstagramReelsSearchData)

    def iter_reels_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramReelsSearchInput],
    ) -> Paginator[InstagramReelsSearchReel, InstagramReelsSearchData]:
        """Iterate Instagram Reels Search results, following pagination cursors.

        Yields validated `InstagramReelsSearchReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.reels_search",
            dict(input),
            "reels",
            item_model=InstagramReelsSearchReel,
            data_model=InstagramReelsSearchData,
            bare=False,
            options=options,
        )

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchInput],
    ) -> RunResult[InstagramSearchData]:
        """Instagram Search

        Search Instagram for user profiles by keyword and get matching accounts with
        handles, names, and links.

        Example:
            res = client.instagram.search(query="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchData)

    def search_audio(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchAudioInput],
    ) -> RunResult[InstagramSearchAudioData]:
        """Instagram Audio Search

        Search Instagram's audio library by keyword and get licensed tracks and
        creators' original sounds, each with an audio id you can pass to
        instagram.audio_reels, its title, artist, and length.

        Example:
            res = client.instagram.search_audio(query="despacito")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_audio", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchAudioData)

    def search_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchFollowersInput],
    ) -> RunResult[InstagramSearchFollowersData]:
        """Instagram Search Followers

        Search the followers of a public Instagram account by name or username,
        using Instagram's own follower search. On smaller accounts it searches the
        whole follower list and returns close matches ranked by Instagram. On large
        accounts Instagram does not support searching followers, so the result is
        the account's most recent followers instead, whatever the query. Returns
        usernames, names, and profile details.

        Example:
            res = client.instagram.search_followers(query="museum", username="nysmuseums")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_followers", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchFollowersData)

    def search_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchFollowingInput],
    ) -> RunResult[InstagramSearchFollowingData]:
        """Instagram Search Following

        Search the accounts a public Instagram user follows by name or username.
        Matching is Instagram's own loose search, so results are close matches
        ranked by Instagram and some may not contain your exact word. Returns
        usernames, names, and profile details.

        Example:
            res = client.instagram.search_following(query="skin", username="moogooskincare")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_following", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchFollowingData)

    def search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchHashtagInput],
    ) -> RunResult[InstagramSearchHashtagData]:
        """Instagram Hashtag Search

        Search posts under an Instagram hashtag through a web search index rather
        than Instagram's own hashtag feed. That is what lets it filter by date and
        media type and return reels whose like counts have settled, and it is also
        why results skew older (median around three months) and stop at roughly 110
        per hashtag. For Instagram's own live ranking of a tag use
        instagram.hashtag_top_posts, and for the chronological feed use
        instagram.hashtag_recent_posts.

        Example:
            res = client.instagram.search_hashtag(datePosted="last-month", hashtag="skincare", mediaType="reel")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_hashtag", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchHashtagData)

    def iter_search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchHashtagInput],
    ) -> Paginator[InstagramSearchHashtagPost, InstagramSearchHashtagData]:
        """Iterate Instagram Hashtag Search results, following pagination cursors.

        Yields validated `InstagramSearchHashtagPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.search_hashtag",
            dict(input),
            "posts",
            item_model=InstagramSearchHashtagPost,
            data_model=InstagramSearchHashtagData,
            bare=False,
            options=options,
        )

    def search_locations(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchLocationsInput],
    ) -> RunResult[InstagramSearchLocationsData]:
        """Instagram Location Search

        Search Instagram locations by keyword and return each place's id, name,
        address and coordinates.

        Example:
            res = client.instagram.search_locations(query="Eiffel Tower")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_locations", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchLocationsData)

    def search_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesInput],
    ) -> RunResult[InstagramSearchProfilesData]:
        """Instagram Profile Search

        Search public Instagram profiles by a bio or caption keyword through a web
        search index rather than Instagram's own user search. Results are the
        profiles that index has found for the keyword, so coverage skews to accounts
        it has indexed. For Instagram's own user search use instagram.search.

        Example:
            res = client.instagram.search_profiles(query="coffee roaster")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_profiles", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchProfilesData)

    def iter_search_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesInput],
    ) -> Paginator[InstagramSearchProfilesProfile, InstagramSearchProfilesData]:
        """Iterate Instagram Profile Search results, following pagination cursors.

        Yields validated `InstagramSearchProfilesProfile` items from the `profiles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.search_profiles",
            dict(input),
            "profiles",
            item_model=InstagramSearchProfilesProfile,
            data_model=InstagramSearchProfilesData,
            bare=False,
            options=options,
        )

    def search_profiles_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesContactInput],
    ) -> RunResult[InstagramSearchProfilesContactData]:
        """Instagram Profile Search with Contact

        Search public Instagram profiles by a word in their username or display name
        and get each account's country, the month it joined, and the public email
        and phone number it lists. Charged per profile that comes back with those
        details.

        Example:
            res = client.instagram.search_profiles_contact(query="skincare")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_profiles_contact", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchProfilesContactData)

    def iter_search_profiles_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesContactInput],
    ) -> Paginator[
        InstagramSearchProfilesContactProfile, InstagramSearchProfilesContactData
    ]:
        """Iterate Instagram Profile Search with Contact results, following pagination cursors.

        Yields validated `InstagramSearchProfilesContactProfile` items from the `profiles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.search_profiles_contact",
            dict(input),
            "profiles",
            item_model=InstagramSearchProfilesContactProfile,
            data_model=InstagramSearchProfilesContactData,
            bare=False,
            options=options,
        )

    def shop_about(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramShopAboutInput],
    ) -> RunResult[InstagramShopAboutData]:
        """Instagram Shop About

        Get what an Instagram shop's About page shows for a handle: the shop's
        business name, address, email, phone, website and privacy policy link, and
        its logo.

        Example:
            res = client.instagram.shop_about(handle="nike")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.shop_about", dict(input), options
        )
        return parse_run_result(raw, InstagramShopAboutData)

    def similar_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSimilarProfilesInput],
    ) -> RunResult[InstagramSimilarProfilesData]:
        """Instagram Similar Profiles

        List the related profiles Instagram's website shows for a public profile,
        with each account's handle, display name, verified flag and avatar. This is
        Instagram's shorter web list: it often holds only a few accounts and can be
        empty even for a large profile. For the full list of accounts Instagram
        suggests as similar, use instagram.suggested_profiles.

        Example:
            res = client.instagram.similar_profiles(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.similar_profiles", dict(input), options
        )
        return parse_run_result(raw, InstagramSimilarProfilesData)

    def stories_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramStoriesFullInput],
    ) -> RunResult[InstagramStoriesFullData]:
        """Instagram Stories (full)

        Fetch a public Instagram account's currently live stories with media, type,
        dimensions, posting time, and 24-hour expiry by username.

        Example:
            res = client.instagram.stories_full(username="nba")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.stories_full", dict(input), options
        )
        return parse_run_result(raw, InstagramStoriesFullData)

    def stories_thin(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramStoriesThinInput],
    ) -> RunResult[InstagramStoriesThinData]:
        """Instagram Stories (basic)

        Fetch a public Instagram account's currently live stories - media URL,
        owner, and posting time - by username. Lightweight projection; for media
        type, dimensions, and the 24h expiry time use instagram.stories_full.

        Example:
            res = client.instagram.stories_thin(username="nba")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.stories_thin", dict(input), options
        )
        return parse_run_result(raw, InstagramStoriesThinData)

    def story(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramStoryInput],
    ) -> RunResult[InstagramStoryData]:
        """Instagram Story

        Fetch one live Instagram story by its link or id, with its image or video,
        posting time, author, and the accounts, links and stickers placed on it.

        Example:
            res = client.instagram.story(url="https://www.instagram.com/stories/nasa/4029751009399397766/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.story", dict(input), options
        )
        return parse_run_result(raw, InstagramStoryData)

    def suggested_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSuggestedProfilesInput],
    ) -> RunResult[InstagramSuggestedProfilesData]:
        """Instagram Suggested Profiles

        List the full set of accounts Instagram suggests as similar to a public
        profile, the list its app shows, with each account's handle, display name,
        verified flag, private flag and avatar. For the shorter related-profiles
        list Instagram's website shows, at a lower price, use
        instagram.similar_profiles.

        Example:
            res = client.instagram.suggested_profiles(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.suggested_profiles", dict(input), options
        )
        return parse_run_result(raw, InstagramSuggestedProfilesData)

    def tagged_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramTaggedPostsInput],
    ) -> RunResult[InstagramTaggedPostsData]:
        """Instagram Tagged Posts

        List the posts an Instagram user is tagged in, with cursor pagination
        (author, caption, likes, comments).

        Example:
            res = client.instagram.tagged_posts(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.tagged_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramTaggedPostsData)

    def iter_tagged_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramTaggedPostsInput],
    ) -> Paginator[InstagramTaggedPostsPost, InstagramTaggedPostsData]:
        """Iterate Instagram Tagged Posts results, following pagination cursors.

        Yields validated `InstagramTaggedPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.tagged_posts",
            dict(input),
            "posts",
            item_model=InstagramTaggedPostsPost,
            data_model=InstagramTaggedPostsData,
            bare=False,
            options=options,
        )

    def trending_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramTrendingReelsInput],
    ) -> RunResult[InstagramTrendingReelsData]:
        """Instagram Trending Reels

        List currently trending Instagram reels. Instagram does not return play
        counts on this feed.

        Example:
            res = client.instagram.trending_reels()
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.trending_reels", dict(input), options
        )
        return parse_run_result(raw, InstagramTrendingReelsData)

    def user_highlights(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserHighlightsInput],
    ) -> RunResult[InstagramUserHighlightsData]:
        """Instagram User Highlights

        List an Instagram account's story highlight reels by handle.

        Example:
            res = client.instagram.user_highlights(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_highlights", dict(input), options
        )
        return parse_run_result(raw, InstagramUserHighlightsData)

    def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserPostsInput],
    ) -> RunResult[InstagramUserPostsData]:
        """Instagram User Posts

        Get an Instagram user's posts by username: recent posts and reels with
        captions, like counts, and comment counts.

        Example:
            res = client.instagram.user_posts(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserPostsInput],
    ) -> Paginator[InstagramUserPostsPost, InstagramUserPostsData]:
        """Iterate Instagram User Posts results, following pagination cursors.

        Yields validated `InstagramUserPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.user_posts",
            dict(input),
            "posts",
            item_model=InstagramUserPostsPost,
            data_model=InstagramUserPostsData,
            bare=False,
            options=options,
        )

    def user_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsInput],
    ) -> RunResult[InstagramUserReelsData]:
        """Instagram User Reels

        List an Instagram account's reels by handle with cursor pagination (caption,
        plays, likes, comments).

        Example:
            res = client.instagram.user_reels(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_reels", dict(input), options
        )
        return parse_run_result(raw, InstagramUserReelsData)

    def iter_user_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsInput],
    ) -> Paginator[InstagramUserReelsReel, InstagramUserReelsData]:
        """Iterate Instagram User Reels results, following pagination cursors.

        Yields validated `InstagramUserReelsReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.user_reels",
            dict(input),
            "reels",
            item_model=InstagramUserReelsReel,
            data_model=InstagramUserReelsData,
            bare=False,
            options=options,
        )

    def user_reels_logged_in(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsLoggedInInput],
    ) -> RunResult[InstagramUserReelsLoggedInData]:
        """Instagram User Reels (Logged In)

        List an Instagram account's reels by handle as a logged-in Instagram viewer
        sees them, with cursor pagination: everything instagram.user_reels returns
        plus saves, reposts, the caption-track URL and, for reels cross-posted to
        Facebook, the Facebook views, likes and comments. Views, likes and comments
        are Instagram-only; the Facebook figures are reported separately.

        Example:
            res = client.instagram.user_reels_logged_in(handle="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_reels_logged_in", dict(input), options
        )
        return parse_run_result(raw, InstagramUserReelsLoggedInData)

    def iter_user_reels_logged_in(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsLoggedInInput],
    ) -> Paginator[InstagramUserReelsLoggedInReel, InstagramUserReelsLoggedInData]:
        """Iterate Instagram User Reels (Logged In) results, following pagination cursors.

        Yields validated `InstagramUserReelsLoggedInReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.user_reels_logged_in",
            dict(input),
            "reels",
            item_model=InstagramUserReelsLoggedInReel,
            data_model=InstagramUserReelsLoggedInData,
            bare=False,
            options=options,
        )

    def user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserRepostsInput],
    ) -> RunResult[InstagramUserRepostsData]:
        """Instagram User Reposts

        List the posts a public Instagram account has reposted to its feed, with
        cursor pagination.

        Example:
            res = client.instagram.user_reposts(userId="787132")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_reposts", dict(input), options
        )
        return parse_run_result(raw, InstagramUserRepostsData)

    def iter_user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserRepostsInput],
    ) -> Paginator[InstagramUserRepostsPost, InstagramUserRepostsData]:
        """Iterate Instagram User Reposts results, following pagination cursors.

        Yields validated `InstagramUserRepostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "instagram.user_reposts",
            dict(input),
            "posts",
            item_model=InstagramUserRepostsPost,
            data_model=InstagramUserRepostsData,
            bare=False,
            options=options,
        )

    def web_reels_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramWebReelsSearchInput],
    ) -> RunResult[InstagramWebReelsSearchData]:
        """Instagram Reels Web Search

        Search Instagram Reels by keyword, optionally narrowed by recency: matching
        reels with like and comment counts, caption, creator, and duration. No view
        counts; for those, use instagram.reels_search.

        Example:
            res = client.instagram.web_reels_search(query="travel")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.web_reels_search", dict(input), options
        )
        return parse_run_result(raw, InstagramWebReelsSearchData)


class AsyncInstagramNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def account_about(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramAccountAboutInput],
    ) -> RunResult[InstagramAccountAboutData]:
        """Instagram About This Account

        Get what Instagram's About this account page shows for a handle: when the
        account joined, the country it is based in, how many times it changed its
        username, and whether it is verified.

        Example:
            res = client.instagram.account_about(handle="meta")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.account_about", dict(input), options
        )
        return parse_run_result(raw, InstagramAccountAboutData)

    async def audio_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramAudioReelsInput],
    ) -> RunResult[InstagramAudioReelsData]:
        """Instagram Reels by Audio

        List Instagram reels that use a given audio track by audio id.

        Example:
            res = client.instagram.audio_reels(audioId="1392969992841787")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.audio_reels", dict(input), options
        )
        return parse_run_result(raw, InstagramAudioReelsData)

    def iter_audio_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramAudioReelsInput],
    ) -> AsyncPaginator[InstagramAudioReelsReel, InstagramAudioReelsData]:
        """Iterate Instagram Reels by Audio results, following pagination cursors.

        Yields validated `InstagramAudioReelsReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.audio_reels",
            dict(input),
            "reels",
            item_model=InstagramAudioReelsReel,
            data_model=InstagramAudioReelsData,
            bare=False,
            options=options,
        )

    async def basic_profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramBasicProfileInput],
    ) -> RunResult[InstagramBasicProfileData]:
        """Instagram Basic Profile

        Fetch an Instagram account's core public profile fields (followers, posts,
        bio, verification) by user id.

        Example:
            res = client.instagram.basic_profile(userId="314216")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.basic_profile", dict(input), options
        )
        return parse_run_result(raw, InstagramBasicProfileData)

    async def comment_likers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentLikersInput],
    ) -> RunResult[InstagramCommentLikersData]:
        """Instagram Comment Likers

        List the accounts that liked an Instagram comment, one page of up to 50
        likers per call with cursor pagination, with each liker's handle, display
        name, verified and private flags and avatar.

        Example:
            res = client.instagram.comment_likers(commentId="18094024946698045")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.comment_likers", dict(input), options
        )
        return parse_run_result(raw, InstagramCommentLikersData)

    def iter_comment_likers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentLikersInput],
    ) -> AsyncPaginator[InstagramCommentLikersLiker, InstagramCommentLikersData]:
        """Iterate Instagram Comment Likers results, following pagination cursors.

        Yields validated `InstagramCommentLikersLiker` items from the `likers` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.comment_likers",
            dict(input),
            "likers",
            item_model=InstagramCommentLikersLiker,
            data_model=InstagramCommentLikersData,
            bare=False,
            options=options,
        )

    async def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentRepliesInput],
    ) -> RunResult[InstagramCommentRepliesData]:
        """Instagram Comment Replies

        List the replies to an Instagram comment with cursor pagination (text,
        author, likes).

        Example:
            res = client.instagram.comment_replies(commentId="18126632131325044", url="https://www.instagram.com/p/C8rKmYvsrck/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.comment_replies", dict(input), options
        )
        return parse_run_result(raw, InstagramCommentRepliesData)

    def iter_comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramCommentRepliesInput],
    ) -> AsyncPaginator[InstagramCommentRepliesComment, InstagramCommentRepliesData]:
        """Iterate Instagram Comment Replies results, following pagination cursors.

        Yields validated `InstagramCommentRepliesComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.comment_replies",
            dict(input),
            "comments",
            item_model=InstagramCommentRepliesComment,
            data_model=InstagramCommentRepliesData,
            bare=False,
            options=options,
        )

    async def embed(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramEmbedInput],
    ) -> RunResult[InstagramEmbedData]:
        """Instagram Profile Embed

        Fetch the public embed HTML for an Instagram profile by handle.

        Example:
            res = client.instagram.embed(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.embed", dict(input), options
        )
        return parse_run_result(raw, InstagramEmbedData)

    async def find_hashtags(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFindHashtagsInput],
    ) -> RunResult[InstagramFindHashtagsData]:
        """Instagram Hashtag Finder

        Find Instagram hashtags by keyword: get the matching tags, usually around 55
        per search, each with its name, link, post count, and tag id. To list the
        posts under a hashtag you already know, use instagram.search_hashtag.

        Example:
            res = client.instagram.find_hashtags(query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.find_hashtags", dict(input), options
        )
        return parse_run_result(raw, InstagramFindHashtagsData)

    async def followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowersInput],
    ) -> RunResult[InstagramFollowersData]:
        """Instagram Followers

        List the followers of any public Instagram account by username: follower
        usernames, names, and profile details. Pass nextCursor back as cursor to
        page through the list. Verified accounts usually return only one page of
        about 50; set fullCoverage to get more of them (about 80 to 100 in tests),
        billed per page at a higher price. A long list can end before the count
        shown on the profile.

        Example:
            res = client.instagram.followers(username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.followers", dict(input), options
        )
        return parse_run_result(raw, InstagramFollowersData)

    def iter_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowersInput],
    ) -> AsyncPaginator[InstagramFollowersItem, InstagramFollowersData]:
        """Iterate Instagram Followers results, following pagination cursors.

        Yields validated `InstagramFollowersItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.followers",
            dict(input),
            "items",
            item_model=InstagramFollowersItem,
            data_model=InstagramFollowersData,
            bare=False,
            options=options,
        )

    async def following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowingInput],
    ) -> RunResult[InstagramFollowingData]:
        """Instagram Following

        List the accounts a public Instagram user follows: usernames, names, and
        profile details. Pass nextCursor back as cursor to page through the list. A
        long list can end before the count shown on the profile.

        Example:
            res = client.instagram.following(username="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.following", dict(input), options
        )
        return parse_run_result(raw, InstagramFollowingData)

    def iter_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramFollowingInput],
    ) -> AsyncPaginator[InstagramFollowingItem, InstagramFollowingData]:
        """Iterate Instagram Following results, following pagination cursors.

        Yields validated `InstagramFollowingItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.following",
            dict(input),
            "items",
            item_model=InstagramFollowingItem,
            data_model=InstagramFollowingData,
            bare=False,
            options=options,
        )

    async def hashtag_analytics(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagAnalyticsInput],
    ) -> RunResult[InstagramHashtagAnalyticsData]:
        """Instagram Hashtag Analytics

        Get the total post count for any Instagram hashtag.

        Example:
            res = client.instagram.hashtag_analytics(hashtag="travel", limit=5)
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.hashtag_analytics", dict(input), options
        )
        return parse_run_result(raw, InstagramHashtagAnalyticsData)

    async def hashtag_recent_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagRecentPostsInput],
    ) -> RunResult[InstagramHashtagRecentPostsData]:
        """Instagram Hashtag Recent Posts

        Instagram posts published under a hashtag, newest first, read from its live
        chronological feed rather than a web search index. Built for monitoring:
        results arrive within a couple of minutes of posting, so engagement counts
        are usually still zero and reels do not appear (Instagram keeps those on a
        separate tab). For engagement-ranked results use
        instagram.hashtag_top_posts; for older relevance-ranked results use
        instagram.search_hashtag.

        Example:
            res = client.instagram.hashtag_recent_posts(hashtag="skincare")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.hashtag_recent_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramHashtagRecentPostsData)

    def iter_hashtag_recent_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagRecentPostsInput],
    ) -> AsyncPaginator[
        InstagramHashtagRecentPostsPost, InstagramHashtagRecentPostsData
    ]:
        """Iterate Instagram Hashtag Recent Posts results, following pagination cursors.

        Yields validated `InstagramHashtagRecentPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.hashtag_recent_posts",
            dict(input),
            "posts",
            item_model=InstagramHashtagRecentPostsPost,
            data_model=InstagramHashtagRecentPostsData,
            bare=False,
            options=options,
        )

    async def hashtag_top_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagTopPostsInput],
    ) -> RunResult[InstagramHashtagTopPostsData]:
        """Instagram Hashtag Top Posts

        Instagram's own top-ranked posts for a hashtag, read from its live hashtag
        feed rather than a web search index, with view, like, and comment counts.
        Reels-heavy and engagement-ranked, so it answers what is performing on a tag
        right now. For older relevance-ranked results with date and media-type
        filters use instagram.search_hashtag; for the chronological feed use
        instagram.hashtag_recent_posts.

        Example:
            res = client.instagram.hashtag_top_posts(hashtag="skincare")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.hashtag_top_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramHashtagTopPostsData)

    def iter_hashtag_top_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHashtagTopPostsInput],
    ) -> AsyncPaginator[InstagramHashtagTopPostsPost, InstagramHashtagTopPostsData]:
        """Iterate Instagram Hashtag Top Posts results, following pagination cursors.

        Yields validated `InstagramHashtagTopPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.hashtag_top_posts",
            dict(input),
            "posts",
            item_model=InstagramHashtagTopPostsPost,
            data_model=InstagramHashtagTopPostsData,
            bare=False,
            options=options,
        )

    async def highlight_detail(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramHighlightDetailInput],
    ) -> RunResult[InstagramHighlightDetailData]:
        """Instagram Highlight Detail

        Fetch the details and media items of a single Instagram story highlight by
        id or highlight URL.

        Example:
            res = client.instagram.highlight_detail(id="18201653992314974")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.highlight_detail", dict(input), options
        )
        return parse_run_result(raw, InstagramHighlightDetailData)

    async def location_details(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramLocationDetailsInput],
    ) -> RunResult[InstagramLocationDetailsData]:
        """Instagram Location Details

        Look up one Instagram location by id: its name, category, coordinates,
        number of tagged posts and page slug, plus the street address, postal code,
        phone and linked business account when Instagram lists them.

        Example:
            res = client.instagram.location_details(locationId="407473226252797")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.location_details", dict(input), options
        )
        return parse_run_result(raw, InstagramLocationDetailsData)

    async def location_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramLocationPostsInput],
    ) -> RunResult[InstagramLocationPostsData]:
        """Instagram Location Posts

        List public Instagram posts tagged at a location, ranked or most recent,
        with cursor pagination.

        Example:
            res = client.instagram.location_posts(locationId="103912118089363", sort="recent")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.location_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramLocationPostsData)

    def iter_location_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramLocationPostsInput],
    ) -> AsyncPaginator[InstagramLocationPostsPost, InstagramLocationPostsData]:
        """Iterate Instagram Location Posts results, following pagination cursors.

        Yields validated `InstagramLocationPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.location_posts",
            dict(input),
            "posts",
            item_model=InstagramLocationPostsPost,
            data_model=InstagramLocationPostsData,
            bare=False,
            options=options,
        )

    async def media_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramMediaTranscriptInput],
    ) -> RunResult[InstagramMediaTranscriptData]:
        """Instagram Media Transcript

        Get the spoken-audio transcript text for an Instagram post or reel by URL,
        for videos of up to two minutes. For longer videos, use
        instagram.reel_transcript.

        Example:
            res = client.instagram.media_transcript(url="https://www.instagram.com/reel/DHsD6HGqJhp/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.media_transcript", dict(input), options
        )
        return parse_run_result(raw, InstagramMediaTranscriptData)

    async def post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostInput],
    ) -> RunResult[InstagramPostData]:
        """Instagram Post

        Fetch a single Instagram post or reel by URL (media URLs, like count, owner,
        type) as normalized JSON. Turn on hostVideo to also get the post's video on
        a hosted MP4 link that plays without an Instagram session, charged as an
        extra on top of the price. If you want the spoken words as well,
        instagram.reel_transcript transcribes the same reel.

        Example:
            res = client.instagram.post(url="https://www.instagram.com/reel/DWzrfE2kaY8/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.post", dict(input), options
        )
        return parse_run_result(raw, InstagramPostData)

    async def post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostCommentsInput],
    ) -> RunResult[InstagramPostCommentsData]:
        """Instagram Post Comments

        Get Instagram comments: list the comments on an Instagram post or reel by
        URL, with text, author, and likes.

        Example:
            res = client.instagram.post_comments(url="https://www.instagram.com/reel/DWzrfE2kaY8/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.post_comments", dict(input), options
        )
        return parse_run_result(raw, InstagramPostCommentsData)

    def iter_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostCommentsInput],
    ) -> AsyncPaginator[InstagramPostCommentsComment, InstagramPostCommentsData]:
        """Iterate Instagram Post Comments results, following pagination cursors.

        Yields validated `InstagramPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.post_comments",
            dict(input),
            "comments",
            item_model=InstagramPostCommentsComment,
            data_model=InstagramPostCommentsData,
            bare=False,
            options=options,
        )

    async def post_likers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramPostLikersInput],
    ) -> RunResult[InstagramPostLikersData]:
        """Instagram Post Likers

        List the accounts that liked a public Instagram post, one page of likers per
        call, with each liker's handle, display name, verified flag and avatar.

        Example:
            res = client.instagram.post_likers(url="https://www.instagram.com/reel/DWzrfE2kaY8/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.post_likers", dict(input), options
        )
        return parse_run_result(raw, InstagramPostLikersData)

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramProfileInput],
    ) -> RunResult[InstagramProfileData]:
        """Instagram Profile

        Get an Instagram profile and user info by username: followers, following,
        post count, bio, links, and verified status for any public account.

        Example:
            res = client.instagram.profile(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.profile", dict(input), options
        )
        return parse_run_result(raw, InstagramProfileData)

    async def profile_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramProfileContactInput],
    ) -> RunResult[InstagramProfileContactData]:
        """Instagram Profile Contact Info

        Look up the contact email and phone number an Instagram creator or business
        publishes on its profile, including the address behind the profile's Email
        button that public profile lookups do not return.

        Example:
            res = client.instagram.profile_contact(handle="eminenceorganics")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.profile_contact", dict(input), options
        )
        return parse_run_result(raw, InstagramProfileContactData)

    async def reel_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramReelTranscriptInput],
    ) -> RunResult[InstagramReelTranscriptData]:
        """Instagram Reel Transcript

        Transcribe any public Instagram reel or video post: the full speech
        transcript, speaker labels, and word-level timestamps, from a reel, /p/, or
        /tv/ URL or an Instagram CDN media URL you already hold. A video post is
        transcribed exactly like a reel. A photo post comes back found with its
        record and an empty transcript, charged the request price only.
        Transcription runs on MAI-Transcribe, chosen for its accuracy and its
        speaker labels. Turn on hostVideo to also get the MP4 on a hosted link that
        plays without an Instagram session. If you only want the text,
        instagram.media_transcript is the cheaper transcript-only option; if you
        only want the file, instagram.post is where you go.

        Example:
            res = client.instagram.reel_transcript(hostVideo=True, url="https://www.instagram.com/reel/CfY6jCIgH-P/", wordTimestamps=False)
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.reel_transcript", dict(input), options
        )
        return parse_run_result(raw, InstagramReelTranscriptData)

    async def reels_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramReelsSearchInput],
    ) -> RunResult[InstagramReelsSearchData]:
        """Instagram Reels Search

        Search Instagram Reels by keyword: matching reels with view, like, and
        comment counts, caption, creator, and duration, ranked by relevance. To
        narrow by recency, use instagram.web_reels_search.

        Example:
            res = client.instagram.reels_search(query="travel")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.reels_search", dict(input), options
        )
        return parse_run_result(raw, InstagramReelsSearchData)

    def iter_reels_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramReelsSearchInput],
    ) -> AsyncPaginator[InstagramReelsSearchReel, InstagramReelsSearchData]:
        """Iterate Instagram Reels Search results, following pagination cursors.

        Yields validated `InstagramReelsSearchReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.reels_search",
            dict(input),
            "reels",
            item_model=InstagramReelsSearchReel,
            data_model=InstagramReelsSearchData,
            bare=False,
            options=options,
        )

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchInput],
    ) -> RunResult[InstagramSearchData]:
        """Instagram Search

        Search Instagram for user profiles by keyword and get matching accounts with
        handles, names, and links.

        Example:
            res = client.instagram.search(query="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchData)

    async def search_audio(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchAudioInput],
    ) -> RunResult[InstagramSearchAudioData]:
        """Instagram Audio Search

        Search Instagram's audio library by keyword and get licensed tracks and
        creators' original sounds, each with an audio id you can pass to
        instagram.audio_reels, its title, artist, and length.

        Example:
            res = client.instagram.search_audio(query="despacito")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_audio", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchAudioData)

    async def search_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchFollowersInput],
    ) -> RunResult[InstagramSearchFollowersData]:
        """Instagram Search Followers

        Search the followers of a public Instagram account by name or username,
        using Instagram's own follower search. On smaller accounts it searches the
        whole follower list and returns close matches ranked by Instagram. On large
        accounts Instagram does not support searching followers, so the result is
        the account's most recent followers instead, whatever the query. Returns
        usernames, names, and profile details.

        Example:
            res = client.instagram.search_followers(query="museum", username="nysmuseums")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_followers", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchFollowersData)

    async def search_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchFollowingInput],
    ) -> RunResult[InstagramSearchFollowingData]:
        """Instagram Search Following

        Search the accounts a public Instagram user follows by name or username.
        Matching is Instagram's own loose search, so results are close matches
        ranked by Instagram and some may not contain your exact word. Returns
        usernames, names, and profile details.

        Example:
            res = client.instagram.search_following(query="skin", username="moogooskincare")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_following", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchFollowingData)

    async def search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchHashtagInput],
    ) -> RunResult[InstagramSearchHashtagData]:
        """Instagram Hashtag Search

        Search posts under an Instagram hashtag through a web search index rather
        than Instagram's own hashtag feed. That is what lets it filter by date and
        media type and return reels whose like counts have settled, and it is also
        why results skew older (median around three months) and stop at roughly 110
        per hashtag. For Instagram's own live ranking of a tag use
        instagram.hashtag_top_posts, and for the chronological feed use
        instagram.hashtag_recent_posts.

        Example:
            res = client.instagram.search_hashtag(datePosted="last-month", hashtag="skincare", mediaType="reel")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_hashtag", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchHashtagData)

    def iter_search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchHashtagInput],
    ) -> AsyncPaginator[InstagramSearchHashtagPost, InstagramSearchHashtagData]:
        """Iterate Instagram Hashtag Search results, following pagination cursors.

        Yields validated `InstagramSearchHashtagPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.search_hashtag",
            dict(input),
            "posts",
            item_model=InstagramSearchHashtagPost,
            data_model=InstagramSearchHashtagData,
            bare=False,
            options=options,
        )

    async def search_locations(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchLocationsInput],
    ) -> RunResult[InstagramSearchLocationsData]:
        """Instagram Location Search

        Search Instagram locations by keyword and return each place's id, name,
        address and coordinates.

        Example:
            res = client.instagram.search_locations(query="Eiffel Tower")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_locations", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchLocationsData)

    async def search_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesInput],
    ) -> RunResult[InstagramSearchProfilesData]:
        """Instagram Profile Search

        Search public Instagram profiles by a bio or caption keyword through a web
        search index rather than Instagram's own user search. Results are the
        profiles that index has found for the keyword, so coverage skews to accounts
        it has indexed. For Instagram's own user search use instagram.search.

        Example:
            res = client.instagram.search_profiles(query="coffee roaster")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_profiles", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchProfilesData)

    def iter_search_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesInput],
    ) -> AsyncPaginator[InstagramSearchProfilesProfile, InstagramSearchProfilesData]:
        """Iterate Instagram Profile Search results, following pagination cursors.

        Yields validated `InstagramSearchProfilesProfile` items from the `profiles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.search_profiles",
            dict(input),
            "profiles",
            item_model=InstagramSearchProfilesProfile,
            data_model=InstagramSearchProfilesData,
            bare=False,
            options=options,
        )

    async def search_profiles_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesContactInput],
    ) -> RunResult[InstagramSearchProfilesContactData]:
        """Instagram Profile Search with Contact

        Search public Instagram profiles by a word in their username or display name
        and get each account's country, the month it joined, and the public email
        and phone number it lists. Charged per profile that comes back with those
        details.

        Example:
            res = client.instagram.search_profiles_contact(query="skincare")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.search_profiles_contact", dict(input), options
        )
        return parse_run_result(raw, InstagramSearchProfilesContactData)

    def iter_search_profiles_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSearchProfilesContactInput],
    ) -> AsyncPaginator[
        InstagramSearchProfilesContactProfile, InstagramSearchProfilesContactData
    ]:
        """Iterate Instagram Profile Search with Contact results, following pagination cursors.

        Yields validated `InstagramSearchProfilesContactProfile` items from the `profiles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.search_profiles_contact",
            dict(input),
            "profiles",
            item_model=InstagramSearchProfilesContactProfile,
            data_model=InstagramSearchProfilesContactData,
            bare=False,
            options=options,
        )

    async def shop_about(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramShopAboutInput],
    ) -> RunResult[InstagramShopAboutData]:
        """Instagram Shop About

        Get what an Instagram shop's About page shows for a handle: the shop's
        business name, address, email, phone, website and privacy policy link, and
        its logo.

        Example:
            res = client.instagram.shop_about(handle="nike")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.shop_about", dict(input), options
        )
        return parse_run_result(raw, InstagramShopAboutData)

    async def similar_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSimilarProfilesInput],
    ) -> RunResult[InstagramSimilarProfilesData]:
        """Instagram Similar Profiles

        List the related profiles Instagram's website shows for a public profile,
        with each account's handle, display name, verified flag and avatar. This is
        Instagram's shorter web list: it often holds only a few accounts and can be
        empty even for a large profile. For the full list of accounts Instagram
        suggests as similar, use instagram.suggested_profiles.

        Example:
            res = client.instagram.similar_profiles(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.similar_profiles", dict(input), options
        )
        return parse_run_result(raw, InstagramSimilarProfilesData)

    async def stories_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramStoriesFullInput],
    ) -> RunResult[InstagramStoriesFullData]:
        """Instagram Stories (full)

        Fetch a public Instagram account's currently live stories with media, type,
        dimensions, posting time, and 24-hour expiry by username.

        Example:
            res = client.instagram.stories_full(username="nba")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.stories_full", dict(input), options
        )
        return parse_run_result(raw, InstagramStoriesFullData)

    async def stories_thin(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramStoriesThinInput],
    ) -> RunResult[InstagramStoriesThinData]:
        """Instagram Stories (basic)

        Fetch a public Instagram account's currently live stories - media URL,
        owner, and posting time - by username. Lightweight projection; for media
        type, dimensions, and the 24h expiry time use instagram.stories_full.

        Example:
            res = client.instagram.stories_thin(username="nba")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.stories_thin", dict(input), options
        )
        return parse_run_result(raw, InstagramStoriesThinData)

    async def story(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramStoryInput],
    ) -> RunResult[InstagramStoryData]:
        """Instagram Story

        Fetch one live Instagram story by its link or id, with its image or video,
        posting time, author, and the accounts, links and stickers placed on it.

        Example:
            res = client.instagram.story(url="https://www.instagram.com/stories/nasa/4029751009399397766/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.story", dict(input), options
        )
        return parse_run_result(raw, InstagramStoryData)

    async def suggested_profiles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramSuggestedProfilesInput],
    ) -> RunResult[InstagramSuggestedProfilesData]:
        """Instagram Suggested Profiles

        List the full set of accounts Instagram suggests as similar to a public
        profile, the list its app shows, with each account's handle, display name,
        verified flag, private flag and avatar. For the shorter related-profiles
        list Instagram's website shows, at a lower price, use
        instagram.similar_profiles.

        Example:
            res = client.instagram.suggested_profiles(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.suggested_profiles", dict(input), options
        )
        return parse_run_result(raw, InstagramSuggestedProfilesData)

    async def tagged_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramTaggedPostsInput],
    ) -> RunResult[InstagramTaggedPostsData]:
        """Instagram Tagged Posts

        List the posts an Instagram user is tagged in, with cursor pagination
        (author, caption, likes, comments).

        Example:
            res = client.instagram.tagged_posts(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.tagged_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramTaggedPostsData)

    def iter_tagged_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramTaggedPostsInput],
    ) -> AsyncPaginator[InstagramTaggedPostsPost, InstagramTaggedPostsData]:
        """Iterate Instagram Tagged Posts results, following pagination cursors.

        Yields validated `InstagramTaggedPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.tagged_posts",
            dict(input),
            "posts",
            item_model=InstagramTaggedPostsPost,
            data_model=InstagramTaggedPostsData,
            bare=False,
            options=options,
        )

    async def trending_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramTrendingReelsInput],
    ) -> RunResult[InstagramTrendingReelsData]:
        """Instagram Trending Reels

        List currently trending Instagram reels. Instagram does not return play
        counts on this feed.

        Example:
            res = client.instagram.trending_reels()
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.trending_reels", dict(input), options
        )
        return parse_run_result(raw, InstagramTrendingReelsData)

    async def user_highlights(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserHighlightsInput],
    ) -> RunResult[InstagramUserHighlightsData]:
        """Instagram User Highlights

        List an Instagram account's story highlight reels by handle.

        Example:
            res = client.instagram.user_highlights(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_highlights", dict(input), options
        )
        return parse_run_result(raw, InstagramUserHighlightsData)

    async def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserPostsInput],
    ) -> RunResult[InstagramUserPostsData]:
        """Instagram User Posts

        Get an Instagram user's posts by username: recent posts and reels with
        captions, like counts, and comment counts.

        Example:
            res = client.instagram.user_posts(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_posts", dict(input), options
        )
        return parse_run_result(raw, InstagramUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserPostsInput],
    ) -> AsyncPaginator[InstagramUserPostsPost, InstagramUserPostsData]:
        """Iterate Instagram User Posts results, following pagination cursors.

        Yields validated `InstagramUserPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.user_posts",
            dict(input),
            "posts",
            item_model=InstagramUserPostsPost,
            data_model=InstagramUserPostsData,
            bare=False,
            options=options,
        )

    async def user_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsInput],
    ) -> RunResult[InstagramUserReelsData]:
        """Instagram User Reels

        List an Instagram account's reels by handle with cursor pagination (caption,
        plays, likes, comments).

        Example:
            res = client.instagram.user_reels(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_reels", dict(input), options
        )
        return parse_run_result(raw, InstagramUserReelsData)

    def iter_user_reels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsInput],
    ) -> AsyncPaginator[InstagramUserReelsReel, InstagramUserReelsData]:
        """Iterate Instagram User Reels results, following pagination cursors.

        Yields validated `InstagramUserReelsReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.user_reels",
            dict(input),
            "reels",
            item_model=InstagramUserReelsReel,
            data_model=InstagramUserReelsData,
            bare=False,
            options=options,
        )

    async def user_reels_logged_in(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsLoggedInInput],
    ) -> RunResult[InstagramUserReelsLoggedInData]:
        """Instagram User Reels (Logged In)

        List an Instagram account's reels by handle as a logged-in Instagram viewer
        sees them, with cursor pagination: everything instagram.user_reels returns
        plus saves, reposts, the caption-track URL and, for reels cross-posted to
        Facebook, the Facebook views, likes and comments. Views, likes and comments
        are Instagram-only; the Facebook figures are reported separately.

        Example:
            res = client.instagram.user_reels_logged_in(handle="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_reels_logged_in", dict(input), options
        )
        return parse_run_result(raw, InstagramUserReelsLoggedInData)

    def iter_user_reels_logged_in(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserReelsLoggedInInput],
    ) -> AsyncPaginator[InstagramUserReelsLoggedInReel, InstagramUserReelsLoggedInData]:
        """Iterate Instagram User Reels (Logged In) results, following pagination cursors.

        Yields validated `InstagramUserReelsLoggedInReel` items from the `reels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.user_reels_logged_in",
            dict(input),
            "reels",
            item_model=InstagramUserReelsLoggedInReel,
            data_model=InstagramUserReelsLoggedInData,
            bare=False,
            options=options,
        )

    async def user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserRepostsInput],
    ) -> RunResult[InstagramUserRepostsData]:
        """Instagram User Reposts

        List the posts a public Instagram account has reposted to its feed, with
        cursor pagination.

        Example:
            res = client.instagram.user_reposts(userId="787132")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.user_reposts", dict(input), options
        )
        return parse_run_result(raw, InstagramUserRepostsData)

    def iter_user_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramUserRepostsInput],
    ) -> AsyncPaginator[InstagramUserRepostsPost, InstagramUserRepostsData]:
        """Iterate Instagram User Reposts results, following pagination cursors.

        Yields validated `InstagramUserRepostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "instagram.user_reposts",
            dict(input),
            "posts",
            item_model=InstagramUserRepostsPost,
            data_model=InstagramUserRepostsData,
            bare=False,
            options=options,
        )

    async def web_reels_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[InstagramWebReelsSearchInput],
    ) -> RunResult[InstagramWebReelsSearchData]:
        """Instagram Reels Web Search

        Search Instagram Reels by keyword, optionally narrowed by recency: matching
        reels with like and comment counts, caption, creator, and duration. No view
        counts; for those, use instagram.reels_search.

        Example:
            res = client.instagram.web_reels_search(query="travel")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "instagram.web_reels_search", dict(input), options
        )
        return parse_run_result(raw, InstagramWebReelsSearchData)
