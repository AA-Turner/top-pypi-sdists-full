# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the douyin platform."""

from __future__ import annotations

from typing import Any, Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class DouyinAudienceDemographicsInput(TypedDict, total=False):
    """Input for Douyin Audience Demographics."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    secUserId: Required[str]
    """Douyin sec_user_id of the creator. Only creators registered on Douyin's creator marketplace have demographics; any other account returns found false."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class DouyinCommentRepliesInput(TypedDict, total=False):
    """Input for Douyin Comment Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    commentId: Required[str]
    """Id of the comment whose replies to list: a comment's id from douyin.video_comments."""
    cursor: NotRequired[Any]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page. A raw integer cursor is still accepted."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["authorImage"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `authorImage`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    videoId: Required[str]
    """Douyin aweme_id of the video the comment is on."""


class DouyinHashtagVideosInput(TypedDict, total=False):
    """Input for Douyin Hashtag Videos."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[Any]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page. A raw integer cursor is still accepted."""
    hashtagId: Required[str]
    """Numeric Douyin hashtag id, the number in a douyin.com/hashtag/<id> link (1562727459956738 is #猫咪). A hashtag name is not accepted."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["relevance", "most-liked", "newest"]]
    """Video order: relevance (Douyin's comprehensive ranking), most-liked, newest. Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class DouyinProfileInput(TypedDict, total=False):
    """Input for Douyin Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["shortId"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `shortId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    secUserId: Required[str]
    """Douyin sec_user_id for the public account."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class DouyinSearchUsersInput(TypedDict, total=False):
    """Input for Douyin User Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[Any]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page. A raw integer cursor is still accepted."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to search Douyin accounts for."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class DouyinSearchVideosInput(TypedDict, total=False):
    """Input for Douyin Video Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    backtrace: NotRequired[str]
    """Backtrace token returned by the previous page."""
    cursor: NotRequired[Any]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page. A raw integer cursor is still accepted."""
    duration: NotRequired[Literal["0", "0-1", "1-5", "5-10000"]]
    """Duration filter in minutes: any, under 1, 1 to 5, or over 5. Default: 0."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    publishedWithin: NotRequired[Any]
    """Publication window in days. Use the canonical JSON integer 0 for any time, 1 for one day, 7 for seven days, or 180 for 180 days; legacy numeric strings remain accepted."""
    query: Required[str]
    """Keyword to search for."""
    searchId: NotRequired[str]
    """Search ID returned by the previous page."""
    sort: NotRequired[Literal["relevance", "most-liked", "date-posted"]]
    """Sort order: relevance (Douyin's comprehensive ranking), most-liked, date-posted. Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class DouyinTrendingVideosInput(TypedDict, total=False):
    """Input for Douyin Trending Videos."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    chart: NotRequired[
        Literal[
            "overall",
            "low-follower-hits",
            "high-completion-rate",
            "high-follower-growth",
            "high-like-rate",
        ]
    ]
    """Which chart to read: overall (Douyin's overall hot video chart), low-follower-hits (breakout videos from accounts with few followers), high-completion-rate (videos most often watched to the end), high-follower-growth (videos that brought their author the most new followers for their views), high-like-rate (videos with the highest likes per view). Default: overall."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    keyword: NotRequired[str]
    """Optional keyword that filters the chart to videos matching it. Omit for the whole chart."""
    limit: NotRequired[int]
    """Requested page size, up to 200. A page often holds fewer videos than requested; page through with page, not by counting videos. Range: 1 to 200. Default: 10."""
    page: NotRequired[int]
    """1-based page number of the chart. Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    window: NotRequired[Literal["1h", "24h", "3d", "7d"]]
    """Time window the chart ranks over: 1h (last hour), 24h (last day), 3d (last 3 days) or 7d (last 7 days). Default: 24h."""


