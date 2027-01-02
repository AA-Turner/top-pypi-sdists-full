# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the reddit platform."""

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


class RedditAvatarInput(TypedDict, total=False):
    """Input for Reddit Avatar."""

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
    """Reddit username, without the u/ prefix. Example: "spez"."""


class RedditCommentInput(TypedDict, total=False):
    """Input for Reddit Comment."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["parentId"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `parentId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Reddit comment permalink, e.g. "https://www.reddit.com/r/pics/comments/1xwxo1e/comment/19sogasefdc5g/"."""


class RedditCommentRepliesInput(TypedDict, total=False):
    """Input for Reddit Comment Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """nextCursor from a previous response, for the rest of the replies."""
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
    """Reddit comment permalink, e.g. "https://www.reddit.com/r/IAmA/comments/z1c9z/comment/c60qyyu/". The classic form with the post's title slug (/comments/<post>/<slug>/<comment>/) works too."""


class RedditPopularPostsInput(TypedDict, total=False):
    """Input for Reddit Popular Feeds."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    feed: NotRequired[Literal["popular"]]
    """Which Reddit feed: popular (r/popular), the only one served. Default: popular."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["hot", "new", "top", "rising", "controversial"]]
    """Sort order, as on Reddit: hot (the default), new, top, rising or controversial. Default: hot."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[Literal["hour", "day", "week", "month", "year", "all"]]
    """Time window for top and controversial: hour, day, week, month, year or all."""


class RedditPostInput(TypedDict, total=False):
    """Input for Reddit Post."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: NotRequired[str]
    """Reddit post ID, as reddit.search_comments and reddit.search return it in postId or id, with or without the t3_ prefix, e.g. "z1c9z". Use it when you have the ID and no URL. Send url or id."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    subreddit: NotRequired[str]
    """Subreddit the post is in, without r/, e.g. "IAmA". Optional, used only with id."""
    url: NotRequired[str]
    """Reddit post URL on reddit.com, e.g. "https://www.reddit.com/r/IAmA/comments/z1c9z/i_am_barack_obama_president_of_the_united_states/". The /r/<subreddit>/comments/<id>/, /user/<name>/comments/<id>/, /comments/<id>/ and /gallery/<id> forms are accepted. Any other link, such as a share link or a link to another site, is refused as invalid input, with no charge."""


class RedditPostCommentsInput(TypedDict, total=False):
    """Input for Reddit Post Comments."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Cursor from a previous response for more comments."""
    id: NotRequired[str]
    """Reddit post ID, as reddit.search_comments and reddit.search return it in postId or id, with or without the t3_ prefix, e.g. "z1c9z". Use it when you have the ID and no URL. Send url or id."""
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
            Literal["authorAvatar", "authorId", "editedUtc", "media", "post", "type"]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `media`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    subreddit: NotRequired[str]
    """Subreddit the post is in, without r/, e.g. "IAmA". Optional, used only with id."""
    url: NotRequired[str]
    """Full Reddit post URL on reddit.com. A gallery link (https://www.reddit.com/gallery/<id>) is read as the post it belongs to, and a relative permalink (/r/<subreddit>/comments/<id>/...) as the same path on https://www.reddit.com."""


class RedditPostTranscriptInput(TypedDict, total=False):
    """Input for Reddit Post Transcript."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Optional two-letter language code (defaults to en)."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Reddit post URL or direct v.redd.it video URL to transcribe."""


