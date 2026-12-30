# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the telegram platform."""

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


class TelegramChannelInput(TypedDict, total=False):
    """Input for Telegram Channel."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Public Telegram channel username, with or without the @ (e.g. "telegram"), or its t.me link."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "fileCount", "linkCount", "photoCount", "previewEnabled", "videoCount"
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `photoCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a channel that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TelegramChannelPostsInput(TypedDict, total=False):
    """Input for Telegram Channel Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor, for older posts. Omit for the newest page; a page holds about 20 posts."""
    handle: Required[str]
    """Public Telegram channel username, with or without the @ (e.g. "telegram"), or its t.me link."""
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
                "edited",
                "linkPreviewDescription",
                "linkPreviewTitle",
                "linkPreviewUrl",
                "media",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `linkPreviewUrl` or `edited`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TelegramChannelSearchInput(TypedDict, total=False):
    """Input for Telegram Channel Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: Required[str]
    """Public Telegram username, with or without the @ (e.g. "durov"), or its t.me link."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Words to search for in the channel's posts, e.g. "TON"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TelegramGroupInput(TypedDict, total=False):
    """Input for Telegram Group."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Public Telegram group username, with or without the @ (e.g. "DatascienceChats"), or its t.me link."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal["createdUtc", "id", "image", "isForum", "online", "verified"] | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `createdUtc` or `id`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TelegramPostInput(TypedDict, total=False):
    """Input for Telegram Post."""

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
                "durationSeconds",
                "edited",
                "linkPreviewDescription",
                "linkPreviewTitle",
                "linkPreviewUrl",
                "media",
                "type",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `linkPreviewUrl` or `edited`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a post that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Link to one public channel post, e.g. https://t.me/telegram/460 (t.me/s/ links work too)."""


class TelegramPostCommentsInput(TypedDict, total=False):
    """Input for Telegram Post Comments."""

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
    """The channel post's t.me link, e.g. "https://t.me/contest/198"."""


