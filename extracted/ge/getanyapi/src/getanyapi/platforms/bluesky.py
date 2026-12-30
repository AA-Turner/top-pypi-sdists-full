# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the bluesky platform."""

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


class BlueskyFeedPostsInput(TypedDict, total=False):
    """Input for Bluesky Feed Posts."""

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
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Bluesky feed URL, e.g. "https://bsky.app/profile/did:plc:z72i7hdynmk6r22z27h6tvur/feed/whats-hot", or its at:// URI."""


class BlueskyFollowersInput(TypedDict, total=False):
    """Input for Bluesky Followers."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Bluesky handle, e.g. "bsky.app" or "jay.bsky.team", with or without the @, a DID, or a bsky.app profile link."""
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


class BlueskyFollowingInput(TypedDict, total=False):
    """Input for Bluesky Following."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Bluesky handle, e.g. "bsky.app" or "jay.bsky.team", with or without the @, a DID, or a bsky.app profile link."""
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


class BlueskyPostInput(TypedDict, total=False):
    """Input for Bluesky Post."""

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
    """Bluesky post URL, e.g. "https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l"."""


class BlueskyPostLikesInput(TypedDict, total=False):
    """Input for Bluesky Post Likes."""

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
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Bluesky post URL, e.g. "https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l", or its at:// URI."""


class BlueskyPostQuotesInput(TypedDict, total=False):
    """Input for Bluesky Post Quotes."""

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
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Bluesky post URL, e.g. "https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l", or its at:// URI."""


class BlueskyPostRepliesInput(TypedDict, total=False):
    """Input for Bluesky Post Replies."""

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
    """Bluesky post URL, e.g. "https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l", or its at:// URI."""


class BlueskyPostRepostsInput(TypedDict, total=False):
    """Input for Bluesky Post Reposts."""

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
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Bluesky post URL, e.g. "https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l", or its at:// URI."""


class BlueskyProfileInput(TypedDict, total=False):
    """Input for Bluesky Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Bluesky handle, e.g. "bsky.app" or "jay.bsky.team"."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["createdUtc"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `createdUtc`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class BlueskySearchInput(TypedDict, total=False):
    """Input for Bluesky Post Search."""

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
    """Words to search for in posts, e.g. "coffee"."""
    sort: NotRequired[Literal["latest", "top"]]
    """latest (newest first, the default) or top (Bluesky's ranking). Default: latest."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class BlueskySearchUsersInput(TypedDict, total=False):
    """Input for Bluesky User Search."""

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
    """Words to match against account names, handles and bios, e.g. "coffee"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class BlueskyUserPostsInput(TypedDict, total=False):
    """Input for Bluesky User Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page; a page holds up to 50 posts."""
    handle: Required[str]
    """Bluesky handle, e.g. "bsky.app" or "jay.bsky.team"."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["isPinned", "isRepost"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isRepost`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class BlueskyFeedPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    posts: list[BlueskyFeedPostsPost] = Field(
        description="One page of the feed's posts, in the feed's order, up to 100. Populated whenever the provider has data for the entity."
    )


class BlueskyFeedPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Author's handle. Populated whenever the provider has data for the entity.",
    )
    author_id: str = Field(
        alias="authorId",
        description="Author's DID, their permanent id (did:plc:...). Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author's avatar URL. Null when they have none.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Author's display name. Null when they have none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="The post's record key, the last part of its URL. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(default=None, description="Like count.")
    quotes: int | None = Field(default=None, description="Quote count.")
    replies: int | None = Field(default=None, description="Reply count.")
    reposts: int | None = Field(default=None, description="Repost count.")
    text: str = Field(
        description="Post text. Empty when the post is only media. Populated whenever the provider has data for the entity."
    )


class BlueskyFollowersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    users: list[BlueskyFollowersUser] = Field(
        description="One page of accounts, newest first. Most sources return up to 100 a page, some 30. Populated whenever the provider has data for the entity."
    )


class BlueskyFollowersUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Avatar image URL. Null when the account has none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the account was created. Null when the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="Profile bio. Null when the account has none or the source does not report it.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name. Null when the account has none.",
    )
    handle: str = Field(
        description="The account's handle, e.g. bsky.app. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The account's DID, its permanent id (did:plc:...). Populated whenever the provider has data for the entity."
    )