class RedditProfileInput(TypedDict, total=False):
    """Input for Reddit Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["verified"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `verified`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """Reddit username, without the u/ prefix. Example: "spez"."""


class RedditSearchInput(TypedDict, total=False):
    """Input for Reddit Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it to fetch the next page of results. Include `nextCursor` in requireFields on the first request to make sure a source that supports pagination serves it."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Free-text search across all of Reddit. The words are searched exactly as given: Reddit's default spelling correction is not applied. Reddit's field operators are supported inside the string: subreddit:<name> to scope to one subreddit, author:<user>, title:<text>, selftext:<text>, self:yes|no, nsfw:yes|no, and boolean AND/OR/NOT. To restrict to a single subreddit you can use subreddit:<name> here, or use the reddit.subreddit_posts SKU for a plain subreddit listing."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorAvatar",
                "editedUtc",
                "flair",
                "isArchived",
                "isLocked",
                "language",
                "media",
                "nextCursor",
                "subredditSubscribers",
                "upvoteRatio",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `nextCursor` or `media`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Name `nextCursor` only if you will fetch more than the first page: when you leave it out, a cheaper source that cannot paginate may serve the request, and its nextCursor is null, so there is no next page to ask for. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["relevance", "hot", "top", "new", "comments"]]
    """Result sort order."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    timeframe: NotRequired[Literal["hour", "day", "week", "month", "year", "all"]]
    """Time window for results."""


class RedditSearchCommentsInput(TypedDict, total=False):
    """Input for Reddit Comment Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Words to search for in comments, e.g. "coffee"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class RedditSearchUsersInput(TypedDict, total=False):
    """Input for Reddit User Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Words to match against usernames, e.g. "coffee"."""
    requireFields: NotRequired[list[Literal["description", "karma"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `description`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class RedditSubredditDetailsInput(TypedDict, total=False):
    """Input for Reddit Subreddit Details."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["advertiserCategory", "weeklyActiveUsers"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `weeklyActiveUsers` or `advertiserCategory`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a subreddit that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    subreddit: Required[str]
    """Subreddit name without the r/ prefix. Case-sensitive (e.g. "AskReddit", not "askreddit")."""


class RedditSubredditPostsInput(TypedDict, total=False):
    """Input for Reddit Subreddit Posts."""

    after: NotRequired[str]
    """Legacy pagination alias. Prefer `cursor`; omit both fields for the first page."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's `nextCursor`; omit for the first page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Page size to ask for (up to 100). Some sources honor it; others always return their whole page of about 25 posts. A page is never trimmed after the call, so pass nextCursor back as cursor to continue exactly where this response ended. Range: 1 to 100. Default: 100."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorAvatar",
                "authorId",
                "editedUtc",
                "flair",
                "isArchived",
                "isLocked",
                "language",
                "media",
                "nsfw",
                "shareCount",
                "subredditSubscribers",
                "upvoteRatio",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isArchived`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["hot", "new", "top"]]
    """Listing sort order. Default: hot."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    subreddit: Required[str]
    """Subreddit name without the leading r/ (e.g. "golang")."""
    timeframe: NotRequired[Literal["all", "year", "month", "week", "day", "hour"]]
    """Time window, applied when sort is "top" (e.g. "year" for the year's top posts). Ignored for hot/new. Omit to default to the current day for top."""


class RedditSubredditRulesInput(TypedDict, total=False):
    """Input for Reddit Subreddit Rules."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["kind"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `kind`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    subreddit: Required[str]
    """Subreddit name without r/ (e.g. "python"), or its reddit.com link."""


class RedditSubredditSearchInput(TypedDict, total=False):
    """Input for Reddit Subreddit Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Optional pagination token from a previous response. Include `nextCursor` in requireFields on the first request to make sure a source that supports pagination serves it."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: NotRequired[str]
    """Optional search query to match posts (e.g. 'push ups')."""
    requireFields: NotRequired[
        list[Literal["isArchived", "isLocked", "nextCursor", "selftext"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `nextCursor` or `selftext`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Name `nextCursor` only if you will fetch more than the first page: when you leave it out, a cheaper source that cannot paginate may serve the request, and its nextCursor is null, so there is no next page to ask for. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["relevance", "hot", "top", "new", "comments"]]
    """Optional sort order: relevance, hot, top, new, comments."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    subreddit: Required[str]
    """Subreddit name without the r/ prefix (e.g. 'Fitness')."""
    timeframe: NotRequired[Literal["all", "year", "month", "week", "day", "hour"]]
    """Optional time filter: all, year, month, week, day, hour."""


class RedditTrendingPostsInput(TypedDict, total=False):
    """Input for Reddit Trending Posts."""

    after: NotRequired[str]
    """Pagination cursor from a previous response's nextCursor. Omit for the first page."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of trending posts to return (1-100, default 100). Range: 1 to 100. Default: 100."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class RedditTrendingSearchesInput(TypedDict, total=False):
    """Input for Reddit Trending Searches."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["url"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `url`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class RedditUserCommentsInput(TypedDict, total=False):
    """Input for Reddit User Comments."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it back to fetch the next page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Page size to ask for (up to 100, default 100). Some sources honor it; others always return their whole page of about 25 comments. A page is never trimmed after the call, so pass nextCursor back as cursor to continue exactly where this response ended. Range: 1 to 100. Default: 100."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["new", "top", "hot", "controversial"]]
    """Sort order for the user's comments. Defaults to new (most recent first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """Reddit username, without the u/ prefix. Example: "spez"."""


class RedditUserPostsInput(TypedDict, total=False):
    """Input for Reddit User Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; pass it back to fetch the next page."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["isArchived", "isLocked"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isArchived` or `isLocked`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["new", "top", "hot", "controversial"]]
    """Sort order for the user's posts. Defaults to new (most recent first)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    username: Required[str]
    """Reddit username without the leading u/ prefix (e.g. "spez")."""


class RedditAvatarData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the profile avatar image, with sizing and signing query params stripped. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comment_karma: int | None = Field(
        default=None,
        alias="commentKarma",
        description="Karma earned from comments. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Reddit account ID (base-36, without the t2_ prefix). Populated whenever the provider has data for the entity."
    )
    karma: int | None = Field(
        default=None,
        description="Total karma across the account, as Reddit reports it. The postKarma and commentKarma fields below are the split it is composed of. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    post_karma: int | None = Field(
        default=None,
        alias="postKarma",
        description="Karma earned from posts. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    profile_url: str | None = Field(
        default=None,
        alias="profileUrl",
        description="Absolute reddit.com URL of the profile page. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    username: str = Field(
        description="Account username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )


class RedditCommentData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        description="Commenter's username. Null or [deleted] when the account is gone. Populated whenever the provider has data for the entity."
    )
    body: str = Field(
        description="Comment text. Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Comment ID (without the t1_ prefix). Populated whenever the provider has data for the entity."
    )
    parent_id: str | None = Field(
        default=None,
        alias="parentId",
        description="ID of the comment this one replies to; null for a top-level comment or when this source does not report it.",
    )
    post_id: str | None = Field(
        default=None,
        alias="postId",
        description="ID of the post the comment is on (without t3_). Null when this source does not report it.",
    )
    post_title: str | None = Field(
        default=None,
        alias="postTitle",
        description="Title of the post the comment is on. Null when this source does not report it.",
    )
    score: int | None = Field(
        default=None, description="Score (upvotes minus downvotes) as Reddit shows it."
    )
    subreddit: str | None = Field(
        default=None, description="Subreddit name, without r/."
    )
    url: str | None = Field(
        default=None,
        description="The comment's permalink. Null when this source does not report it.",
    )


class RedditCommentRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the rest of the replies, or null when every reply under the comment has been returned. Pass it back as cursor to continue.",
    )
    replies: list[RedditCommentRepliesReplie] = Field(
        description="Every reply under the comment, breadth first: the comment's direct replies in Reddit's order, then their replies, and so on down. An empty list means the comment has no replies. Populated whenever the provider has data for the entity."
    )


class RedditCommentRepliesReplie(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None,
        description="Commenter's username. Null or [deleted] when the account is gone. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    body: str = Field(
        description="Comment text. Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    depth: int | None = Field(
        default=None,
        description="How deep the reply sits under the requested comment: 1 for a direct reply, 2 for a reply to one, and so on.",
    )
    id: str = Field(
        description="Comment ID (without the t1_ prefix). Populated whenever the provider has data for the entity."
    )
    parent_id: str | None = Field(
        default=None,
        alias="parentId",
        description="ID of the comment this one replies to: the requested comment for a direct reply.",
    )
    score: int | None = Field(
        default=None, description="Score (upvotes minus downvotes) as Reddit shows it."
    )
    url: str | None = Field(
        default=None,
        description="The comment's permalink. Null when this source does not report it.",
    )


class RedditPopularPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    posts: list[RedditPopularPostsPost] = Field(
        description="One page of posts, about 25, in the feed's order. Populated whenever the provider has data for the entity."
    )


class RedditPopularPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None,
        description="Poster's username. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Post ID (without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    num_comments: int | None = Field(
        default=None, alias="numComments", description="Comment count."
    )
    permalink: str = Field(
        description="Path of the post on reddit.com, e.g. /r/comics/comments/1yf88d5/not_like_this/. Populated whenever the provider has data for the entity."
    )
    score: int | None = Field(default=None, description="Score as Reddit shows it.")
    selftext: str | None = Field(
        default=None,
        description="Text of a text post. Null or empty for a link, image or video post.",
    )
    subreddit: str = Field(
        description="Subreddit name, without r/. Populated whenever the provider has data for the entity."
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None,
        description="The link the post points to: the external page, image or video, or the post itself for a text post.",
    )


class RedditPostData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Author username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the author, without the t2_ prefix.",
    )
    body: str | None = Field(
        default=None,
        description="The post's own body text (selftext), as Markdown. Empty for link posts, which carry no body. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    domain: str | None = Field(
        default=None,
        description='Domain the post links to, for example "self.IAmA" for a text post.',
    )
    edited_utc: float | None = Field(
        default=None,
        alias="editedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the last edit. Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="Reddit post ID (base-36, without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Preview image for the post, when Reddit generated one. Reddit signs this URL and it is time-limited, so fetch it promptly rather than storing it; the query string carries the signature and must be kept intact. Empty when the post has no preview image.",
    )
    is_archived: bool | None = Field(
        default=None,
        alias="isArchived",
        description="True when Reddit has archived the thread, which blocks new comments and votes. Archiving is a per-community setting, so an old thread is not necessarily archived. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_locked: bool | None = Field(
        default=None,
        alias="isLocked",
        description="True when a moderator has locked the thread, which blocks new comments. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_nsfw: bool | None = Field(
        default=None,
        alias="isNsfw",
        description="True when the post is marked NSFW (over 18).",
    )
    num_comments: int = Field(
        alias="numComments", description="Total number of comments on the post."
    )
    permalink: str = Field(
        description='Canonical reddit.com thread path for the post (e.g. "/r/golang/comments/abc123/..."). Differs from url, which is the destination link. Empty if the upstream omits it. Populated whenever the provider has data for the entity.'
    )
    score: int = Field(description="Net score (upvotes minus downvotes) at fetch time.")
    subreddit: str = Field(
        description="Subreddit name, without the r/ prefix. Populated whenever the provider has data for the entity."
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    upvote_ratio: float | None = Field(
        default=None,
        alias="upvoteRatio",
        description="Fraction of votes that are upvotes, between 0 and 1. Zero when the upstream does not report it.",
    )
    url: str = Field(
        description="The post's destination link: the external URL for a link post, the media URL for an image, gallery or video post, or the thread URL for a text post. On a crosspost it is the thread of the original post or the crosspost's own. A text post that also carries an image may give either its thread URL or the image URL. Populated whenever the provider has data for the entity."
    )


class RedditPostCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[RedditPostCommentsComment] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    media: list[RedditPostCommentsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none; null when the serving source does not report attachments.",
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of comments, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    post: RedditPostCommentsPost | None = Field(
        default=None,
        description="The post these comments belong to. Each member is absent when the source that served this request does not report it; null when the source reports none of the post.",
    )


class RedditPostCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Commenter username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    author_avatar: str | None = Field(
        default=None,
        alias="authorAvatar",
        description="Avatar image of the commenter. Absent when the source that served this request does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the commenter, without the t2_ prefix. Absent when the source that served this request does not report it.",
    )
    body: str = Field(
        description="Comment text, as Markdown. Populated whenever the provider has data for the entity."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    edited_utc: float | None = Field(
        default=None,
        alias="editedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the comment's last edit. Multiply by 1000 for a JS Date in milliseconds. Absent when the comment was never edited or the source that served this request does not report it.",
    )
    id: str = Field(
        description="Reddit comment ID (base-36, without the t1_ prefix). Populated whenever the provider has data for the entity."
    )
    parent_id: str | None = Field(
        default=None,
        alias="parentId",
        description="ID of the comment this one replies to (base-36, without the t1_ prefix). Empty for a top-level comment that replies to the post itself.",
    )
    score: int | None = Field(
        default=None,
        description="Net score (upvotes minus downvotes) on the comment at fetch time.",
    )
    url: str = Field(
        description="Permalink to the comment on reddit.com. Populated whenever the provider has data for the entity."
    )


class RedditPostCommentsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = None
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = None


class RedditPostCommentsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None, description="Author username, without the u/ prefix."
    )
    id: str | None = Field(
        default=None, description="Reddit post ID (base-36, without the t3_ prefix)."
    )
    num_comments: int | None = Field(
        default=None,
        alias="numComments",
        description="Total number of comments on the post.",
    )
    score: int | None = Field(
        default=None, description="Net score (upvotes minus downvotes) at fetch time."
    )
    title: str | None = Field(default=None, description="Post title.")
    url: str | None = Field(
        default=None, description="The post's thread on reddit.com."
    )


class RedditPostTranscriptData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    language: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    post_id: str = Field(
        alias="postId",
        description="Populated whenever the provider has data for the entity.",
    )
    transcript: str
    transcript_not_available: bool = Field(alias="transcriptNotAvailable")
    url: str | None = Field(
        default=None, description="Canonical URL of the post the transcript belongs to."
    )


class RedditProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="URL of the profile avatar image, with sizing and signing query params stripped. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    bio: str | None = Field(
        default=None,
        description="Public profile description text. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comment_karma: int | None = Field(
        default=None,
        alias="commentKarma",
        description="Karma earned from comments. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    comments: int | None = Field(
        default=None,
        description="Number of comments the account has contributed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Profile display title. Reddit defaults it to the username when the account has not set one. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    employee: bool | None = Field(
        default=None, description="True when the account belongs to a Reddit employee."
    )
    followers: int | None = Field(
        default=None,
        description="Number of profile subscribers. Reddit reports 0 for accounts that do not expose a follower count.",
    )
    id: str = Field(
        description="Reddit account ID (base-36, without the t2_ prefix). Populated whenever the provider has data for the entity."
    )
    karma: int | None = Field(
        default=None,
        description="Total karma across the account, as Reddit reports it. The postKarma and commentKarma fields below are the split it is composed of. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    nsfw: bool | None = Field(
        default=None, description="True when the profile is marked NSFW (over 18)."
    )
    post_karma: int | None = Field(
        default=None,
        alias="postKarma",
        description="Karma earned from posts. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    posts: int | None = Field(
        default=None,
        description="Number of posts the account has contributed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    profile_url: str | None = Field(
        default=None,
        alias="profileUrl",
        description="Absolute reddit.com URL of the profile page. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    trophies: int | None = Field(
        default=None,
        description="Number of trophies unlocked in the account's trophy case. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    username: str = Field(
        description="Account username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="True when the account is verified by Reddit. Null when the serving source does not report it.",
    )


class RedditSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts. Pass it back as cursor to continue. Null when there are no more results, or when the serving source cannot page; add nextCursor to requireFields on the first request to be served by a source that can.",
    )
    posts: list[RedditSearchPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class RedditSearchPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Author username, without the u/ prefix. Empty when the upstream omits it."
    )
    author_avatar: str | None = Field(
        default=None,
        alias="authorAvatar",
        description="Avatar image of the post's author. Absent when the source that served this request does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the author, without the t2_ prefix.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    edited_utc: float | None = Field(
        default=None,
        alias="editedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the post's last edit. Multiply by 1000 for a JS Date in milliseconds. Absent when the post was never edited or the source that served this request does not report it.",
    )
    flair: str | None = Field(
        default=None,
        description='The post\'s flair label as the community shows it, for example "Discussion". A flair with an emoji carries the emoji\'s code, as in ":hardware: Need Help!". Absent when the post has no flair or the source that served this request does not report it.',
    )
    id: str = Field(
        description="Reddit post ID (base-36, without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    is_archived: bool | None = Field(
        default=None,
        alias="isArchived",
        description="True when Reddit has archived the thread, which blocks new comments and votes. Archiving is a per-community setting, so an old thread is not necessarily archived. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_locked: bool | None = Field(
        default=None,
        alias="isLocked",
        description="True when a moderator has locked the thread, which blocks new comments. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    language: str | None = Field(
        default=None,
        description='Language code Reddit detected for the post, for example "en". Absent when the source that served this request does not report it.',
    )
    media: list[RedditSearchMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post: one photo per gallery image, at full size where the source gives it, and a video's playable file in videoUrl. Empty when the post has none.",
    )
    nsfw: bool | None = Field(
        default=None, description="Whether the post is marked not-safe-for-work."
    )
    num_comments: int = Field(
        alias="numComments", description="Total number of comments on the post."
    )
    permalink: str = Field(
        description='Canonical reddit.com thread path for the post (e.g. "/r/golang/comments/abc123/..."). Differs from url, which is the destination link. Empty if the upstream omits it. Populated whenever the provider has data for the entity.'
    )
    score: int = Field(description="Net score (upvotes minus downvotes) at fetch time.")
    selftext: str | None = Field(
        default=None,
        description="Body text the author wrote: Reddit Markdown, or plain text with the formatting lost, depending on the source. A link, image, video or gallery post can carry body text too. Empty when the post has none, and on a crosspost, which has no body of its own; some sources return it empty on every post that is not a text post, and some give a crosspost the original post's body.",
    )
    subreddit: str = Field(
        description="Subreddit name, without the r/ prefix. Populated whenever the provider has data for the entity."
    )
    subreddit_subscribers: int | None = Field(
        default=None,
        alias="subredditSubscribers",
        description="Number of members of the subreddit the post is in, at fetch time. Absent when the source that served this request does not report it.",
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    upvote_ratio: float | None = Field(
        default=None,
        alias="upvoteRatio",
        description="Share of votes on the post that are upvotes, between 0 and 1. Absent when the source that served this request does not report it.",
    )
    url: str = Field(
        description="The post's destination link: the external URL for a link post, the media URL for an image, gallery or video post, or the thread URL for a text post. On a crosspost a source may give the original post's destination, its thread, its media file or its gallery page. Some sources give a video post's thread URL instead of its v.redd.it link. A text post that also carries an image may give either its thread URL or the image URL. permalink always holds this post's own thread. Populated whenever the provider has data for the entity."
    )


class RedditSearchMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: int | None = Field(
        default=None,
        alias="durationSeconds",
        description="Length of a video item in seconds. Absent on photos and GIFs, and when the source that served this request does not report it.",
    )
    height: int | None = None
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = None


class RedditSearchCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[RedditSearchCommentsComment] = Field(
        description="One page of matching comments, best match first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )


class RedditSearchCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str | None = Field(
        default=None,
        description="Commenter's username. Null or [deleted] when the account is gone. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    body: str = Field(
        description="Comment text: Reddit Markdown, or plain text with the formatting lost, depending on the source. Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Comment ID (without the t1_ prefix). Populated whenever the provider has data for the entity."
    )
    post_id: str | None = Field(
        default=None,
        alias="postId",
        description="ID of the post the comment is on (without t3_). Null when this source does not report it.",
    )
    post_title: str | None = Field(
        default=None,
        alias="postTitle",
        description="Title of the post the comment is on. Null when this source does not report it.",
    )
    post_url: str | None = Field(
        default=None,
        alias="postUrl",
        description="Link to the post the comment is on, with its subreddit, ready to pass as url to reddit.post or reddit.post_comments. Null when this source does not report it.",
    )
    score: int | None = Field(
        default=None, description="Score (upvotes minus downvotes) as Reddit shows it."
    )
    subreddit: str | None = Field(
        default=None, description="Subreddit name, without r/."
    )
    url: str | None = Field(
        default=None,
        description="The comment's permalink. Null when this source does not report it.",
    )


class RedditSearchUsersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    users: list[RedditSearchUsersUser] = Field(
        description="One page of matching accounts, best match first. Populated whenever the provider has data for the entity."
    )


class RedditSearchUsersUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the account was created.",
    )
    description: str | None = Field(
        default=None,
        description="Profile description. Null when empty or the source does not report it.",
    )
    id: str = Field(
        description="Account ID (without the t2_ prefix). Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Avatar image URL.")
    karma: int | None = Field(
        default=None,
        description="Total karma, as Reddit's profile API reports it. Null when the source does not report it.",
    )
    url: str = Field(
        description="Profile URL. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="Username, without u/. Populated whenever the provider has data for the entity."
    )


class RedditSubredditDetailsData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    advertiser_category: str | None = Field(
        alias="advertiserCategory",
        description="Reddit advertiser category for the subreddit, or null when the serving source does not publish it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    description: str = Field(
        description="Subreddit description text. Populated whenever the provider has data for the entity."
    )
    icon_url: str = Field(
        alias="iconUrl",
        description="URL of the subreddit icon. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description='Reddit fullname, e.g. "t5_2qh1i". Populated whenever the provider has data for the entity.'
    )
    name: str = Field(
        description="Subreddit name (without the r/ prefix). Populated whenever the provider has data for the entity."
    )
    weekly_active_users: int | None = Field(
        alias="weeklyActiveUsers",
        description="Number of users active in the past week, or null when the serving source does not publish it.",
    )


class RedditSubredditPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Cursor for the next page of results; pass it back as the `cursor` input to fetch the following page. Null when there are no more results.",
    )
    posts: list[RedditSubredditPostsPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class RedditSubredditPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Author username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    author_avatar: str | None = Field(
        default=None,
        alias="authorAvatar",
        description="Avatar image of the post's author. Absent when the source that served this request does not report it.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the author, without the t2_ prefix.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    edited_utc: float | None = Field(
        default=None,
        alias="editedUtc",
        description="UTC epoch timestamp in seconds (Unix time) of the post's last edit. Multiply by 1000 for a JS Date in milliseconds. Absent when the post was never edited or the source that served this request does not report it.",
    )
    flair: str | None = Field(
        default=None,
        description='The post\'s flair label as the community shows it, for example "Discussion". A flair with an emoji carries the emoji\'s code, as in ":hardware: Need Help!". Absent when the post has no flair or the source that served this request does not report it.',
    )
    id: str = Field(
        description="Reddit post ID (base-36, without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    is_archived: bool | None = Field(
        default=None,
        alias="isArchived",
        description="True when Reddit has archived the thread, which blocks new comments and votes. Archiving is a per-community setting, so an old thread is not necessarily archived. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_locked: bool | None = Field(
        default=None,
        alias="isLocked",
        description="True when a moderator has locked the thread, which blocks new comments. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    language: str | None = Field(
        default=None,
        description='Language code Reddit detected for the post, for example "en". Absent when the source that served this request does not report it.',
    )
    media: list[RedditSubredditPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post: one photo per gallery image, at full size where the source gives it, and a video's playable file in videoUrl. Empty when the post has none. Some sources give only an image post's image, with no gallery images or video files; name media in requireFields to be served by a source that gives them. Absent when the source that served this request does not report it.",
    )
    nsfw: bool | None = Field(
        default=None, description="Whether the post is marked not-safe-for-work."
    )
    num_comments: int = Field(
        alias="numComments", description="Total number of comments on the post."
    )
    permalink: str = Field(
        description='Canonical reddit.com thread path for the post (e.g. "/r/golang/comments/abc123/..."). Differs from url, which is the destination link. Empty if the upstream omits it. Populated whenever the provider has data for the entity.'
    )
    score: int = Field(description="Net score (upvotes minus downvotes) at fetch time.")
    selftext: str | None = Field(
        default=None,
        description="Body text the author wrote: Reddit Markdown, or plain text with the formatting lost, depending on the source. A link, image, video or gallery post can carry body text too. Empty when the post has none, and on a crosspost, which has no body of its own; some sources return it empty on every post that is not a text post, and some give a crosspost the original post's body.",
    )
    share_count: int | None = Field(
        default=None,
        alias="shareCount",
        description="Number of times the post was shared. Absent when the source that served this request does not report it.",
    )
    subreddit: str = Field(
        description="Subreddit name, without the r/ prefix. Populated whenever the provider has data for the entity."
    )
    subreddit_subscribers: int | None = Field(
        default=None,
        alias="subredditSubscribers",
        description="Number of members of the subreddit the post is in, at fetch time. Absent when the source that served this request does not report it.",
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    upvote_ratio: float | None = Field(
        default=None,
        alias="upvoteRatio",
        description="Share of votes on the post that are upvotes, between 0 and 1.",
    )
    url: str = Field(
        description="The post's destination link: the external URL for a link post, the media URL for an image, gallery or video post, or the thread URL for a text post. On a crosspost a source may give the original post's destination, its thread, its media file or its gallery page. Some sources give a video post's thread URL instead of its v.redd.it link. A text post that also carries an image may give either its thread URL or the image URL. permalink always holds this post's own thread. Populated whenever the provider has data for the entity."
    )


class RedditSubredditPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: int | None = Field(
        default=None,
        alias="durationSeconds",
        description="Length of a video item in seconds. Absent on photos and GIFs, and when the source that served this request does not report it.",
    )
    height: int | None = None
    type_: str = Field(alias="type", description="One of photo, video, or gif.")
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = None


class RedditSubredditRulesData(BaseModel):
    rules: list[RedditSubredditRulesRule] = Field(
        description="The subreddit's rules in the order it lists them. Populated whenever the provider has data for the entity."
    )


class RedditSubredditRulesRule(BaseModel):
    model_config = ConfigDict(extra="allow")

    description: str = Field(
        description="The rule's full explanation. Empty when the subreddit gives none. Populated whenever the provider has data for the entity."
    )
    kind: str | None = Field(
        default=None,
        description="What the rule applies to as Reddit labels it: link (posts), comment or all. Null when the source does not report it.",
    )
    title: str = Field(
        description="The rule's short title. Populated whenever the provider has data for the entity."
    )


class RedditSubredditSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[RedditSubredditSearchPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class RedditSubredditSearchPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Author username, without the u/ prefix. Empty when the upstream omits it."
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the author, without the t2_ prefix.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="Post creation time as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="Reddit post ID (base-36, without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    is_archived: bool | None = Field(
        default=None,
        alias="isArchived",
        description="True when Reddit has archived the thread, which blocks new comments and votes. Archiving is a per-community setting, so an old thread is not necessarily archived. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_locked: bool | None = Field(
        default=None,
        alias="isLocked",
        description="True when a moderator has locked the thread, which blocks new comments. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    nsfw: bool = Field(description="Whether the post is marked NSFW (over 18).")
    num_comments: int = Field(
        alias="numComments", description="Total number of comments on the post."
    )
    permalink: str = Field(
        description='Canonical reddit.com thread path for the post (e.g. "/r/golang/comments/abc123/..."). Differs from url, which is the destination link. Populated whenever the provider has data for the entity.'
    )
    score: int = Field(description="Net score (upvotes minus downvotes) at fetch time.")
    selftext: str | None = Field(
        default=None,
        description="Body text the author wrote: Reddit Markdown, or plain text with the formatting lost, depending on the source. A link, image, video or gallery post can carry body text too. Empty when the post has none, and on a crosspost, which has no body of its own; some sources return it empty on every post that is not a text post, and some give a crosspost the original post's body.",
    )
    subreddit: str = Field(
        description="Subreddit name, without the r/ prefix. Populated whenever the provider has data for the entity."
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="The post's destination link: the external URL for a link post, the media URL for an image, gallery or video post, or the thread URL for a text post. On a crosspost a source may give the original post's destination, its thread, its media file or its gallery page. Some sources give a video post's thread URL instead of its v.redd.it link. A text post that also carries an image may give either its thread URL or the image URL. permalink always holds this post's own thread. Populated whenever the provider has data for the entity."
    )


class RedditTrendingPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Cursor for the next page; pass it back as after. Null when no more results exist.",
    )
    posts: list[RedditTrendingPostsPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class RedditTrendingPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Author username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the author, without the t2_ prefix.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Populated whenever the provider has data for the entity.",
    )
    domain: str | None = Field(
        default=None,
        description='Domain the post links to, for example "self.IAmA" for a text post.',
    )
    id: str = Field(
        description="Reddit post ID (base-36, without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    is_archived: bool | None = Field(
        default=None,
        alias="isArchived",
        description="True when Reddit has archived the thread, which blocks new comments and votes. Archiving is a per-community setting, so an old thread is not necessarily archived. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_locked: bool | None = Field(
        default=None,
        alias="isLocked",
        description="True when a moderator has locked the thread, which blocks new comments. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    nsfw: bool | None = Field(
        default=None, description="Whether the post is marked not-safe-for-work."
    )
    num_comments: int = Field(
        alias="numComments", description="Total number of comments on the post."
    )
    permalink: str = Field(
        description="Canonical reddit.com thread path for the post. Populated whenever the provider has data for the entity."
    )
    score: int = Field(description="Net score (upvotes minus downvotes) at fetch time.")
    selftext: str | None = Field(
        default=None,
        description="Body text of a self post, as Markdown. Empty on a link post, which has no body.",
    )
    subreddit: str = Field(
        description="Subreddit name, without the r/ prefix. Populated whenever the provider has data for the entity."
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    upvote_ratio: float | None = Field(
        default=None,
        alias="upvoteRatio",
        description="Share of votes on the post that are upvotes, between 0 and 1.",
    )
    url: str = Field(
        description="The post's destination link: the external URL for a link post, the media URL for an image, gallery or video post, or the thread URL for a text post. A text post that also carries an image may give either its thread URL or the image URL. Populated whenever the provider has data for the entity."
    )


class RedditTrendingSearchesData(BaseModel):
    searches: list[RedditTrendingSearchesSearche] = Field(
        description="Trending searches, top first. Populated whenever the provider has data for the entity."
    )


class RedditTrendingSearchesSearche(BaseModel):
    model_config = ConfigDict(extra="allow")

    query: str = Field(
        description="The trending search phrase. Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None,
        description="Link to Reddit's results for the phrase. Null when the source does not report it.",
    )


class RedditUserCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[RedditUserCommentsComment] = Field(
        description="The user's comments in feed order (newest first by default). Each item carries the comment text, which may be truncated to a preview, plus the parent post it was made on; there is no per-comment permalink available from this endpoint. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of this user's comments; pass it back as the `cursor` input to fetch the following page. Null when there are no more pages.",
    )


class RedditUserCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Commenter username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    body_preview: str | None = Field(
        default=None,
        alias="bodyPreview",
        description="The comment text. Depending on the source it is either the full comment body in Markdown or a plain-text preview truncated to roughly 300 characters, cut mid-word. It is empty on the occasional comment for which the upstream returns no text at all. For guaranteed full comment bodies and comment permalinks, use the reddit.post_comments SKU against the parent post.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="Reddit comment ID (base-36, without the t1_ prefix). Populated whenever the provider has data for the entity."
    )
    post_id: str | None = Field(
        default=None,
        alias="postId",
        description="Reddit post ID of the thread the comment was made on (base-36, without the t3_ prefix). Pass it to reddit.post or reddit.post_comments for the full thread. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    post_title: str | None = Field(
        default=None,
        alias="postTitle",
        description="Title of the thread the comment was made on. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    score: int | None = Field(
        default=None,
        description="Net score (upvotes minus downvotes) on the comment at fetch time.",
    )
    subreddit: str | None = Field(
        default=None,
        description="Subreddit name of the parent thread, without the r/ prefix. Empty when the comment is on a post hosted on a user's own profile (r/u_<name>), which has no subreddit.",
    )


class RedditUserPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of this user's posts; pass it back as the `cursor` input to fetch the following page. Null when there are no more pages.",
    )
    posts: list[RedditUserPostsPost] = Field(
        description="The user's posts in feed order. Posts hosted on the user's own profile (r/u_<name>) are included and carry an empty subreddit. Populated whenever the provider has data for the entity."
    )


class RedditUserPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Author username, without the u/ prefix. Populated whenever the provider has data for the entity."
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="Reddit account ID of the author, without the t2_ prefix.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    id: str = Field(
        description="Reddit post ID (base-36, without the t3_ prefix). Populated whenever the provider has data for the entity."
    )
    is_archived: bool | None = Field(
        default=None,
        alias="isArchived",
        description="True when Reddit has archived the thread, which blocks new comments and votes. Archiving is a per-community setting, so an old thread is not necessarily archived. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    is_locked: bool | None = Field(
        default=None,
        alias="isLocked",
        description="True when a moderator has locked the thread, which blocks new comments. Absent when the source that served this request does not report it, which means unknown rather than false.",
    )
    media: list[RedditUserPostsMedia] | None = Field(
        default=None,
        description="Photo, video, and GIF attachments on the post. Empty when the post has none.",
    )
    nsfw: bool | None = Field(
        default=None, description="Whether the post is marked not-safe-for-work."
    )
    num_comments: int | None = Field(
        default=None,
        alias="numComments",
        description="Total number of comments on the post.",
    )
    permalink: str = Field(
        description='Canonical reddit.com thread path for the post (e.g. "/r/golang/comments/abc123/..."). Differs from url, which is the destination link. Empty if the upstream omits it. Populated whenever the provider has data for the entity.'
    )
    score: int | None = Field(
        default=None, description="Net score (upvotes minus downvotes) at fetch time."
    )
    selftext: str | None = Field(
        default=None,
        description="Body text the author wrote: Reddit Markdown, or plain text with the formatting lost, depending on the source. A link, image, video or gallery post can carry body text too. Empty when the post has none, and on a crosspost, which has no body of its own; some sources return it empty on every post that is not a text post, and some give a crosspost the original post's body.",
    )
    subreddit: str | None = Field(
        default=None,
        description="Subreddit name, without the r/ prefix. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Post title. Populated whenever the provider has data for the entity."
    )
    upvote_ratio: float | None = Field(
        default=None,
        alias="upvoteRatio",
        description="Share of votes on the post that are upvotes, between 0 and 1.",
    )
    url: str | None = Field(
        default=None,
        description="The post's destination link: the external URL for a link post, the media URL for an image, gallery or video post, or the thread URL for a text post. On a crosspost a source may give the original post's destination, its thread, its media file or its gallery page. Some sources give a video post's thread URL instead of its v.redd.it link. A text post that also carries an image may give either its thread URL or the image URL. permalink always holds this post's own thread. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class RedditUserPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    height: int | None = None
    type_: str | None = Field(
        alias="type",
        description="One of photo, video, or gif, or null when the serving source wraps a thumbnail it cannot classify.",
    )
    url: str = Field(
        description="Image URL. For a video or GIF this is the poster/thumbnail frame."
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Playable video file URL. Present only for video and gif items.",
    )
    width: int | None = None


class RedditNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def avatar(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditAvatarInput],
    ) -> RunResult[RedditAvatarData]:
        """Reddit Avatar

        Get a Reddit user's profile picture URL, karma, and account age by username.
        The cheapest Reddit user lookup; use reddit.profile for bio, trophies, and
        post and comment counts.

        Example:
            res = client.reddit.avatar(username="spez")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.avatar", dict(input), options
        )
        return parse_run_result(raw, RedditAvatarData)

    def comment(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditCommentInput],
    ) -> RunResult[RedditCommentData]:
        """Reddit Comment

        Get one Reddit comment by its permalink: text, author, score, time,
        subreddit and the post it is on.

        Example:
            res = client.reddit.comment(url="https://www.reddit.com/r/pics/comments/1xwxo1e/comment/19sogasefdc5g/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.comment", dict(input), options
        )
        return parse_run_result(raw, RedditCommentData)

    def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditCommentRepliesInput],
    ) -> RunResult[RedditCommentRepliesData]:
        """Reddit Comment Replies

        List the replies under one Reddit comment, by the comment's permalink: text,
        author, score, time and depth.

        Example:
            res = client.reddit.comment_replies(url="https://www.reddit.com/r/IAmA/comments/z1c9z/comment/c60qyyu/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.comment_replies", dict(input), options
        )
        return parse_run_result(raw, RedditCommentRepliesData)

    def iter_comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditCommentRepliesInput],
    ) -> Paginator[RedditCommentRepliesReplie, RedditCommentRepliesData]:
        """Iterate Reddit Comment Replies results, following pagination cursors.

        Yields validated `RedditCommentRepliesReplie` items from the `replies` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.comment_replies",
            dict(input),
            "replies",
            item_model=RedditCommentRepliesReplie,
            data_model=RedditCommentRepliesData,
            bare=False,
            options=options,
        )

    def popular_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPopularPostsInput],
    ) -> RunResult[RedditPopularPostsData]:
        """Reddit Popular Feeds

        List posts from r/popular, Reddit's own feed, sorted hot, new, top, rising
        or controversial.

        Example:
            res = client.reddit.popular_posts(feed="popular")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.popular_posts", dict(input), options
        )
        return parse_run_result(raw, RedditPopularPostsData)

    def iter_popular_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPopularPostsInput],
    ) -> Paginator[RedditPopularPostsPost, RedditPopularPostsData]:
        """Iterate Reddit Popular Feeds results, following pagination cursors.

        Yields validated `RedditPopularPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.popular_posts",
            dict(input),
            "posts",
            item_model=RedditPopularPostsPost,
            data_model=RedditPopularPostsData,
            bare=False,
            options=options,
        )

    def post(
        self, *, options: RequestOptions | None = None, **input: Unpack[RedditPostInput]
    ) -> RunResult[RedditPostData]:
        """Reddit Post

        Fetch a single Reddit post by URL, including its full body text, score,
        comment count, upvote ratio, and subreddit, as normalized JSON.

        Example:
            res = client.reddit.post(url="https://www.reddit.com/r/IAmA/comments/z1c9z/i_am_barack_obama_president_of_the_united_states/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.post", dict(input), options
        )
        return parse_run_result(raw, RedditPostData)

    def post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPostCommentsInput],
    ) -> RunResult[RedditPostCommentsData]:
        """Reddit Post Comments

        List the comments on a Reddit post by URL (author, body, score, timestamp,
        parent comment), page by page. Pages go through the post's top-level
        comments, in the order Reddit shows for the post or by score, depending on
        the source, and nextCursor is null only once every top-level comment has
        been returned. Some replies may come inline, carrying the parentId of the
        comment they answer; for all replies under a comment, use
        reddit.comment_replies.

        Example:
            res = client.reddit.post_comments(url="https://www.reddit.com/r/IAmA/comments/z1c9z/i_am_barack_obama_president_of_the_united_states/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.post_comments", dict(input), options
        )
        return parse_run_result(raw, RedditPostCommentsData)

    def iter_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPostCommentsInput],
    ) -> Paginator[RedditPostCommentsComment, RedditPostCommentsData]:
        """Iterate Reddit Post Comments results, following pagination cursors.

        Yields validated `RedditPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.post_comments",
            dict(input),
            "comments",
            item_model=RedditPostCommentsComment,
            data_model=RedditPostCommentsData,
            bare=False,
            options=options,
        )

    def post_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPostTranscriptInput],
    ) -> RunResult[RedditPostTranscriptData]:
        """Reddit Post Transcript

        Extract the spoken transcript from a Reddit video post by URL.

        Example:
            res = client.reddit.post_transcript(url="https://www.reddit.com/r/youseeingthisshit/comments/1oiu9xm/")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.post_transcript", dict(input), options
        )
        return parse_run_result(raw, RedditPostTranscriptData)

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditProfileInput],
    ) -> RunResult[RedditProfileData]:
        """Reddit Profile

        Fetch a Reddit user's public profile (karma split, post and comment counts,
        bio, avatar, account age) by username.

        Example:
            res = client.reddit.profile(username="spez")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.profile", dict(input), options
        )
        return parse_run_result(raw, RedditProfileData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchInput],
    ) -> RunResult[RedditSearchData]:
        """Reddit Search

        Search Reddit posts across all subreddits by query. To page through results,
        add nextCursor to requireFields on the first request: without it the
        cheapest source serves, and it may return nextCursor null, which means there
        is no next page to ask for.

        Example:
            res = client.reddit.search(query="mechanical keyboard")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.search", dict(input), options
        )
        return parse_run_result(raw, RedditSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchInput],
    ) -> Paginator[RedditSearchPost, RedditSearchData]:
        """Iterate Reddit Search results, following pagination cursors.

        Yields validated `RedditSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.search",
            dict(input),
            "posts",
            item_model=RedditSearchPost,
            data_model=RedditSearchData,
            bare=False,
            options=options,
        )

    def search_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchCommentsInput],
    ) -> RunResult[RedditSearchCommentsData]:
        """Reddit Comment Search

        Search Reddit comments across all subreddits by keyword: text, author,
        score, time, subreddit and the post each is on.

        Example:
            res = client.reddit.search_comments(query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.search_comments", dict(input), options
        )
        return parse_run_result(raw, RedditSearchCommentsData)

    def iter_search_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchCommentsInput],
    ) -> Paginator[RedditSearchCommentsComment, RedditSearchCommentsData]:
        """Iterate Reddit Comment Search results, following pagination cursors.

        Yields validated `RedditSearchCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.search_comments",
            dict(input),
            "comments",
            item_model=RedditSearchCommentsComment,
            data_model=RedditSearchCommentsData,
            bare=False,
            options=options,
        )

    def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchUsersInput],
    ) -> RunResult[RedditSearchUsersData]:
        """Reddit User Search

        Search Reddit accounts by keyword: username, profile link, karma, account
        age and avatar.

        Example:
            res = client.reddit.search_users(query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.search_users", dict(input), options
        )
        return parse_run_result(raw, RedditSearchUsersData)

    def iter_search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchUsersInput],
    ) -> Paginator[RedditSearchUsersUser, RedditSearchUsersData]:
        """Iterate Reddit User Search results, following pagination cursors.

        Yields validated `RedditSearchUsersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.search_users",
            dict(input),
            "users",
            item_model=RedditSearchUsersUser,
            data_model=RedditSearchUsersData,
            bare=False,
            options=options,
        )

    def subreddit_details(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditDetailsInput],
    ) -> RunResult[RedditSubredditDetailsData]:
        """Reddit Subreddit Details

        Fetch a subreddit's metadata (weekly active users, description, and
        category).

        Example:
            res = client.reddit.subreddit_details(subreddit="programming")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_details", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditDetailsData)

    def subreddit_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditPostsInput],
    ) -> RunResult[RedditSubredditPostsData]:
        """Reddit Subreddit Posts

        Fetch posts from a subreddit listing (hot, new, or top).

        Example:
            res = client.reddit.subreddit_posts(subreddit="programming")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_posts", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditPostsData)

    def iter_subreddit_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditPostsInput],
    ) -> Paginator[RedditSubredditPostsPost, RedditSubredditPostsData]:
        """Iterate Reddit Subreddit Posts results, following pagination cursors.

        Yields validated `RedditSubredditPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.subreddit_posts",
            dict(input),
            "posts",
            item_model=RedditSubredditPostsPost,
            data_model=RedditSubredditPostsData,
            bare=False,
            options=options,
        )

    def subreddit_rules(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditRulesInput],
    ) -> RunResult[RedditSubredditRulesData]:
        """Reddit Subreddit Rules

        Get a subreddit's posting rules by name: each rule's title, full explanation
        and whether it covers posts or comments.

        Example:
            res = client.reddit.subreddit_rules(subreddit="python")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_rules", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditRulesData)

    def subreddit_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditSearchInput],
    ) -> RunResult[RedditSubredditSearchData]:
        """Reddit Subreddit Search

        Search posts within a single subreddit by query, sort, and timeframe.

        Example:
            res = client.reddit.subreddit_search(query="push ups", subreddit="Fitness")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_search", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditSearchData)

    def iter_subreddit_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditSearchInput],
    ) -> Paginator[RedditSubredditSearchPost, RedditSubredditSearchData]:
        """Iterate Reddit Subreddit Search results, following pagination cursors.

        Yields validated `RedditSubredditSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.subreddit_search",
            dict(input),
            "posts",
            item_model=RedditSubredditSearchPost,
            data_model=RedditSubredditSearchData,
            bare=False,
            options=options,
        )

    def trending_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditTrendingPostsInput],
    ) -> RunResult[RedditTrendingPostsData]:
        """Reddit Trending Posts

        Get currently trending Reddit posts across all subreddits with stable cursor
        pagination.

        Example:
            res = client.reddit.trending_posts()
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.trending_posts", dict(input), options
        )
        return parse_run_result(raw, RedditTrendingPostsData)

    def trending_searches(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditTrendingSearchesInput],
    ) -> RunResult[RedditTrendingSearchesData]:
        """Reddit Trending Searches

        Get the searches trending on Reddit right now, as shown under Reddit's
        search box.

        Example:
            res = client.reddit.trending_searches()
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.trending_searches", dict(input), options
        )
        return parse_run_result(raw, RedditTrendingSearchesData)

    def user_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserCommentsInput],
    ) -> RunResult[RedditUserCommentsData]:
        """Reddit User Comments

        List a Reddit user's comments by username, sorted by new, top, hot, or
        controversial, with the parent post title and subreddit on every item and
        cursor pagination. Comment text may be truncated to a roughly 300-character
        preview, and this endpoint carries no per-comment permalink; use
        reddit.post_comments for full comment bodies and comment URLs on a given
        post.

        Example:
            res = client.reddit.user_comments(username="spez")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.user_comments", dict(input), options
        )
        return parse_run_result(raw, RedditUserCommentsData)

    def iter_user_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserCommentsInput],
    ) -> Paginator[RedditUserCommentsComment, RedditUserCommentsData]:
        """Iterate Reddit User Comments results, following pagination cursors.

        Yields validated `RedditUserCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.user_comments",
            dict(input),
            "comments",
            item_model=RedditUserCommentsComment,
            data_model=RedditUserCommentsData,
            bare=False,
            options=options,
        )

    def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserPostsInput],
    ) -> RunResult[RedditUserPostsData]:
        """Reddit User Posts

        List a Reddit user's posts by username, sorted by new, top, hot, or
        controversial, with cursor pagination.

        Example:
            res = client.reddit.user_posts(username="spez")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.user_posts", dict(input), options
        )
        return parse_run_result(raw, RedditUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserPostsInput],
    ) -> Paginator[RedditUserPostsPost, RedditUserPostsData]:
        """Iterate Reddit User Posts results, following pagination cursors.

        Yields validated `RedditUserPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "reddit.user_posts",
            dict(input),
            "posts",
            item_model=RedditUserPostsPost,
            data_model=RedditUserPostsData,
            bare=False,
            options=options,
        )


class AsyncRedditNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def avatar(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditAvatarInput],
    ) -> RunResult[RedditAvatarData]:
        """Reddit Avatar

        Get a Reddit user's profile picture URL, karma, and account age by username.
        The cheapest Reddit user lookup; use reddit.profile for bio, trophies, and
        post and comment counts.

        Example:
            res = client.reddit.avatar(username="spez")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.avatar", dict(input), options
        )
        return parse_run_result(raw, RedditAvatarData)

    async def comment(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditCommentInput],
    ) -> RunResult[RedditCommentData]:
        """Reddit Comment

        Get one Reddit comment by its permalink: text, author, score, time,
        subreddit and the post it is on.

        Example:
            res = client.reddit.comment(url="https://www.reddit.com/r/pics/comments/1xwxo1e/comment/19sogasefdc5g/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.comment", dict(input), options
        )
        return parse_run_result(raw, RedditCommentData)

    async def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditCommentRepliesInput],
    ) -> RunResult[RedditCommentRepliesData]:
        """Reddit Comment Replies

        List the replies under one Reddit comment, by the comment's permalink: text,
        author, score, time and depth.

        Example:
            res = client.reddit.comment_replies(url="https://www.reddit.com/r/IAmA/comments/z1c9z/comment/c60qyyu/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.comment_replies", dict(input), options
        )
        return parse_run_result(raw, RedditCommentRepliesData)

    def iter_comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditCommentRepliesInput],
    ) -> AsyncPaginator[RedditCommentRepliesReplie, RedditCommentRepliesData]:
        """Iterate Reddit Comment Replies results, following pagination cursors.

        Yields validated `RedditCommentRepliesReplie` items from the `replies` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.comment_replies",
            dict(input),
            "replies",
            item_model=RedditCommentRepliesReplie,
            data_model=RedditCommentRepliesData,
            bare=False,
            options=options,
        )

    async def popular_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPopularPostsInput],
    ) -> RunResult[RedditPopularPostsData]:
        """Reddit Popular Feeds

        List posts from r/popular, Reddit's own feed, sorted hot, new, top, rising
        or controversial.

        Example:
            res = client.reddit.popular_posts(feed="popular")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.popular_posts", dict(input), options
        )
        return parse_run_result(raw, RedditPopularPostsData)

    def iter_popular_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPopularPostsInput],
    ) -> AsyncPaginator[RedditPopularPostsPost, RedditPopularPostsData]:
        """Iterate Reddit Popular Feeds results, following pagination cursors.

        Yields validated `RedditPopularPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.popular_posts",
            dict(input),
            "posts",
            item_model=RedditPopularPostsPost,
            data_model=RedditPopularPostsData,
            bare=False,
            options=options,
        )

    async def post(
        self, *, options: RequestOptions | None = None, **input: Unpack[RedditPostInput]
    ) -> RunResult[RedditPostData]:
        """Reddit Post

        Fetch a single Reddit post by URL, including its full body text, score,
        comment count, upvote ratio, and subreddit, as normalized JSON.

        Example:
            res = client.reddit.post(url="https://www.reddit.com/r/IAmA/comments/z1c9z/i_am_barack_obama_president_of_the_united_states/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.post", dict(input), options
        )
        return parse_run_result(raw, RedditPostData)

    async def post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPostCommentsInput],
    ) -> RunResult[RedditPostCommentsData]:
        """Reddit Post Comments

        List the comments on a Reddit post by URL (author, body, score, timestamp,
        parent comment), page by page. Pages go through the post's top-level
        comments, in the order Reddit shows for the post or by score, depending on
        the source, and nextCursor is null only once every top-level comment has
        been returned. Some replies may come inline, carrying the parentId of the
        comment they answer; for all replies under a comment, use
        reddit.comment_replies.

        Example:
            res = client.reddit.post_comments(url="https://www.reddit.com/r/IAmA/comments/z1c9z/i_am_barack_obama_president_of_the_united_states/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.post_comments", dict(input), options
        )
        return parse_run_result(raw, RedditPostCommentsData)

    def iter_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPostCommentsInput],
    ) -> AsyncPaginator[RedditPostCommentsComment, RedditPostCommentsData]:
        """Iterate Reddit Post Comments results, following pagination cursors.

        Yields validated `RedditPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.post_comments",
            dict(input),
            "comments",
            item_model=RedditPostCommentsComment,
            data_model=RedditPostCommentsData,
            bare=False,
            options=options,
        )

    async def post_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditPostTranscriptInput],
    ) -> RunResult[RedditPostTranscriptData]:
        """Reddit Post Transcript

        Extract the spoken transcript from a Reddit video post by URL.

        Example:
            res = client.reddit.post_transcript(url="https://www.reddit.com/r/youseeingthisshit/comments/1oiu9xm/")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.post_transcript", dict(input), options
        )
        return parse_run_result(raw, RedditPostTranscriptData)

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditProfileInput],
    ) -> RunResult[RedditProfileData]:
        """Reddit Profile

        Fetch a Reddit user's public profile (karma split, post and comment counts,
        bio, avatar, account age) by username.

        Example:
            res = client.reddit.profile(username="spez")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.profile", dict(input), options
        )
        return parse_run_result(raw, RedditProfileData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchInput],
    ) -> RunResult[RedditSearchData]:
        """Reddit Search

        Search Reddit posts across all subreddits by query. To page through results,
        add nextCursor to requireFields on the first request: without it the
        cheapest source serves, and it may return nextCursor null, which means there
        is no next page to ask for.

        Example:
            res = client.reddit.search(query="mechanical keyboard")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.search", dict(input), options
        )
        return parse_run_result(raw, RedditSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchInput],
    ) -> AsyncPaginator[RedditSearchPost, RedditSearchData]:
        """Iterate Reddit Search results, following pagination cursors.

        Yields validated `RedditSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.search",
            dict(input),
            "posts",
            item_model=RedditSearchPost,
            data_model=RedditSearchData,
            bare=False,
            options=options,
        )

    async def search_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchCommentsInput],
    ) -> RunResult[RedditSearchCommentsData]:
        """Reddit Comment Search

        Search Reddit comments across all subreddits by keyword: text, author,
        score, time, subreddit and the post each is on.

        Example:
            res = client.reddit.search_comments(query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.search_comments", dict(input), options
        )
        return parse_run_result(raw, RedditSearchCommentsData)

    def iter_search_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchCommentsInput],
    ) -> AsyncPaginator[RedditSearchCommentsComment, RedditSearchCommentsData]:
        """Iterate Reddit Comment Search results, following pagination cursors.

        Yields validated `RedditSearchCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.search_comments",
            dict(input),
            "comments",
            item_model=RedditSearchCommentsComment,
            data_model=RedditSearchCommentsData,
            bare=False,
            options=options,
        )

    async def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchUsersInput],
    ) -> RunResult[RedditSearchUsersData]:
        """Reddit User Search

        Search Reddit accounts by keyword: username, profile link, karma, account
        age and avatar.

        Example:
            res = client.reddit.search_users(query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.search_users", dict(input), options
        )
        return parse_run_result(raw, RedditSearchUsersData)

    def iter_search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSearchUsersInput],
    ) -> AsyncPaginator[RedditSearchUsersUser, RedditSearchUsersData]:
        """Iterate Reddit User Search results, following pagination cursors.

        Yields validated `RedditSearchUsersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.search_users",
            dict(input),
            "users",
            item_model=RedditSearchUsersUser,
            data_model=RedditSearchUsersData,
            bare=False,
            options=options,
        )

    async def subreddit_details(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditDetailsInput],
    ) -> RunResult[RedditSubredditDetailsData]:
        """Reddit Subreddit Details

        Fetch a subreddit's metadata (weekly active users, description, and
        category).

        Example:
            res = client.reddit.subreddit_details(subreddit="programming")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_details", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditDetailsData)

    async def subreddit_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditPostsInput],
    ) -> RunResult[RedditSubredditPostsData]:
        """Reddit Subreddit Posts

        Fetch posts from a subreddit listing (hot, new, or top).

        Example:
            res = client.reddit.subreddit_posts(subreddit="programming")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_posts", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditPostsData)

    def iter_subreddit_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditPostsInput],
    ) -> AsyncPaginator[RedditSubredditPostsPost, RedditSubredditPostsData]:
        """Iterate Reddit Subreddit Posts results, following pagination cursors.

        Yields validated `RedditSubredditPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.subreddit_posts",
            dict(input),
            "posts",
            item_model=RedditSubredditPostsPost,
            data_model=RedditSubredditPostsData,
            bare=False,
            options=options,
        )

    async def subreddit_rules(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditRulesInput],
    ) -> RunResult[RedditSubredditRulesData]:
        """Reddit Subreddit Rules

        Get a subreddit's posting rules by name: each rule's title, full explanation
        and whether it covers posts or comments.

        Example:
            res = client.reddit.subreddit_rules(subreddit="python")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_rules", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditRulesData)

    async def subreddit_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditSearchInput],
    ) -> RunResult[RedditSubredditSearchData]:
        """Reddit Subreddit Search

        Search posts within a single subreddit by query, sort, and timeframe.

        Example:
            res = client.reddit.subreddit_search(query="push ups", subreddit="Fitness")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.subreddit_search", dict(input), options
        )
        return parse_run_result(raw, RedditSubredditSearchData)

    def iter_subreddit_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditSubredditSearchInput],
    ) -> AsyncPaginator[RedditSubredditSearchPost, RedditSubredditSearchData]:
        """Iterate Reddit Subreddit Search results, following pagination cursors.

        Yields validated `RedditSubredditSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.subreddit_search",
            dict(input),
            "posts",
            item_model=RedditSubredditSearchPost,
            data_model=RedditSubredditSearchData,
            bare=False,
            options=options,
        )

    async def trending_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditTrendingPostsInput],
    ) -> RunResult[RedditTrendingPostsData]:
        """Reddit Trending Posts

        Get currently trending Reddit posts across all subreddits with stable cursor
        pagination.

        Example:
            res = client.reddit.trending_posts()
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.trending_posts", dict(input), options
        )
        return parse_run_result(raw, RedditTrendingPostsData)

    async def trending_searches(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditTrendingSearchesInput],
    ) -> RunResult[RedditTrendingSearchesData]:
        """Reddit Trending Searches

        Get the searches trending on Reddit right now, as shown under Reddit's
        search box.

        Example:
            res = client.reddit.trending_searches()
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.trending_searches", dict(input), options
        )
        return parse_run_result(raw, RedditTrendingSearchesData)

    async def user_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserCommentsInput],
    ) -> RunResult[RedditUserCommentsData]:
        """Reddit User Comments

        List a Reddit user's comments by username, sorted by new, top, hot, or
        controversial, with the parent post title and subreddit on every item and
        cursor pagination. Comment text may be truncated to a roughly 300-character
        preview, and this endpoint carries no per-comment permalink; use
        reddit.post_comments for full comment bodies and comment URLs on a given
        post.

        Example:
            res = client.reddit.user_comments(username="spez")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.user_comments", dict(input), options
        )
        return parse_run_result(raw, RedditUserCommentsData)

    def iter_user_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserCommentsInput],
    ) -> AsyncPaginator[RedditUserCommentsComment, RedditUserCommentsData]:
        """Iterate Reddit User Comments results, following pagination cursors.

        Yields validated `RedditUserCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.user_comments",
            dict(input),
            "comments",
            item_model=RedditUserCommentsComment,
            data_model=RedditUserCommentsData,
            bare=False,
            options=options,
        )

    async def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserPostsInput],
    ) -> RunResult[RedditUserPostsData]:
        """Reddit User Posts

        List a Reddit user's posts by username, sorted by new, top, hot, or
        controversial, with cursor pagination.

        Example:
            res = client.reddit.user_posts(username="spez")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "reddit.user_posts", dict(input), options
        )
        return parse_run_result(raw, RedditUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[RedditUserPostsInput],
    ) -> AsyncPaginator[RedditUserPostsPost, RedditUserPostsData]:
        """Iterate Reddit User Posts results, following pagination cursors.

        Yields validated `RedditUserPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "reddit.user_posts",
            dict(input),
            "posts",
            item_model=RedditUserPostsPost,
            data_model=RedditUserPostsData,
            bare=False,
            options=options,
        )