class TelegramSearchInput(TypedDict, total=False):
    """Input for Telegram Search."""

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
    """Words to search for in public channel posts, e.g. "bitcoin"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TelegramChannelData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Channel photo URL. Temporary: Telegram's CDN link expires.",
    )
    description: str | None = Field(
        default=None,
        description="Channel bio as plain text; null when the channel has none.",
    )
    file_count: int | None = Field(
        default=None,
        alias="fileCount",
        description="Files the channel has posted, rounded by Telegram. Null when not shown or when this source does not report it.",
    )
    handle: str = Field(
        description="Channel username, without the @. Populated whenever the provider has data for the entity."
    )
    link_count: int | None = Field(
        default=None,
        alias="linkCount",
        description="Links the channel has posted, rounded by Telegram. Null when not shown or when this source does not report it.",
    )
    photo_count: int | None = Field(
        default=None,
        alias="photoCount",
        description='Photos the channel has posted. Telegram rounds this count ("1.2K" becomes 1200). Null when not shown or when this source does not report it.',
    )
    preview_enabled: bool | None = Field(
        default=None,
        alias="previewEnabled",
        description="True when the channel's public web preview is on, which is what telegram.channel_posts and telegram.post read the channel's posts from. Null when this source does not report it.",
    )
    subscribers: int | None = Field(
        default=None,
        description="Exact subscriber count, read from the channel's public t.me page. Null when Telegram does not show it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str | None = Field(
        default=None,
        description="Channel name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str | None = Field(default=None, description="The channel's t.me link.")
    verified: bool | None = Field(
        default=None,
        description="True when the channel carries Telegram's verified badge. Null when this source does not report it.",
    )
    video_count: int | None = Field(
        default=None,
        alias="videoCount",
        description="Videos the channel has posted, rounded by Telegram. Null when not shown or when this source does not report it.",
    )


class TelegramChannelPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next, older page of posts, or null/empty when there are no more. Pass it back as cursor to continue.",
    )
    posts: list[TelegramChannelPostsPost] = Field(
        description="One page of the channel's posts, about 20, from the newest page back. Populated whenever the provider has data for the entity."
    )


class TelegramChannelPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel: str | None = Field(
        default=None, description="Username of the channel that published the post."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    edited: bool | None = Field(
        default=None,
        description="True when the post was edited after it was published. Null when this source does not report it.",
    )
    id: str = Field(
        description="Post number, unique within the channel. Posts are numbered in order. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Thumbnail image URL for the post's photo, video or link preview; null when it has none. Temporary: Telegram's CDN link expires.",
    )
    link_preview_description: str | None = Field(
        default=None,
        alias="linkPreviewDescription",
        description="Description on the post's link preview card. Null when the post has no link preview, the card has no description, or this source does not report it.",
    )
    link_preview_title: str | None = Field(
        default=None,
        alias="linkPreviewTitle",
        description="Title on the post's link preview card. Null when the post has no link preview, the card has no title, or this source does not report it.",
    )
    link_preview_url: str | None = Field(
        default=None,
        alias="linkPreviewUrl",
        description="URL of the page the post's link preview card shows. Null when the post has no link preview or this source does not report it.",
    )
    media: list[TelegramChannelPostsMedia] | None = Field(
        default=None,
        description="The post's attachments in order, each with its kind, file URL, preview image and length. Empty when the post has none; null when this source does not report them.",
    )
    media_urls: list[str] | None = Field(
        default=None,
        alias="mediaUrls",
        description="Direct URLs of the post's photos and videos. Temporary and signed: keep the query string. Empty when the post has no media or Telegram withholds a large video's file.",
    )
    reactions: list[TelegramChannelPostsReaction] | None = Field(
        default=None,
        description="Reactions on the post and how many of each. Empty when the post has none or the channel hides them.",
    )
    text: str | None = Field(
        default=None,
        description="Post text or media caption, plain. Empty when the post has none. Some sources collapse line breaks into spaces. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str | None = Field(
        default=None,
        description="The post's t.me link, e.g. https://t.me/telegram/441. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    views: int | None = Field(
        default=None,
        description='View count. Telegram rounds it ("1.2K" becomes 1200). Null when not shown.',
    )


class TelegramChannelPostsMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video length in seconds; null for other attachments.",
    )
    image: str | None = Field(
        default=None,
        description="Preview image URL (the photo itself for a photo). Temporary: Telegram's CDN link expires. Null when there is none.",
    )
    type_: str | None = Field(
        default=None,
        alias="type",
        description="Attachment kind as Telegram labels it, e.g. photo or video.",
    )
    url: str | None = Field(
        default=None,
        description="Direct file URL. Temporary and signed: keep the query string. Null when Telegram withholds the file, as for a large video.",
    )


class TelegramChannelPostsReaction(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int | None = Field(
        default=None,
        description="How many times it was given. Telegram rounds large counts.",
    )
    emoji: str | None = Field(
        default=None,
        description="The reaction's emoji; null for a custom emoji, and on some sources for a paid star reaction.",
    )


class TelegramChannelSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    posts: list[TelegramChannelSearchPost] = Field(
        description="One page of the channel's posts that match, about 20, newest first. Populated whenever the provider has data for the entity."
    )


class TelegramChannelSearchPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel: str = Field(
        description="Username of the channel that published the post. Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Post number, unique within its channel. Populated whenever the provider has data for the entity."
    )
    text: str = Field(
        description="Post text or media caption, plain. Empty when the post has none. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="The post's t.me link, e.g. https://t.me/durov/562. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description='View count. Telegram rounds it ("1.2K" becomes 1200). Null when not shown.',
    )


class TelegramGroupData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the group was created. Null when this source does not report it.",
    )
    description: str = Field(
        description="The group's description. Empty when it has none. Populated whenever the provider has data for the entity."
    )
    id: str | None = Field(
        default=None,
        description="Telegram's numeric id for the group. Null when this source does not report it.",
    )
    image: str | None = Field(
        default=None,
        description="The group's photo URL; null when it has none. Temporary: Telegram's CDN link expires.",
    )
    is_forum: bool | None = Field(
        default=None,
        alias="isForum",
        description="True when the group is organised into topics. Null when this source does not report it.",
    )
    members: int | None = Field(
        description="Member count. Populated whenever the provider has data for the entity."
    )
    online: int | None = Field(
        default=None,
        description="Members online now. Null when this source does not report it.",
    )
    title: str = Field(
        description="The group's display name. Populated whenever the provider has data for the entity."
    )
    type_: str = Field(
        alias="type",
        description="Telegram's kind of group: group or supergroup (a supergroup is a large group, possibly a forum). Some sources report every group as group. Populated whenever the provider has data for the entity.",
    )
    url: str = Field(
        description="The group's t.me link. Populated whenever the provider has data for the entity."
    )
    username: str = Field(
        description="The group's public username. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="True when Telegram shows the verified badge. Null when this source does not report it.",
    )


class TelegramPostData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel: str | None = Field(
        default=None,
        description="Username of the channel that published the post. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    edited: bool | None = Field(
        default=None,
        description="True when the post was edited after it was published. Null when this source does not report it.",
    )
    id: str = Field(
        description="Post number, unique within the channel. Posts are numbered in order. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="Thumbnail image URL for the post's photo, video or link preview; null when it has none. Temporary: Telegram's CDN link expires.",
    )
    link_preview_description: str | None = Field(
        default=None,
        alias="linkPreviewDescription",
        description="Description on the post's link preview card. Null when the post has no link preview, the card has no description, or this source does not report it.",
    )
    link_preview_title: str | None = Field(
        default=None,
        alias="linkPreviewTitle",
        description="Title on the post's link preview card. Null when the post has no link preview, the card has no title, or this source does not report it.",
    )
    link_preview_url: str | None = Field(
        default=None,
        alias="linkPreviewUrl",
        description="URL of the page the post's link preview card shows. Null when the post has no link preview or this source does not report it.",
    )
    media: list[TelegramPostMedia] | None = Field(
        default=None,
        description="The post's attachments in order, each with its kind, file URL, preview image and length. Empty when the post has none; null when this source does not report them.",
    )
    media_urls: list[str] | None = Field(
        default=None,
        alias="mediaUrls",
        description="Direct URLs of the post's photos and videos. Temporary and signed: keep the query string. Empty when the post has no media or Telegram withholds a large video's file.",
    )
    reactions: list[TelegramPostReaction] | None = Field(
        default=None,
        description="Reactions on the post and how many of each. Empty when the post has none or the channel hides them.",
    )
    text: str | None = Field(
        default=None,
        description="Post text or media caption, plain. Empty when the post has none. Some sources collapse line breaks into spaces. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str | None = Field(
        default=None,
        description="The post's t.me link. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    views: int | None = Field(
        default=None,
        description='View count. Telegram rounds it ("1.2K" becomes 1200). Null when not shown.',
    )


class TelegramPostMedia(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video length in seconds; null for other attachments.",
    )
    image: str | None = Field(
        default=None,
        description="Preview image URL (the photo itself for a photo). Temporary: Telegram's CDN link expires. Null when there is none.",
    )
    type_: str | None = Field(
        default=None,
        alias="type",
        description="Attachment kind as Telegram labels it, e.g. photo or video.",
    )
    url: str | None = Field(
        default=None,
        description="Direct file URL. Temporary and signed: keep the query string. Null when Telegram withholds the file, as for a large video.",
    )


class TelegramPostReaction(BaseModel):
    model_config = ConfigDict(extra="allow")

    count: int | None = Field(
        default=None,
        description="How many times it was given. Telegram rounds large counts.",
    )
    emoji: str | None = Field(
        default=None,
        description="The reaction's emoji; null for a custom emoji, and on some sources for a paid star reaction.",
    )


class TelegramPostCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[TelegramPostCommentsComment] = Field(
        description="One page of comments, newest first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )


class TelegramPostCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_name: str = Field(
        alias="authorName",
        description="Commenter's display name. Populated whenever the provider has data for the entity.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Commenter's t.me link. Null when they have no username.",
    )
    author_username: str | None = Field(
        default=None,
        alias="authorUsername",
        description="Commenter's username. Null when they have none.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Comment id, unique within the channel's discussion group. Populated whenever the provider has data for the entity."
    )
    reaction_count: int | None = Field(
        default=None,
        alias="reactionCount",
        description="Total reactions on the comment.",
    )
    text: str = Field(
        description="Comment text, plain. Empty when the comment is only media. Populated whenever the provider has data for the entity."
    )


class TelegramSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    posts: list[TelegramSearchPost] = Field(
        description="One page of matching posts, about 20, newest first. Populated whenever the provider has data for the entity."
    )


class TelegramSearchPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel: str = Field(
        description="Username of the channel that published the post. Populated whenever the provider has data for the entity."
    )
    channel_subscribers: int | None = Field(
        default=None,
        alias="channelSubscribers",
        description="The channel's subscriber count, rounded by Telegram. Null when not shown.",
    )
    channel_title: str | None = Field(
        default=None, alias="channelTitle", description="Display name of the channel."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    id: str = Field(
        description="Post number, unique within its channel. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the post's photo or video preview; null when it has none. Temporary: Telegram's CDN link expires.",
    )
    text: str = Field(
        description="Post text or media caption, plain. Empty when the post has none. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="The post's t.me link, e.g. https://t.me/durov/562. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description='View count. Telegram rounds it ("1.2K" becomes 1200). Null when not shown.',
    )


class TelegramNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def channel(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelInput],
    ) -> RunResult[TelegramChannelData]:
        """Telegram Channel

        Get a public Telegram channel by username: name, bio, photo, verified badge,
        exact subscriber count, and how many photos, videos, files and links it has
        posted.

        Example:
            res = client.telegram.channel(handle="telegram")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.channel", dict(input), options
        )
        return parse_run_result(raw, TelegramChannelData)

    def channel_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelPostsInput],
    ) -> RunResult[TelegramChannelPostsData]:
        """Telegram Channel Posts

        Get a public Telegram channel's posts by username, about 20 per page with a
        cursor for older pages: text, posting time, views, photo and video links,
        and reactions.

        Example:
            res = client.telegram.channel_posts(handle="telegram")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.channel_posts", dict(input), options
        )
        return parse_run_result(raw, TelegramChannelPostsData)

    def iter_channel_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelPostsInput],
    ) -> Paginator[TelegramChannelPostsPost, TelegramChannelPostsData]:
        """Iterate Telegram Channel Posts results, following pagination cursors.

        Yields validated `TelegramChannelPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "telegram.channel_posts",
            dict(input),
            "posts",
            item_model=TelegramChannelPostsPost,
            data_model=TelegramChannelPostsData,
            bare=False,
            options=options,
        )

    def channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelSearchInput],
    ) -> RunResult[TelegramChannelSearchData]:
        """Telegram Channel Search

        Search one public Telegram channel's posts by keyword across its whole
        history: post link, text, time and views.

        Example:
            res = client.telegram.channel_search(handle="durov", query="TON")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.channel_search", dict(input), options
        )
        return parse_run_result(raw, TelegramChannelSearchData)

    def iter_channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelSearchInput],
    ) -> Paginator[TelegramChannelSearchPost, TelegramChannelSearchData]:
        """Iterate Telegram Channel Search results, following pagination cursors.

        Yields validated `TelegramChannelSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "telegram.channel_search",
            dict(input),
            "posts",
            item_model=TelegramChannelSearchPost,
            data_model=TelegramChannelSearchData,
            bare=False,
            options=options,
        )

    def group(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramGroupInput],
    ) -> RunResult[TelegramGroupData]:
        """Telegram Group

        Get a public Telegram group by username: title, description, member count,
        members online, photo and when it was created.

        Example:
            res = client.telegram.group(handle="DatascienceChats")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.group", dict(input), options
        )
        return parse_run_result(raw, TelegramGroupData)

    def post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramPostInput],
    ) -> RunResult[TelegramPostData]:
        """Telegram Post

        Get one public Telegram channel post by its t.me link: text, posting time,
        views, photo and video links, and reactions.

        Example:
            res = client.telegram.post(url="https://t.me/telegram/460")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.post", dict(input), options
        )
        return parse_run_result(raw, TelegramPostData)

    def post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramPostCommentsInput],
    ) -> RunResult[TelegramPostCommentsData]:
        """Telegram Post Comments

        List the comments under a public Telegram channel post by its t.me link:
        text, time, commenter and reactions, newest first.

        Example:
            res = client.telegram.post_comments(url="https://t.me/contest/198")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.post_comments", dict(input), options
        )
        return parse_run_result(raw, TelegramPostCommentsData)

    def iter_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramPostCommentsInput],
    ) -> Paginator[TelegramPostCommentsComment, TelegramPostCommentsData]:
        """Iterate Telegram Post Comments results, following pagination cursors.

        Yields validated `TelegramPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "telegram.post_comments",
            dict(input),
            "comments",
            item_model=TelegramPostCommentsComment,
            data_model=TelegramPostCommentsData,
            bare=False,
            options=options,
        )

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramSearchInput],
    ) -> RunResult[TelegramSearchData]:
        """Telegram Search

        Search public Telegram channel posts by keyword across all channels Telegram
        indexes: post link, text, time, views and the channel that posted it.

        Example:
            res = client.telegram.search(query="bitcoin")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.search", dict(input), options
        )
        return parse_run_result(raw, TelegramSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramSearchInput],
    ) -> Paginator[TelegramSearchPost, TelegramSearchData]:
        """Iterate Telegram Search results, following pagination cursors.

        Yields validated `TelegramSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "telegram.search",
            dict(input),
            "posts",
            item_model=TelegramSearchPost,
            data_model=TelegramSearchData,
            bare=False,
            options=options,
        )


class AsyncTelegramNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def channel(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelInput],
    ) -> RunResult[TelegramChannelData]:
        """Telegram Channel

        Get a public Telegram channel by username: name, bio, photo, verified badge,
        exact subscriber count, and how many photos, videos, files and links it has
        posted.

        Example:
            res = client.telegram.channel(handle="telegram")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.channel", dict(input), options
        )
        return parse_run_result(raw, TelegramChannelData)

    async def channel_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelPostsInput],
    ) -> RunResult[TelegramChannelPostsData]:
        """Telegram Channel Posts

        Get a public Telegram channel's posts by username, about 20 per page with a
        cursor for older pages: text, posting time, views, photo and video links,
        and reactions.

        Example:
            res = client.telegram.channel_posts(handle="telegram")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.channel_posts", dict(input), options
        )
        return parse_run_result(raw, TelegramChannelPostsData)

    def iter_channel_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelPostsInput],
    ) -> AsyncPaginator[TelegramChannelPostsPost, TelegramChannelPostsData]:
        """Iterate Telegram Channel Posts results, following pagination cursors.

        Yields validated `TelegramChannelPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "telegram.channel_posts",
            dict(input),
            "posts",
            item_model=TelegramChannelPostsPost,
            data_model=TelegramChannelPostsData,
            bare=False,
            options=options,
        )

    async def channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelSearchInput],
    ) -> RunResult[TelegramChannelSearchData]:
        """Telegram Channel Search

        Search one public Telegram channel's posts by keyword across its whole
        history: post link, text, time and views.

        Example:
            res = client.telegram.channel_search(handle="durov", query="TON")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.channel_search", dict(input), options
        )
        return parse_run_result(raw, TelegramChannelSearchData)

    def iter_channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramChannelSearchInput],
    ) -> AsyncPaginator[TelegramChannelSearchPost, TelegramChannelSearchData]:
        """Iterate Telegram Channel Search results, following pagination cursors.

        Yields validated `TelegramChannelSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "telegram.channel_search",
            dict(input),
            "posts",
            item_model=TelegramChannelSearchPost,
            data_model=TelegramChannelSearchData,
            bare=False,
            options=options,
        )

    async def group(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramGroupInput],
    ) -> RunResult[TelegramGroupData]:
        """Telegram Group

        Get a public Telegram group by username: title, description, member count,
        members online, photo and when it was created.

        Example:
            res = client.telegram.group(handle="DatascienceChats")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.group", dict(input), options
        )
        return parse_run_result(raw, TelegramGroupData)

    async def post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramPostInput],
    ) -> RunResult[TelegramPostData]:
        """Telegram Post

        Get one public Telegram channel post by its t.me link: text, posting time,
        views, photo and video links, and reactions.

        Example:
            res = client.telegram.post(url="https://t.me/telegram/460")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.post", dict(input), options
        )
        return parse_run_result(raw, TelegramPostData)

    async def post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramPostCommentsInput],
    ) -> RunResult[TelegramPostCommentsData]:
        """Telegram Post Comments

        List the comments under a public Telegram channel post by its t.me link:
        text, time, commenter and reactions, newest first.

        Example:
            res = client.telegram.post_comments(url="https://t.me/contest/198")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.post_comments", dict(input), options
        )
        return parse_run_result(raw, TelegramPostCommentsData)

    def iter_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramPostCommentsInput],
    ) -> AsyncPaginator[TelegramPostCommentsComment, TelegramPostCommentsData]:
        """Iterate Telegram Post Comments results, following pagination cursors.

        Yields validated `TelegramPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "telegram.post_comments",
            dict(input),
            "comments",
            item_model=TelegramPostCommentsComment,
            data_model=TelegramPostCommentsData,
            bare=False,
            options=options,
        )

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramSearchInput],
    ) -> RunResult[TelegramSearchData]:
        """Telegram Search

        Search public Telegram channel posts by keyword across all channels Telegram
        indexes: post link, text, time, views and the channel that posted it.

        Example:
            res = client.telegram.search(query="bitcoin")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "telegram.search", dict(input), options
        )
        return parse_run_result(raw, TelegramSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TelegramSearchInput],
    ) -> AsyncPaginator[TelegramSearchPost, TelegramSearchData]:
        """Iterate Telegram Search results, following pagination cursors.

        Yields validated `TelegramSearchPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "telegram.search",
            dict(input),
            "posts",
            item_model=TelegramSearchPost,
            data_model=TelegramSearchData,
            bare=False,
            options=options,
        )