class DouyinUserPostsInput(TypedDict, total=False):
    """Input for Douyin User Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[Any]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page. A raw integer cursor is still accepted."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Requested page size. Values up to 20 are recommended. Default: 20."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorImage",
                "authorUniqueId",
                "authorVerified",
                "durationMs",
                "height",
                "isPinned",
                "region",
                "width",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isPinned`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    secUserId: Required[str]
    """Douyin sec_user_id for the public account."""
    sort: NotRequired[Literal["newest", "most-popular"]]
    """Post order: newest, most-popular. Default: newest."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class DouyinVideoInput(TypedDict, total=False):
    """Input for Douyin Video."""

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
    """Public Douyin video share URL."""


class DouyinVideoCommentsInput(TypedDict, total=False):
    """Input for Douyin Video Comments."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[Any]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page. A raw integer cursor is still accepted."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["authorImage"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `authorImage`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    videoId: Required[str]
    """Douyin aweme_id for the video."""


class DouyinAudienceDemographicsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    age: list[DouyinAudienceDemographicsAge] = Field(
        description="Followers by age band: key is 18-23, 24-30, 31-40, 41-50 or 50+. count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity."
    )
    audience_groups: list[DouyinAudienceDemographicsAudienceGroup] = Field(
        alias="audienceGroups",
        description="Followers by Douyin's eight consumer audience groups, keyed in Chinese: Z世代 (Gen Z), 小镇青年 (small-town youth), 新锐白领 (young white-collar), 都市蓝领 (urban blue-collar), 资深中产 (established middle class), 精致妈妈 (affluent mothers), 都市银发 (urban seniors), 小镇中老年 (small-town middle-aged and seniors). count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity.",
    )
    cities: list[DouyinAudienceDemographicsCitie] = Field(
        description="Followers in the top cities, keyed by the city's Chinese name (广州 is Guangzhou). count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity."
    )
    city_tiers: list[DouyinAudienceDemographicsCityTier] = Field(
        alias="cityTiers",
        description="Followers by Chinese city tier, keyed in Chinese: 一线 (tier 1), 二线 (tier 2), 三线 (tier 3), 四线 (tier 4), 五线 (tier 5). count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity.",
    )
    device_brands: list[DouyinAudienceDemographicsDeviceBrand] = Field(
        alias="deviceBrands",
        description="Followers by phone brand, keyed as Douyin names it, partly in Chinese: iPhone, 华为 (Huawei), 小米 (Xiaomi), 红米 (Redmi), 荣耀 (Honor), oppo, vivo, 其他 (other). count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity.",
    )
    gender: list[DouyinAudienceDemographicsGender] = Field(
        description="Followers by gender: key is female or male. count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity."
    )
    interests: list[DouyinAudienceDemographicsInterest] = Field(
        description="Followers by content interest, keyed by Douyin's Chinese interest name (随拍 is casual vlogs, 舞蹈 dance, 颜值 looks, 动物 animals, 游戏 gaming). count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity."
    )
    provinces: list[DouyinAudienceDemographicsProvince] = Field(
        description="Followers by Chinese province or region, keyed by its Chinese name (广东 is Guangdong). count is the number of followers in that group; divide by the dimension's total for a share. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsAge(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsAudienceGroup(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsCitie(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsCityTier(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsDeviceBrand(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsGender(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsInterest(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinAudienceDemographicsProvince(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int = Field(
        description="Followers in this group. Populated whenever the provider has data for the entity."
    )
    key: str = Field(
        description="Group name as Douyin reports it. Populated whenever the provider has data for the entity."
    )


class DouyinCommentRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[DouyinCommentRepliesComment] = Field(
        description="Normalized replies to the comment. Populated whenever the provider has data for the entity."
    )
    has_more: bool = Field(
        alias="hasMore", description="Whether another page is available."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of replies, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    total: int = Field(description="Total reply count Douyin reports for the comment.")


class DouyinCommentRepliesComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author profile image URL, or null when the serving source does not return one.",
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_sec_user_id: str | None = Field(
        default=None,
        alias="authorSecUserId",
        description="Author sec_user_id. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_unique_id: str | None = Field(
        default=None, alias="authorUniqueId", description="Author public handle."
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Author user identifier. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Reply comment identifier. Populated whenever the provider has data for the entity."
    )
    ip_label: str | None = Field(
        default=None,
        alias="ipLabel",
        description="Approximate location label shown by Douyin.",
    )
    likes: int | None = Field(default=None, description="Reply like count.")
    text: str | None = Field(
        default=None,
        description="Reply text. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    video_id: str = Field(
        alias="videoId",
        description="Commented video identifier. Populated whenever the provider has data for the entity.",
    )


class DouyinHashtagVideosData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool = Field(
        alias="hasMore", description="Whether another page is available."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    videos: list[DouyinHashtagVideosVideo] = Field(
        description="Normalized Douyin videos under the hashtag. Populated whenever the provider has data for the entity."
    )


class DouyinHashtagVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None, alias="authorImage", description="Author's avatar image URL."
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_sec_user_id: str | None = Field(
        default=None,
        alias="authorSecUserId",
        description="Author sec_user_id. Pass it to douyin.profile or douyin.user_posts as secUserId. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_unique_id: str | None = Field(
        default=None,
        alias="authorUniqueId",
        description="Author's Douyin handle (unique id).",
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Author user identifier. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the author's account is verified.",
    )
    caption: str | None = Field(
        default=None,
        description="Video caption. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comments: int | None = Field(default=None, description="Comment count.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    duration_ms: int | None = Field(
        default=None, alias="durationMs", description="Media duration in milliseconds."
    )
    height: int | None = Field(default=None, description="Pixel height of the media.")
    id: str = Field(
        description="Video identifier (aweme_id). Pass it as videoId to douyin.video_comments or douyin.comment_replies. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Cover image URL.")
    likes: int | None = Field(default=None, description="Like count.")
    region: str | None = Field(
        default=None, description="Two-letter region code the video was published from."
    )
    saves: int | None = Field(default=None, description="Save count.")
    shares: int | None = Field(default=None, description="Share count.")
    url: str | None = Field(
        default=None,
        description="Canonical video share URL. Pass it as url to douyin.video for the full video record. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video URL; for an image post, its soundtrack. Signed and short-lived, so the query string is load-bearing and kept intact.",
    )
    width: int | None = Field(default=None, description="Pixel width of the media.")


class DouyinProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bio: str | None = Field(default=None, description="Profile biography.")
    followers: int | None = Field(default=None, description="Follower count.")
    following: int | None = Field(default=None, description="Following count.")
    image: str | None = Field(
        default=None,
        description="Profile image URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    likes: int | None = Field(default=None, description="Total likes received.")
    nickname: str | None = Field(
        default=None,
        description="Display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    posts: int | None = Field(default=None, description="Published post count.")
    sec_user_id: str = Field(
        alias="secUserId",
        description="Douyin sec_user_id. Populated whenever the provider has data for the entity.",
    )
    short_id: str | None = Field(
        default=None, alias="shortId", description="Legacy numeric short ID."
    )
    unique_id: str | None = Field(
        default=None,
        alias="uniqueId",
        description="Public Douyin handle when configured. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    user_id: str = Field(
        alias="userId",
        description="Douyin user identifier. Populated whenever the provider has data for the entity.",
    )


class DouyinSearchUsersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool = Field(
        alias="hasMore", description="Whether another page is available."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of users, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    users: list[DouyinSearchUsersUser] = Field(
        description="Matching Douyin accounts. Populated whenever the provider has data for the entity."
    )


class DouyinSearchUsersUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    followers: int | None = Field(
        default=None,
        description="Follower count. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    image: str | None = Field(default=None, description="Avatar image URL.")
    likes: int | None = Field(
        default=None, description="Total likes the account has received."
    )
    nickname: str | None = Field(
        default=None,
        description="Account display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    posts: int | None = Field(
        default=None, description="Number of posts the account has published."
    )
    sec_user_id: str = Field(
        alias="secUserId",
        description="Account sec_user_id. Pass it to douyin.profile, douyin.user_posts or douyin.audience_demographics as secUserId. Populated whenever the provider has data for the entity.",
    )


class DouyinSearchVideosData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    backtrace: str = Field(description="Backtrace token required for the next page.")
    has_more: bool = Field(
        alias="hasMore", description="Whether another page is available."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    search_id: str = Field(
        alias="searchId", description="Search ID required for the next page."
    )
    videos: list[DouyinSearchVideosVideo] = Field(
        description="Normalized matching videos. Populated whenever the provider has data for the entity."
    )


class DouyinSearchVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None, alias="authorImage", description="Author's avatar image URL."
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_unique_id: str | None = Field(
        default=None,
        alias="authorUniqueId",
        description="Author's Douyin handle (unique id).",
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Author user identifier. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the author's account is verified.",
    )
    caption: str | None = Field(
        default=None,
        description="Video caption. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comments: int | None = Field(default=None, description="Comment count.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    duration_ms: int | None = Field(
        default=None, alias="durationMs", description="Video duration in milliseconds."
    )
    height: int | None = Field(default=None, description="Pixel height of the video.")
    id: str = Field(
        description="Video identifier. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Cover image URL.")
    likes: int | None = Field(default=None, description="Like count.")
    region: str | None = Field(
        default=None, description="Two-letter region code the video was published from."
    )
    saves: int | None = Field(default=None, description="Save count.")
    shares: int | None = Field(default=None, description="Share count.")
    url: str | None = Field(
        default=None,
        description="Canonical video URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video URL. The query string carries required access parameters, so keep it intact.",
    )
    views: int | None = Field(
        default=None,
        description="Play count. Absent when the source does not report it, which means unknown rather than 0.",
    )
    width: int | None = Field(default=None, description="Pixel width of the video.")


class DouyinTrendingVideosData(BaseModel):
    total: int = Field(
        description="Number of videos on the whole chart for this window, chart and keyword."
    )
    videos: list[DouyinTrendingVideosVideo] = Field(
        description="Videos on this page of the chart, in chart order (rank 1 first). Populated whenever the provider has data for the entity."
    )


class DouyinTrendingVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_followers: int | None = Field(
        default=None, alias="authorFollowers", description="Author's follower count."
    )
    author_image: str | None = Field(
        default=None, alias="authorImage", description="Author's avatar image URL."
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    caption: str | None = Field(
        default=None,
        description="Video caption. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    duration_ms: int | None = Field(
        default=None,
        alias="durationMs",
        description="Video duration in milliseconds; 0 for an image post.",
    )
    follow_rate: float | None = Field(
        default=None,
        alias="followRate",
        description="New followers per view, as a fraction.",
    )
    follows_gained: int | None = Field(
        default=None,
        alias="followsGained",
        description="New followers the video brought its author.",
    )
    id: str = Field(
        description="Video identifier (aweme_id). Pass it as videoId to douyin.video_comments or douyin.comment_replies. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Cover image URL. Signed and short-lived, so the query string is load-bearing and kept intact.",
    )
    like_rate: float | None = Field(
        default=None,
        alias="likeRate",
        description="Likes per view, as a fraction (0.077 means 7.7%).",
    )
    likes: int | None = Field(
        default=None,
        description="Like count. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    score: int | None = Field(
        default=None,
        description="Douyin's heat score for the video. The chart is not sorted by it; the order of the videos array is the chart order.",
    )
    url: str = Field(
        description="Douyin web page of the video. Pass it as url to douyin.video for the full video record. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Play count. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class DouyinUserPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool = Field(
        alias="hasMore", description="Whether another page is available."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[DouyinUserPostsPost] = Field(
        description="Normalized Douyin posts. Populated whenever the provider has data for the entity."
    )


class DouyinUserPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author's avatar image URL. Null when the serving source does not report it.",
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_sec_user_id: str | None = Field(
        default=None,
        alias="authorSecUserId",
        description="Author sec_user_id. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_unique_id: str | None = Field(
        default=None,
        alias="authorUniqueId",
        description="Author's Douyin handle (unique id). Null when the serving source does not report it.",
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Author user identifier. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the author's account is verified. Null when the serving source does not report it.",
    )
    caption: str | None = Field(
        default=None,
        description="Post caption. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comments: int | None = Field(default=None, description="Comment count.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    duration_ms: int | None = Field(
        default=None,
        alias="durationMs",
        description="Media duration in milliseconds. One source knows it only to the whole second.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the media. Null when the serving source does not report it.",
    )
    id: str = Field(
        description="Post identifier. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Cover image URL.")
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether the account has pinned this video to its profile; pinned videos can appear before newer ones. Null when the serving source does not report it.",
    )
    likes: int | None = Field(default=None, description="Like count.")
    region: str | None = Field(
        default=None,
        description="Two-letter region code the post was published from. Null when the serving source does not report it.",
    )
    saves: int | None = Field(default=None, description="Save count.")
    shares: int | None = Field(default=None, description="Share count.")
    url: str | None = Field(
        default=None,
        description="Canonical post URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    views: int | None = Field(
        default=None,
        description="Play count. Absent when the source does not report it, which means unknown rather than 0.",
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the media. Null when the serving source does not report it.",
    )


class DouyinVideoData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None, alias="authorImage", description="Author's avatar image URL."
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_sec_user_id: str | None = Field(
        default=None,
        alias="authorSecUserId",
        description="Author sec_user_id. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_unique_id: str | None = Field(
        default=None,
        alias="authorUniqueId",
        description="Author's Douyin handle (unique id).",
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Author user identifier. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the author's account is verified.",
    )
    caption: str | None = Field(
        default=None,
        description="Video caption. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comments: int | None = Field(default=None, description="Comment count.")
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    duration_ms: int | None = Field(
        default=None, alias="durationMs", description="Video duration in milliseconds."
    )
    height: int | None = Field(default=None, description="Pixel height of the video.")
    id: str = Field(
        description="Video identifier. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Video cover image URL.")
    likes: int | None = Field(default=None, description="Like count.")
    region: str | None = Field(
        default=None, description="Two-letter region code the video was published from."
    )
    saves: int | None = Field(default=None, description="Save count.")
    shares: int | None = Field(default=None, description="Share count.")
    url: str | None = Field(
        default=None,
        description="Canonical Douyin video URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video URL. The query string carries required access parameters, so keep it intact.",
    )
    views: int | None = Field(
        default=None,
        description="Play count. Absent when the source does not report it, which means unknown rather than 0.",
    )
    width: int | None = Field(default=None, description="Pixel width of the video.")


class DouyinVideoCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[DouyinVideoCommentsComment] = Field(
        description="Normalized video comments. Populated whenever the provider has data for the entity."
    )
    has_more: bool = Field(
        alias="hasMore", description="Whether another page is available."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of comments, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    total: int = Field(description="Total comment count reported by Douyin.")


class DouyinVideoCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author profile image URL, or null when the serving source does not return one.",
    )
    author_nickname: str | None = Field(
        default=None,
        alias="authorNickname",
        description="Author display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_sec_user_id: str | None = Field(
        default=None,
        alias="authorSecUserId",
        description="Author sec_user_id. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author_unique_id: str | None = Field(
        default=None, alias="authorUniqueId", description="Author public handle."
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Author user identifier. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Comment identifier. Populated whenever the provider has data for the entity."
    )
    ip_label: str | None = Field(
        default=None,
        alias="ipLabel",
        description="Approximate location label shown by Douyin.",
    )
    likes: int | None = Field(default=None, description="Comment like count.")
    reply_count: int | None = Field(
        default=None, alias="replyCount", description="Direct reply count."
    )
    text: str | None = Field(
        default=None,
        description="Comment text. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    video_id: str = Field(
        alias="videoId",
        description="Commented video identifier. Populated whenever the provider has data for the entity.",
    )


class DouyinNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def audience_demographics(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinAudienceDemographicsInput],
    ) -> RunResult[DouyinAudienceDemographicsData]:
        """Douyin Audience Demographics

        Follower demographics of a Douyin creator: gender, age, province, city, city
        tier, phone brand, interests and audience group.

        Example:
            res = client.douyin.audience_demographics(secUserId="MS4wLjABAAAANXSltcLCzDGmdNFI2Q_QixVTr67NiYzjKOIP5s03CAE")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.audience_demographics", dict(input), options
        )
        return parse_run_result(raw, DouyinAudienceDemographicsData)

    def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinCommentRepliesInput],
    ) -> RunResult[DouyinCommentRepliesData]:
        """Douyin Comment Replies

        List public replies to a comment on a Douyin video with author and
        engagement data.

        Example:
            res = client.douyin.comment_replies(commentId="7668997619310969609", videoId="7668732355708451242")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.comment_replies", dict(input), options
        )
        return parse_run_result(raw, DouyinCommentRepliesData)

    def hashtag_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinHashtagVideosInput],
    ) -> RunResult[DouyinHashtagVideosData]:
        """Douyin Hashtag Videos

        List public Douyin videos under a hashtag with engagement data, author
        details and pagination.

        Example:
            res = client.douyin.hashtag_videos(hashtagId="1562727459956738", sort="relevance")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.hashtag_videos", dict(input), options
        )
        return parse_run_result(raw, DouyinHashtagVideosData)

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinProfileInput],
    ) -> RunResult[DouyinProfileData]:
        """Douyin Profile

        Look up a public Douyin profile by sec_user_id and return normalized profile
        statistics.

        Example:
            res = client.douyin.profile(secUserId="MS4wLjABAAAANXSltcLCzDGmdNFI2Q_QixVTr67NiYzjKOIP5s03CAE")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.profile", dict(input), options
        )
        return parse_run_result(raw, DouyinProfileData)

    def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinSearchUsersInput],
    ) -> RunResult[DouyinSearchUsersData]:
        """Douyin User Search

        Search Douyin accounts by keyword and return each account's sec_user_id,
        followers, likes and post count.

        Example:
            res = client.douyin.search_users(query="美食")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.search_users", dict(input), options
        )
        return parse_run_result(raw, DouyinSearchUsersData)

    def search_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinSearchVideosInput],
    ) -> RunResult[DouyinSearchVideosData]:
        """Douyin Video Search

        Search public Douyin videos by keyword with sorting, time, duration, and
        content filters.

        Example:
            res = client.douyin.search_videos(duration="0", publishedWithin=0, query="机器人", sort="relevance")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.search_videos", dict(input), options
        )
        return parse_run_result(raw, DouyinSearchVideosData)

    def trending_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinTrendingVideosInput],
    ) -> RunResult[DouyinTrendingVideosData]:
        """Douyin Trending Videos

        List Douyin's trending video charts by time window and chart type, with
        views, likes and author reach.

        Example:
            res = client.douyin.trending_videos(chart="overall", limit=10, window="24h")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.trending_videos", dict(input), options
        )
        return parse_run_result(raw, DouyinTrendingVideosData)

    def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinUserPostsInput],
    ) -> RunResult[DouyinUserPostsData]:
        """Douyin User Posts

        List public posts from a Douyin user with normalized engagement data and
        pagination.

        Example:
            res = client.douyin.user_posts(limit=20, secUserId="MS4wLjABAAAANXSltcLCzDGmdNFI2Q_QixVTr67NiYzjKOIP5s03CAE", sort="newest")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.user_posts", dict(input), options
        )
        return parse_run_result(raw, DouyinUserPostsData)

    def video(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinVideoInput],
    ) -> RunResult[DouyinVideoData]:
        """Douyin Video

        Fetch a public Douyin video by share URL with normalized author and
        engagement data.

        Example:
            res = client.douyin.video(url="https://www.douyin.com/video/7643786157655014031")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.video", dict(input), options
        )
        return parse_run_result(raw, DouyinVideoData)

    def video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinVideoCommentsInput],
    ) -> RunResult[DouyinVideoCommentsData]:
        """Douyin Video Comments

        List public comments on a Douyin video with author and engagement data.

        Example:
            res = client.douyin.video_comments(videoId="7448118827402972455")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.video_comments", dict(input), options
        )
        return parse_run_result(raw, DouyinVideoCommentsData)


class AsyncDouyinNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def audience_demographics(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinAudienceDemographicsInput],
    ) -> RunResult[DouyinAudienceDemographicsData]:
        """Douyin Audience Demographics

        Follower demographics of a Douyin creator: gender, age, province, city, city
        tier, phone brand, interests and audience group.

        Example:
            res = client.douyin.audience_demographics(secUserId="MS4wLjABAAAANXSltcLCzDGmdNFI2Q_QixVTr67NiYzjKOIP5s03CAE")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.audience_demographics", dict(input), options
        )
        return parse_run_result(raw, DouyinAudienceDemographicsData)

    async def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinCommentRepliesInput],
    ) -> RunResult[DouyinCommentRepliesData]:
        """Douyin Comment Replies

        List public replies to a comment on a Douyin video with author and
        engagement data.

        Example:
            res = client.douyin.comment_replies(commentId="7668997619310969609", videoId="7668732355708451242")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.comment_replies", dict(input), options
        )
        return parse_run_result(raw, DouyinCommentRepliesData)

    async def hashtag_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinHashtagVideosInput],
    ) -> RunResult[DouyinHashtagVideosData]:
        """Douyin Hashtag Videos

        List public Douyin videos under a hashtag with engagement data, author
        details and pagination.

        Example:
            res = client.douyin.hashtag_videos(hashtagId="1562727459956738", sort="relevance")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.hashtag_videos", dict(input), options
        )
        return parse_run_result(raw, DouyinHashtagVideosData)

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinProfileInput],
    ) -> RunResult[DouyinProfileData]:
        """Douyin Profile

        Look up a public Douyin profile by sec_user_id and return normalized profile
        statistics.

        Example:
            res = client.douyin.profile(secUserId="MS4wLjABAAAANXSltcLCzDGmdNFI2Q_QixVTr67NiYzjKOIP5s03CAE")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.profile", dict(input), options
        )
        return parse_run_result(raw, DouyinProfileData)

    async def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinSearchUsersInput],
    ) -> RunResult[DouyinSearchUsersData]:
        """Douyin User Search

        Search Douyin accounts by keyword and return each account's sec_user_id,
        followers, likes and post count.

        Example:
            res = client.douyin.search_users(query="美食")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.search_users", dict(input), options
        )
        return parse_run_result(raw, DouyinSearchUsersData)

    async def search_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinSearchVideosInput],
    ) -> RunResult[DouyinSearchVideosData]:
        """Douyin Video Search

        Search public Douyin videos by keyword with sorting, time, duration, and
        content filters.

        Example:
            res = client.douyin.search_videos(duration="0", publishedWithin=0, query="机器人", sort="relevance")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.search_videos", dict(input), options
        )
        return parse_run_result(raw, DouyinSearchVideosData)

    async def trending_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinTrendingVideosInput],
    ) -> RunResult[DouyinTrendingVideosData]:
        """Douyin Trending Videos

        List Douyin's trending video charts by time window and chart type, with
        views, likes and author reach.

        Example:
            res = client.douyin.trending_videos(chart="overall", limit=10, window="24h")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.trending_videos", dict(input), options
        )
        return parse_run_result(raw, DouyinTrendingVideosData)

    async def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinUserPostsInput],
    ) -> RunResult[DouyinUserPostsData]:
        """Douyin User Posts

        List public posts from a Douyin user with normalized engagement data and
        pagination.

        Example:
            res = client.douyin.user_posts(limit=20, secUserId="MS4wLjABAAAANXSltcLCzDGmdNFI2Q_QixVTr67NiYzjKOIP5s03CAE", sort="newest")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.user_posts", dict(input), options
        )
        return parse_run_result(raw, DouyinUserPostsData)

    async def video(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinVideoInput],
    ) -> RunResult[DouyinVideoData]:
        """Douyin Video

        Fetch a public Douyin video by share URL with normalized author and
        engagement data.

        Example:
            res = client.douyin.video(url="https://www.douyin.com/video/7643786157655014031")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.video", dict(input), options
        )
        return parse_run_result(raw, DouyinVideoData)

    async def video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[DouyinVideoCommentsInput],
    ) -> RunResult[DouyinVideoCommentsData]:
        """Douyin Video Comments

        List public comments on a Douyin video with author and engagement data.

        Example:
            res = client.douyin.video_comments(videoId="7448118827402972455")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "douyin.video_comments", dict(input), options
        )
        return parse_run_result(raw, DouyinVideoCommentsData)