class BlueskyFollowingData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    users: list[BlueskyFollowingUser] = Field(
        description="One page of accounts, newest first. Most sources return up to 100 a page, some 30. Populated whenever the provider has data for the entity."
    )


class BlueskyFollowingUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Avatar image URL. Null when the account has none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the account was created. Null when the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="Profile bio. Null when the account has none or the source does not report it.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name. Null when the account has none.",
    )
    handle: str = Field(
        description="The account's handle, e.g. bsky.app. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The account's DID, its permanent id (did:plc:...). Populated whenever the provider has data for the entity."
    )


class BlueskyPostData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Handle of the account that authored the post. Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar URL of the account that posted.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str | None = Field(default=None, description="Bluesky record key of the post.")
    likes: int = Field(description="Number of likes on the post.")
    replies: int = Field(description="Number of replies to the post.")
    reposts: int = Field(description="Number of reposts of the post.")
    text: str = Field(
        description="The post's text content. Populated whenever the provider has data for the entity."
    )


class BlueskyPostLikesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    users: list[BlueskyPostLikesUser] = Field(
        description="One page of accounts that liked the post, most recent first, up to 100. Populated whenever the provider has data for the entity."
    )


class BlueskyPostLikesUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Avatar image URL. Null when the account has none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the account was created. Null when the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="Profile bio. Null when the account has none or the source does not report it.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name. Null when the account has none.",
    )
    handle: str = Field(
        description="The account's handle, e.g. bsky.app. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The account's DID, its permanent id (did:plc:...). Populated whenever the provider has data for the entity."
    )


class BlueskyPostQuotesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    posts: list[BlueskyPostQuotesPost] = Field(
        description="One page of quoting posts, most recent first, up to 100. Populated whenever the provider has data for the entity."
    )


class BlueskyPostQuotesPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Author's handle. Populated whenever the provider has data for the entity.",
    )
    author_id: str = Field(
        alias="authorId",
        description="Author's DID, their permanent id (did:plc:...). Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author's avatar URL. Null when they have none.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Author's display name. Null when they have none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="The post's record key, the last part of its URL. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(default=None, description="Like count.")
    quotes: int | None = Field(default=None, description="Quote count.")
    replies: int | None = Field(default=None, description="Reply count.")
    reposts: int | None = Field(default=None, description="Repost count.")
    text: str = Field(
        description="Post text. Empty when the post is only media. Populated whenever the provider has data for the entity."
    )


class BlueskyPostRepliesData(BaseModel):
    posts: list[BlueskyPostRepliesPost] = Field(
        description="Direct replies to the post, in Bluesky's order. Populated whenever the provider has data for the entity."
    )


class BlueskyPostRepliesPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Author's handle. Populated whenever the provider has data for the entity.",
    )
    author_id: str = Field(
        alias="authorId",
        description="Author's DID, their permanent id (did:plc:...). Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author's avatar URL. Null when they have none.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Author's display name. Null when they have none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="The post's record key, the last part of its URL. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(default=None, description="Like count.")
    quotes: int | None = Field(default=None, description="Quote count.")
    replies: int | None = Field(default=None, description="Reply count.")
    reposts: int | None = Field(default=None, description="Repost count.")
    text: str = Field(
        description="Post text. Empty when the post is only media. Populated whenever the provider has data for the entity."
    )


class BlueskyPostRepostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    users: list[BlueskyPostRepostsUser] = Field(
        description="One page of accounts that reposted the post, most recent first, up to 100. Populated whenever the provider has data for the entity."
    )


class BlueskyPostRepostsUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Avatar image URL. Null when the account has none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the account was created. Null when the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="Profile bio. Null when the account has none or the source does not report it.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name. Null when the account has none.",
    )
    handle: str = Field(
        description="The account's handle, e.g. bsky.app. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The account's DID, its permanent id (did:plc:...). Populated whenever the provider has data for the entity."
    )


class BlueskyProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None, alias="avatarUrl", description="Avatar URL of the account."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time) the account was created. Multiply by 1000 for a JS Date in milliseconds.",
    )
    description: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    display_name: str = Field(
        alias="displayName",
        description="Populated whenever the provider has data for the entity.",
    )
    followers: int
    following: int
    handle: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    id: str | None = Field(
        default=None,
        description="Bluesky decentralized identifier (DID) of the account.",
    )
    posts_count: int = Field(alias="postsCount")


class BlueskySearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    posts: list[BlueskySearchPost] = Field(
        description="One page of matching posts, up to 100. Populated whenever the provider has data for the entity."
    )


class BlueskySearchPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Author's handle. Populated whenever the provider has data for the entity.",
    )
    author_id: str = Field(
        alias="authorId",
        description="Author's DID, their permanent id (did:plc:...). Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Author's avatar URL. Null when they have none.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Author's display name. Null when they have none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="The post's record key, the last part of its URL. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(default=None, description="Like count.")
    quotes: int | None = Field(default=None, description="Quote count.")
    replies: int | None = Field(default=None, description="Reply count.")
    reposts: int | None = Field(default=None, description="Repost count.")
    text: str = Field(
        description="Post text. Empty when the post is only media. Populated whenever the provider has data for the entity."
    )


class BlueskySearchUsersData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    users: list[BlueskySearchUsersUser] = Field(
        description="One page of matching accounts, best match first. Populated whenever the provider has data for the entity."
    )


class BlueskySearchUsersUser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Avatar image URL. Null when the account has none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the account was created. Null when the source does not report it.",
    )
    description: str | None = Field(
        default=None,
        description="Profile bio. Null when the account has none or the source does not report it.",
    )
    display_name: str | None = Field(
        default=None,
        alias="displayName",
        description="Display name. Null when the account has none.",
    )
    handle: str = Field(
        description="The account's handle, e.g. bsky.app. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="The account's DID, its permanent id (did:plc:...). Populated whenever the provider has data for the entity."
    )


class BlueskyUserPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when there are no more. Pass it back as cursor to continue.",
    )
    posts: list[BlueskyUserPostsPost] = Field(
        description="The account's recent posts. Populated whenever the provider has data for the entity."
    )


class BlueskyUserPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str = Field(
        alias="authorHandle",
        description="Handle of the account that authored the post. Populated whenever the provider has data for the entity.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Avatar URL of the account that posted.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the account that posted.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str | None = Field(default=None, description="Bluesky record key of the post.")
    is_pinned: bool | None = Field(
        default=None,
        alias="isPinned",
        description="Whether the account has pinned this post to the top of its profile; a pinned post is listed first regardless of its date. Null when the serving source does not report it.",
    )
    is_repost: bool | None = Field(
        default=None,
        alias="isRepost",
        description="True when the account reposted this post rather than posting it, false for the account's own post, and null when the serving source does not report it.",
    )
    likes: int = Field(description="Number of likes on the post.")
    replies: int = Field(description="Number of replies to the post.")
    reposts: int = Field(description="Number of reposts of the post.")
    text: str = Field(
        description="The post's text content. Populated whenever the provider has data for the entity."
    )


class BlueskyNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def feed_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFeedPostsInput],
    ) -> RunResult[BlueskyFeedPostsData]:
        """Bluesky Feed Posts

        List the posts in a public Bluesky custom feed (for example Discover), in
        the feed's own order, by feed URL.

        Example:
            res = client.bluesky.feed_posts(url="https://bsky.app/profile/did:plc:z72i7hdynmk6r22z27h6tvur/feed/whats-hot")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.feed_posts", dict(input), options
        )
        return parse_run_result(raw, BlueskyFeedPostsData)

    def iter_feed_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFeedPostsInput],
    ) -> Paginator[BlueskyFeedPostsPost, BlueskyFeedPostsData]:
        """Iterate Bluesky Feed Posts results, following pagination cursors.

        Yields validated `BlueskyFeedPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.feed_posts",
            dict(input),
            "posts",
            item_model=BlueskyFeedPostsPost,
            data_model=BlueskyFeedPostsData,
            bare=False,
            options=options,
        )

    def followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowersInput],
    ) -> RunResult[BlueskyFollowersData]:
        """Bluesky Followers

        List the accounts that follow a Bluesky account, newest first, by handle:
        handle, DID, display name, bio and avatar.

        Example:
            res = client.bluesky.followers(handle="bsky.app")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.followers", dict(input), options
        )
        return parse_run_result(raw, BlueskyFollowersData)

    def iter_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowersInput],
    ) -> Paginator[BlueskyFollowersUser, BlueskyFollowersData]:
        """Iterate Bluesky Followers results, following pagination cursors.

        Yields validated `BlueskyFollowersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.followers",
            dict(input),
            "users",
            item_model=BlueskyFollowersUser,
            data_model=BlueskyFollowersData,
            bare=False,
            options=options,
        )

    def following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowingInput],
    ) -> RunResult[BlueskyFollowingData]:
        """Bluesky Following

        List the accounts a Bluesky account follows, newest first, by handle:
        handle, DID, display name, bio and avatar.

        Example:
            res = client.bluesky.following(handle="pfrazee.com")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.following", dict(input), options
        )
        return parse_run_result(raw, BlueskyFollowingData)

    def iter_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowingInput],
    ) -> Paginator[BlueskyFollowingUser, BlueskyFollowingData]:
        """Iterate Bluesky Following results, following pagination cursors.

        Yields validated `BlueskyFollowingUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.following",
            dict(input),
            "users",
            item_model=BlueskyFollowingUser,
            data_model=BlueskyFollowingData,
            bare=False,
            options=options,
        )

    def post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostInput],
    ) -> RunResult[BlueskyPostData]:
        """Bluesky Post

        Get a single Bluesky post by URL - text, author handle, like, reply, and
        repost counts as clean JSON.

        Example:
            res = client.bluesky.post(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostData)

    def post_likes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostLikesInput],
    ) -> RunResult[BlueskyPostLikesData]:
        """Bluesky Post Likes

        List the accounts that liked a Bluesky post, by post URL: handle, DID,
        display name and avatar.

        Example:
            res = client.bluesky.post_likes(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_likes", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostLikesData)

    def iter_post_likes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostLikesInput],
    ) -> Paginator[BlueskyPostLikesUser, BlueskyPostLikesData]:
        """Iterate Bluesky Post Likes results, following pagination cursors.

        Yields validated `BlueskyPostLikesUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.post_likes",
            dict(input),
            "users",
            item_model=BlueskyPostLikesUser,
            data_model=BlueskyPostLikesData,
            bare=False,
            options=options,
        )

    def post_quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostQuotesInput],
    ) -> RunResult[BlueskyPostQuotesData]:
        """Bluesky Post Quotes

        List the posts that quote a Bluesky post, by post URL: text, author and
        engagement counts.

        Example:
            res = client.bluesky.post_quotes(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_quotes", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostQuotesData)

    def iter_post_quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostQuotesInput],
    ) -> Paginator[BlueskyPostQuotesPost, BlueskyPostQuotesData]:
        """Iterate Bluesky Post Quotes results, following pagination cursors.

        Yields validated `BlueskyPostQuotesPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.post_quotes",
            dict(input),
            "posts",
            item_model=BlueskyPostQuotesPost,
            data_model=BlueskyPostQuotesData,
            bare=False,
            options=options,
        )

    def post_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostRepliesInput],
    ) -> RunResult[BlueskyPostRepliesData]:
        """Bluesky Post Replies

        List the direct replies to a Bluesky post, by post URL: text, author and
        engagement counts. Bluesky returns one sample of a large thread with no
        further pages.

        Example:
            res = client.bluesky.post_replies(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_replies", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostRepliesData)

    def post_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostRepostsInput],
    ) -> RunResult[BlueskyPostRepostsData]:
        """Bluesky Post Reposts

        List the accounts that reposted a Bluesky post, by post URL: handle, DID,
        display name and avatar.

        Example:
            res = client.bluesky.post_reposts(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_reposts", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostRepostsData)

    def iter_post_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostRepostsInput],
    ) -> Paginator[BlueskyPostRepostsUser, BlueskyPostRepostsData]:
        """Iterate Bluesky Post Reposts results, following pagination cursors.

        Yields validated `BlueskyPostRepostsUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.post_reposts",
            dict(input),
            "users",
            item_model=BlueskyPostRepostsUser,
            data_model=BlueskyPostRepostsData,
            bare=False,
            options=options,
        )

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyProfileInput],
    ) -> RunResult[BlueskyProfileData]:
        """Bluesky Profile

        Get a Bluesky user's public profile by handle - display name, bio, follower
        and post counts as clean JSON.

        Example:
            res = client.bluesky.profile(handle="bsky.app")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.profile", dict(input), options
        )
        return parse_run_result(raw, BlueskyProfileData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchInput],
    ) -> RunResult[BlueskySearchData]:
        """Bluesky Post Search

        Search public Bluesky posts by keyword, newest or top first: text, author,
        like, reply, repost and quote counts.

        Example:
            res = client.bluesky.search(query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.search", dict(input), options
        )
        return parse_run_result(raw, BlueskySearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchInput],
    ) -> Paginator[BlueskySearchPost, BlueskySearchData]:
        """Iterate Bluesky Post Search results, following pagination cursors.

        Yields validated `BlueskySearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.search",
            dict(input),
            "posts",
            item_model=BlueskySearchPost,
            data_model=BlueskySearchData,
            bare=False,
            options=options,
        )

    def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchUsersInput],
    ) -> RunResult[BlueskySearchUsersData]:
        """Bluesky User Search

        Search Bluesky accounts by name, handle or words in their bio: handle, DID,
        display name, bio and avatar.

        Example:
            res = client.bluesky.search_users(query="coffee")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.search_users", dict(input), options
        )
        return parse_run_result(raw, BlueskySearchUsersData)

    def iter_search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchUsersInput],
    ) -> Paginator[BlueskySearchUsersUser, BlueskySearchUsersData]:
        """Iterate Bluesky User Search results, following pagination cursors.

        Yields validated `BlueskySearchUsersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.search_users",
            dict(input),
            "users",
            item_model=BlueskySearchUsersUser,
            data_model=BlueskySearchUsersData,
            bare=False,
            options=options,
        )

    def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyUserPostsInput],
    ) -> RunResult[BlueskyUserPostsData]:
        """Bluesky User Posts

        List a Bluesky account's recent posts (text, author handle, like, reply, and
        repost counts) by handle as clean JSON.

        Example:
            res = client.bluesky.user_posts(handle="bsky.app")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.user_posts", dict(input), options
        )
        return parse_run_result(raw, BlueskyUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyUserPostsInput],
    ) -> Paginator[BlueskyUserPostsPost, BlueskyUserPostsData]:
        """Iterate Bluesky User Posts results, following pagination cursors.

        Yields validated `BlueskyUserPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bluesky.user_posts",
            dict(input),
            "posts",
            item_model=BlueskyUserPostsPost,
            data_model=BlueskyUserPostsData,
            bare=False,
            options=options,
        )


class AsyncBlueskyNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def feed_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFeedPostsInput],
    ) -> RunResult[BlueskyFeedPostsData]:
        """Bluesky Feed Posts

        List the posts in a public Bluesky custom feed (for example Discover), in
        the feed's own order, by feed URL.

        Example:
            res = client.bluesky.feed_posts(url="https://bsky.app/profile/did:plc:z72i7hdynmk6r22z27h6tvur/feed/whats-hot")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.feed_posts", dict(input), options
        )
        return parse_run_result(raw, BlueskyFeedPostsData)

    def iter_feed_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFeedPostsInput],
    ) -> AsyncPaginator[BlueskyFeedPostsPost, BlueskyFeedPostsData]:
        """Iterate Bluesky Feed Posts results, following pagination cursors.

        Yields validated `BlueskyFeedPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.feed_posts",
            dict(input),
            "posts",
            item_model=BlueskyFeedPostsPost,
            data_model=BlueskyFeedPostsData,
            bare=False,
            options=options,
        )

    async def followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowersInput],
    ) -> RunResult[BlueskyFollowersData]:
        """Bluesky Followers

        List the accounts that follow a Bluesky account, newest first, by handle:
        handle, DID, display name, bio and avatar.

        Example:
            res = client.bluesky.followers(handle="bsky.app")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.followers", dict(input), options
        )
        return parse_run_result(raw, BlueskyFollowersData)

    def iter_followers(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowersInput],
    ) -> AsyncPaginator[BlueskyFollowersUser, BlueskyFollowersData]:
        """Iterate Bluesky Followers results, following pagination cursors.

        Yields validated `BlueskyFollowersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.followers",
            dict(input),
            "users",
            item_model=BlueskyFollowersUser,
            data_model=BlueskyFollowersData,
            bare=False,
            options=options,
        )

    async def following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowingInput],
    ) -> RunResult[BlueskyFollowingData]:
        """Bluesky Following

        List the accounts a Bluesky account follows, newest first, by handle:
        handle, DID, display name, bio and avatar.

        Example:
            res = client.bluesky.following(handle="pfrazee.com")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.following", dict(input), options
        )
        return parse_run_result(raw, BlueskyFollowingData)

    def iter_following(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyFollowingInput],
    ) -> AsyncPaginator[BlueskyFollowingUser, BlueskyFollowingData]:
        """Iterate Bluesky Following results, following pagination cursors.

        Yields validated `BlueskyFollowingUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.following",
            dict(input),
            "users",
            item_model=BlueskyFollowingUser,
            data_model=BlueskyFollowingData,
            bare=False,
            options=options,
        )

    async def post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostInput],
    ) -> RunResult[BlueskyPostData]:
        """Bluesky Post

        Get a single Bluesky post by URL - text, author handle, like, reply, and
        repost counts as clean JSON.

        Example:
            res = client.bluesky.post(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostData)

    async def post_likes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostLikesInput],
    ) -> RunResult[BlueskyPostLikesData]:
        """Bluesky Post Likes

        List the accounts that liked a Bluesky post, by post URL: handle, DID,
        display name and avatar.

        Example:
            res = client.bluesky.post_likes(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_likes", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostLikesData)

    def iter_post_likes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostLikesInput],
    ) -> AsyncPaginator[BlueskyPostLikesUser, BlueskyPostLikesData]:
        """Iterate Bluesky Post Likes results, following pagination cursors.

        Yields validated `BlueskyPostLikesUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.post_likes",
            dict(input),
            "users",
            item_model=BlueskyPostLikesUser,
            data_model=BlueskyPostLikesData,
            bare=False,
            options=options,
        )

    async def post_quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostQuotesInput],
    ) -> RunResult[BlueskyPostQuotesData]:
        """Bluesky Post Quotes

        List the posts that quote a Bluesky post, by post URL: text, author and
        engagement counts.

        Example:
            res = client.bluesky.post_quotes(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_quotes", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostQuotesData)

    def iter_post_quotes(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostQuotesInput],
    ) -> AsyncPaginator[BlueskyPostQuotesPost, BlueskyPostQuotesData]:
        """Iterate Bluesky Post Quotes results, following pagination cursors.

        Yields validated `BlueskyPostQuotesPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.post_quotes",
            dict(input),
            "posts",
            item_model=BlueskyPostQuotesPost,
            data_model=BlueskyPostQuotesData,
            bare=False,
            options=options,
        )

    async def post_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostRepliesInput],
    ) -> RunResult[BlueskyPostRepliesData]:
        """Bluesky Post Replies

        List the direct replies to a Bluesky post, by post URL: text, author and
        engagement counts. Bluesky returns one sample of a large thread with no
        further pages.

        Example:
            res = client.bluesky.post_replies(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_replies", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostRepliesData)

    async def post_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostRepostsInput],
    ) -> RunResult[BlueskyPostRepostsData]:
        """Bluesky Post Reposts

        List the accounts that reposted a Bluesky post, by post URL: handle, DID,
        display name and avatar.

        Example:
            res = client.bluesky.post_reposts(url="https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.post_reposts", dict(input), options
        )
        return parse_run_result(raw, BlueskyPostRepostsData)

    def iter_post_reposts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyPostRepostsInput],
    ) -> AsyncPaginator[BlueskyPostRepostsUser, BlueskyPostRepostsData]:
        """Iterate Bluesky Post Reposts results, following pagination cursors.

        Yields validated `BlueskyPostRepostsUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.post_reposts",
            dict(input),
            "users",
            item_model=BlueskyPostRepostsUser,
            data_model=BlueskyPostRepostsData,
            bare=False,
            options=options,
        )

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyProfileInput],
    ) -> RunResult[BlueskyProfileData]:
        """Bluesky Profile

        Get a Bluesky user's public profile by handle - display name, bio, follower
        and post counts as clean JSON.

        Example:
            res = client.bluesky.profile(handle="bsky.app")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.profile", dict(input), options
        )
        return parse_run_result(raw, BlueskyProfileData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchInput],
    ) -> RunResult[BlueskySearchData]:
        """Bluesky Post Search

        Search public Bluesky posts by keyword, newest or top first: text, author,
        like, reply, repost and quote counts.

        Example:
            res = client.bluesky.search(query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.search", dict(input), options
        )
        return parse_run_result(raw, BlueskySearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchInput],
    ) -> AsyncPaginator[BlueskySearchPost, BlueskySearchData]:
        """Iterate Bluesky Post Search results, following pagination cursors.

        Yields validated `BlueskySearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.search",
            dict(input),
            "posts",
            item_model=BlueskySearchPost,
            data_model=BlueskySearchData,
            bare=False,
            options=options,
        )

    async def search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchUsersInput],
    ) -> RunResult[BlueskySearchUsersData]:
        """Bluesky User Search

        Search Bluesky accounts by name, handle or words in their bio: handle, DID,
        display name, bio and avatar.

        Example:
            res = client.bluesky.search_users(query="coffee")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.search_users", dict(input), options
        )
        return parse_run_result(raw, BlueskySearchUsersData)

    def iter_search_users(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskySearchUsersInput],
    ) -> AsyncPaginator[BlueskySearchUsersUser, BlueskySearchUsersData]:
        """Iterate Bluesky User Search results, following pagination cursors.

        Yields validated `BlueskySearchUsersUser` items from the `users` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.search_users",
            dict(input),
            "users",
            item_model=BlueskySearchUsersUser,
            data_model=BlueskySearchUsersData,
            bare=False,
            options=options,
        )

    async def user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyUserPostsInput],
    ) -> RunResult[BlueskyUserPostsData]:
        """Bluesky User Posts

        List a Bluesky account's recent posts (text, author handle, like, reply, and
        repost counts) by handle as clean JSON.

        Example:
            res = client.bluesky.user_posts(handle="bsky.app")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bluesky.user_posts", dict(input), options
        )
        return parse_run_result(raw, BlueskyUserPostsData)

    def iter_user_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BlueskyUserPostsInput],
    ) -> AsyncPaginator[BlueskyUserPostsPost, BlueskyUserPostsData]:
        """Iterate Bluesky User Posts results, following pagination cursors.

        Yields validated `BlueskyUserPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bluesky.user_posts",
            dict(input),
            "posts",
            item_model=BlueskyUserPostsPost,
            data_model=BlueskyUserPostsData,
            bare=False,
            options=options,
        )
