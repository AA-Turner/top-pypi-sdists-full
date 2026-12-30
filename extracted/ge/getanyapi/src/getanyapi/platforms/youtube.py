# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the youtube platform."""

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


class YoutubeChannelInput(TypedDict, total=False):
    """Input for YouTube Channel."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID (UC...). Pass it directly when you have it: some sources accept only the ID and otherwise look up the handle first, which adds a step. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    handle: NotRequired[str]
    """YouTube channel handle."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["handle", "links", "videos", "views"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `views`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a record that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeChannelCommunityPostsInput(TypedDict, total=False):
    """Input for YouTube Channel Community Posts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    handle: NotRequired[str]
    """YouTube channel handle."""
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


class YoutubeChannelContactInput(TypedDict, total=False):
    """Input for YouTube Channel Contact Email."""

    allowFallbacks: NotRequired[bool]
    """Has no effect on this API. One source serves each request and there is no automatic failover to another source, whether this is true, false or left out. Use `source` to choose the source."""
    channelId: NotRequired[str]
    """YouTube channel ID (UC...)."""
    fresh: NotRequired[bool]
    """Optional, and it costs more. Set true to have the address read from YouTube now instead of one a source already holds, for a channel that may have changed its email. With it on, each email found costs more than this API's normal price; a channel with no email is still free. Only one source offers it, so leave `source` out or name that source (the lane whose offer lists the `fresh` add-on); naming another source is refused with no charge. A lookup that is not ready inside the call is charged the higher price when it starts and refunded if no email is found within 48 hours. Leave it out and nothing changes. Default: false."""
    handle: NotRequired[str]
    """YouTube channel handle, with or without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip, from this endpoint's `lanes[].source.id`. It never moves a request to another source: if the source that would serve (the one chosen with `source`, otherwise the lowest-priced) is in this list, the request is refused as invalid input with no charge. An id that does not serve this endpoint, or that is also in `source`, is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional, and has no effect on this API: one source serves each request (the one chosen with `source`, otherwise the lowest-priced), so there is no other source to prefer by benchmark score and your price does not change. Cannot be combined with `preferLatencyUnderMs`."""
    source: NotRequired[list[str]]
    """Optional. One source serves each request to this API, and a request never moves to another source: there is no automatic failover. Leave it out and the lowest-priced source is used, or with `fresh` on the one source that offers it. To choose a source, list its id from this endpoint's `lanes[].source.id` in /catalog or /apis; if you list several, the lowest-priced of them is used. You are charged that source's price. If the chosen source is not serving right now, or costs more than your `max_cost_usd` (the REST query parameter or MCP `run_api` argument), the request is refused with no charge and is never sent to another source. An id that does not serve this endpoint is rejected as invalid input with no charge."""


class YoutubeChannelLivesInput(TypedDict, total=False):
    """Input for YouTube Channel Live Streams."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    handle: NotRequired[str]
    """YouTube channel handle."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["lengthText"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `lengthText`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a live stream that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeChannelPlaylistsInput(TypedDict, total=False):
    """Input for YouTube Channel Playlists."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    handle: NotRequired[str]
    """YouTube channel handle."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["videoId", "videoUrl"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `videoId`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a playlist that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeChannelPublicEmailInput(TypedDict, total=False):
    """Input for YouTube Channel Public Email."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID (UC...). A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    handle: NotRequired[str]
    """YouTube channel handle, with or without the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeChannelSearchInput(TypedDict, total=False):
    """Input for YouTube Search Within Channel."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID (UC...). Send this or handle, not both. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor. Omit for the first page."""
    handle: NotRequired[str]
    """YouTube channel handle, with or without the @ (e.g. "@NASA"). Send this or channelId, not both."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Words to search the channel's videos for, e.g. "moon"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeChannelShortsInput(TypedDict, total=False):
    """Input for YouTube Channel Shorts."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID beginning with UC. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    cursor: NotRequired[str]
    """Continuation token from a previous response."""
    handle: NotRequired[str]
    """YouTube channel handle, including or omitting the leading @."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sort: NotRequired[Literal["latest", "newest", "popular"]]
    """Sort order for the Shorts feed. latest and newest are equivalent."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeChannelVideosInput(TypedDict, total=False):
    """Input for YouTube Channel Videos."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    channelId: NotRequired[str]
    """YouTube channel ID. A channel link (https://www.youtube.com/channel/UC...) is accepted too and reduced to the ID."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    handle: NotRequired[str]
    """YouTube channel handle."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["createdUtc", "lengthText", "publishedTime", "views"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `views`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a video that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted. A source that returns only a rounded or shortened value for a field does not count as returning it."""
    sort: NotRequired[Literal["latest", "popular"]]
    """Sort order."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeCommentRepliesInput(TypedDict, total=False):
    """Input for YouTube Comment Replies."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    continuationToken: Required[str]
    """Replies continuation token from the comments endpoint, or the continuationToken from a previous replies response for further pagination."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeCommunityPostInput(TypedDict, total=False):
    """Input for YouTube Community Post."""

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
    """URL of the YouTube community post."""


class YoutubeCommunityPostCommentsInput(TypedDict, total=False):
    """Input for YouTube Community Post Comments."""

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
    requireFields: NotRequired[list[Literal["replies"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `replies`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """URL of the YouTube community post, e.g. https://www.youtube.com/post/Ugkx...."""


class YoutubePlaylistInput(TypedDict, total=False):
    """Input for YouTube Playlist."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """The nextCursor from the previous page, to get the next page of videos. Send the same playlistId with it."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    playlistId: Required[str]
    """The playlist ID: the "list" parameter in a playlist URL (e.g. "PLu0W_9lII9ahIappRPN0MCAgtOu3lQjQi")."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeRelatedVideosInput(TypedDict, total=False):
    """Input for YouTube Related Videos."""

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
    """Full YouTube video URL. Shorts (youtube.com/shorts/...) and youtu.be URLs also work."""


class YoutubeSearchInput(TypedDict, total=False):
    """Input for YouTube Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The YouTube search query."""
    requireCursor: NotRequired[bool]
    """Deprecated; send `requireFields: ["nextCursor"]` instead, which does exactly the same thing. Set true if you intend to page through results, so the request is only served by a source that can return a nextCursor. Omit it and routing is unchanged, with the cheapest source serving. This can raise your price: when the cheapest source cannot page, a source that can serves, and you are quoted and charged its price. It stays accepted so callers that already send it keep working."""
    requireFields: NotRequired[
        list[Literal["authorAvatarUrl", "authorId", "authorUrl", "nextCursor"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `nextCursor`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a result that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sortBy: NotRequired[Literal["relevance", "popular"]]
    """Sort order: "relevance" (default) or "popular" (most-viewed). Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    uploadDate: NotRequired[Literal["today", "this_week", "this_month", "this_year"]]
    """Filter by upload recency. Omit for any time."""


class YoutubeSearchChannelsInput(TypedDict, total=False):
    """Input for YouTube Channel Search."""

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
    """Words to search channel names and descriptions for, e.g. "minecraft"."""
    requireFields: NotRequired[list[Literal["verified"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `verified`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeSearchHashtagInput(TypedDict, total=False):
    """Input for YouTube Hashtag Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    hashtag: Required[str]
    """Hashtag to search for (without the leading #). Spaces are removed, since a hashtag cannot contain one."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["authorHandle"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `authorHandle`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    type: NotRequired[Literal["all"]]
    """Content filter. Only "all" is served: the videos YouTube lists under the hashtag, Shorts among them where the serving source has them."""


class YoutubeSearchShortsInput(TypedDict, total=False):
    """Input for YouTube Shorts Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The keyword to search Shorts for."""
    sortBy: NotRequired[Literal["relevance", "popular"]]
    """Sort order: "relevance" (default) or "popular" (most-viewed). Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    uploadDate: NotRequired[Literal["today", "this_week", "this_month", "this_year"]]
    """Filter by upload recency. Omit for any time."""


class YoutubeSearchSuggestionsInput(TypedDict, total=False):
    """Input for YouTube Search Suggestions."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    country: NotRequired[str]
    """Two-letter country code for regional suggestions, e.g. US or GB. Defaults to US."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Two-letter language code, e.g. en or es. Defaults to en."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The partial search query, e.g. "minecraft"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class YoutubeTrendingShortsInput(TypedDict, total=False):
    """Input for YouTube Trending Shorts."""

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


class YoutubeVideoInput(TypedDict, total=False):
    """Input for YouTube Video."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: NotRequired[str]
    """YouTube video ID. A Short uses the same ID as any other video."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["authorAvatarUrl", "comments", "description", "isShort"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `authorAvatarUrl`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a video that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. A source that returns only a rounded or shortened value for a field does not count as returning it."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: NotRequired[str]
    """Full YouTube video URL. Shorts (youtube.com/shorts/...), youtu.be, live, and embed URLs all work."""


class YoutubeVideoCommentsInput(TypedDict, total=False):
    """Input for YouTube Video Comments."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Continuation token from a previous response for pagination."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    order: NotRequired[Literal["top", "newest"]]
    """Comment order (e.g. top, newest)."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["authorAvatarUrl", "likes", "repliesContinuationToken"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `likes`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted. A source that returns only a rounded value for a field does not count as returning it."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full YouTube video URL. Shorts (youtube.com/shorts/...) and youtu.be URLs also work."""


class YoutubeVideoDownloadInput(TypedDict, total=False):
    """Input for YouTube Video Download."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    quality: Required[Literal["360p", "480p", "720p", "1080p"]]
    """The video quality to download, which also sets the maximum price per minute of video. When YouTube has no H.264 file of the video at this quality, the nearest quality it has comes back instead, which can be higher or lower; quality, width and height in the answer report what you got."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Full URL of one YouTube video or Short (youtube.com/watch?v=..., youtube.com/shorts/..., or youtu.be/...). A live stream or a premiere that has not aired yet has no length to download and is refused with no charge."""


class YoutubeVideoMostReplayedInput(TypedDict, total=False):
    """Input for YouTube Most Replayed."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: NotRequired[str]
    """YouTube video ID. A Short uses the same ID as any other video."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: NotRequired[str]
    """Full YouTube video URL. Shorts (youtube.com/shorts/...), youtu.be, live, and embed URLs all work."""


class YoutubeVideoSponsorsInput(TypedDict, total=False):
    """Input for YouTube Video Sponsors."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """2-letter language code for transcript lookup (e.g. en, es, fr)."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """YouTube video or Short URL."""


class YoutubeVideoTranscriptInput(TypedDict, total=False):
    """Input for YouTube Video Transcript."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: NotRequired[str]
    """YouTube video ID. A Short uses the same ID as any other video."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["availableLanguages", "isAutoGenerated", "name"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isAutoGenerated`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a transcript that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: NotRequired[str]
    """Full YouTube video URL carrying the video id. Shorts (youtube.com/shorts/...), youtu.be, live, and embed URLs all work. A link without the video id, such as https://www.youtube.com/watch?v= or a channel link, is refused as invalid input, with no charge; send the video's link or its id instead."""


class YoutubeVideoTranscriptFullInput(TypedDict, total=False):
    """Input for YouTube Video Transcript (Provenance)."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    captionKind: NotRequired[Literal["manual", "automatic", "any"]]
    """Which caption track to accept: "manual" only creator-written captions, "automatic" only YouTube's speech recognition, "any" whichever exists. Default: any."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Preferred caption language code (e.g. "en", "es"). Defaults to English. If the video has no captions in that language, you get the transcript in another language the video has; the `language` field in the result says which. With `captionKind` set to "manual" or "automatic", no other language is returned."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[
            Literal[
                "authorUrl",
                "category",
                "createdUtc",
                "description",
                "image",
                "keywords",
                "likes",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `likes`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a transcript that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """YouTube video or Short URL (e.g. "https://www.youtube.com/watch?v=dQw4w9WgXcQ" or "https://www.youtube.com/shorts/Fir1x9cw2vg")."""


class YoutubeChannelData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str = Field(alias="avatarUrl")
    channel_id: str = Field(
        alias="channelId",
        description="Populated whenever the provider has data for the entity.",
    )
    description: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    handle: str | None = Field(
        default=None, description='The channel\'s @handle, for example "@mkbhd".'
    )
    links: list[YoutubeChannelLink] | None = Field(
        default=None,
        description="The links the channel lists in the Links section of its About page, in the order shown. Empty when the channel lists none, and absent when the serving source does not report links; name `links` in requireFields to be served only by a source that does.",
    )
    subscribers: int
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None,
        description="Canonical URL of the channel page, tracking query parameters stripped.",
    )
    videos: int
    views: int | None = Field(
        description="Lifetime view count across the channel's videos, or null when the serving source does not report it."
    )


class YoutubeChannelLink(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = Field(
        default=None,
        description="The label the channel gave the link, when the serving source reports it.",
    )
    url: str = Field(description="The link's address, starting with https://.")


class YoutubeChannelCommunityPostsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of posts, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    posts: list[YoutubeChannelCommunityPostsPost] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeChannelCommunityPostsPost(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel_handle: str | None = Field(
        default=None,
        alias="channelHandle",
        description="The publishing channel's @handle, without the leading @.",
    )
    channel_id: str | None = Field(
        default=None,
        alias="channelId",
        description="YouTube channel ID of the channel that published the post.",
    )
    channel_title: str | None = Field(
        default=None,
        alias="channelTitle",
        description="Display name of the channel that published the post.",
    )
    content: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time), estimated from the relative age YouTube shows such as "4 days ago", so it can be off by up to that label\'s unit (a day, a week, a month). Multiply by 1000 for a JS Date in milliseconds.',
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str
    images: list[str] | None = Field(
        default=None, description="URLs of every image attached to the post."
    )
    like_count: int = Field(alias="likeCount")
    published_time: str = Field(
        alias="publishedTime",
        description="Populated whenever the provider has data for the entity.",
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeChannelContactData(BaseModel):
    model_config = ConfigDict(extra="allow")

    email: str = Field(
        description="The business inquiry email the creator published on the channel's About tab, as YouTube reveals it behind the View email address button. This is the address YouTube gates behind a signed-in session, so it is often different from any address written into the channel description."
    )


class YoutubeChannelLivesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    lives: list[YoutubeChannelLivesLive] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of live streams, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class YoutubeChannelLivesLive(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the live stream thumbnail image, tracking query parameters stripped.",
    )
    length_text: str | None = Field(
        alias="lengthText",
        description="Stream length as YouTube shows it, such as 3:29:31, LIVE while it is streaming, or Upcoming before it starts; null when the serving source does not report it.",
    )
    published_time: str = Field(
        alias="publishedTime",
        description='When the stream took place, as YouTube shows it, such as "Streamed 2 days ago", or "Scheduled for" and its start before it begins; empty while it is live. Some sources give a date and time instead. Populated whenever the provider has data for the entity.',
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description='Views of a past stream, or people watching a stream that is live now. Every source reads it from YouTube\'s rounded label ("60K watching" is 60000), so it is approximate; 0 where YouTube shows no count, as on a members-only stream or one that has not started.'
    )


class YoutubeChannelPlaylistsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of playlists, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    playlists: list[YoutubeChannelPlaylistsPlaylist] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeChannelPlaylistsPlaylist(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    playlist_url: str = Field(
        alias="playlistUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    thumbnail: str
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    video_count: int = Field(alias="videoCount")
    video_id: str | None = Field(
        default=None,
        alias="videoId",
        description="Video ID of the playlist's lead video.",
    )
    video_url: str | None = Field(
        default=None,
        alias="videoUrl",
        description="Watch URL of the playlist's lead video.",
    )


class YoutubeChannelPublicEmailData(BaseModel):
    model_config = ConfigDict(extra="allow")

    email: str = Field(
        description="The email address written in the channel's public description. A description holding several addresses returns one of them."
    )


class YoutubeChannelSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    videos: list[YoutubeChannelSearchVideo] = Field(
        description="One page of the channel's matching videos, in YouTube's order. Populated whenever the provider has data for the entity."
    )


class YoutubeChannelSearchVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the channel searched.",
    )
    channel: str | None = Field(
        default=None,
        description="Name of the channel searched; every row is from it. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Estimated from the relative publish time, so it can be off by up to that label's unit (a day, a month, a year).",
    )
    id: str = Field(
        description="YouTube video ID. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Thumbnail image URL.")
    length_text: str | None = Field(
        default=None,
        alias="lengthText",
        description="Video length as YouTube shows it, e.g. 3:24 or 1:03:24. Null for a live stream or when not shown.",
    )
    published_time: str | None = Field(
        default=None,
        alias="publishedTime",
        description='Relative publish time as YouTube shows it, e.g. "17y ago". Null when not shown.',
    )
    title: str = Field(
        description="Video title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Watch URL of the video. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description='View count, rounded by YouTube ("2.5B" becomes 2500000000). Null when not shown.',
    )


class YoutubeChannelShortsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next Shorts page, or null when no next page is available.",
    )
    shorts: list[YoutubeChannelShortsShort] = Field(
        description="Short-form videos returned by the provider's dedicated YouTube Shorts endpoint. Populated whenever the provider has data for the entity."
    )


class YoutubeChannelShortsShort(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    content_type: Literal["short"] | str = Field(
        alias="contentType",
        description="Explicit normalized provenance that this item came from a dedicated Shorts feed.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds when supplied by the upstream response.",
    )
    duration: str = Field(
        description="Length of the Short as a clock, HH:MM:SS, e.g. 00:00:45. Some sources send plain seconds instead, e.g. 45. Empty when the source reports none."
    )
    id: str = Field(
        description="Unique YouTube video identifier. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the short thumbnail image, tracking query parameters stripped.",
    )
    likes: int | None = Field(
        description="Public like count, or null when the serving source does not report it. Minimum: 0."
    )
    title: str | None = Field(
        default=None,
        description="Public title or caption for the Short. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Public YouTube URL for the Short. Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description="Public view count when supplied by the upstream response. Minimum: 0."
    )
    views_available: bool = Field(
        alias="viewsAvailable",
        description="Whether views is backed by a public count in the upstream response.",
    )


class YoutubeChannelVideosData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    videos: list[YoutubeChannelVideosVideo] = Field(
        description="The channel's regular videos, as its Videos tab lists them. Shorts are not included; they are returned by youtube.channel_shorts. Populated whenever the provider has data for the entity."
    )


class YoutubeChannelVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time). It may be worked out from the text in `publishedTime`, such as "4 days ago", and can then be off by up to that text\'s unit (a day, a week, a month); name `createdUtc` in requireFields to be served only by a source that returns the exact time. Multiply by 1000 for a JS Date in milliseconds.',
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the video thumbnail image, tracking query parameters stripped.",
    )
    length_text: str | None = Field(
        alias="lengthText",
        description="Video length as YouTube shows it, such as 11:56, or null when the serving source does not report it.",
    )
    published_time: str = Field(
        alias="publishedTime",
        description='How long ago the video was published, as YouTube shows it, such as "4 days ago". Some sources give the date and time instead; name `publishedTime` in requireFields to be served by a source that returns the age. Populated whenever the provider has data for the entity.',
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description="Number of views. Some sources round large counts (6.4M instead of 6,474,059); name `views` in requireFields to be served only by a source that returns the exact count."
    )


class YoutubeCommentRepliesData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[YoutubeCommentRepliesComment] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    next_cursor: str = Field(
        alias="nextCursor",
        description="YouTube's own token for the next page of replies. Pass it back as continuationToken to continue. Empty on the last page.",
    )


class YoutubeCommentRepliesComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_avatar_url: str | None = Field(
        default=None,
        alias="authorAvatarUrl",
        description="URL of the reply author's avatar image.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="The reply author's YouTube channel ID.",
    )
    author_name: str = Field(
        alias="authorName",
        description="Populated whenever the provider has data for the entity.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the reply author's channel, tracking query parameters stripped.",
    )
    author_verified: bool | None = Field(
        default=None,
        alias="authorVerified",
        description="Whether the reply author is a verified channel.",
    )
    content: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time), estimated from the relative age YouTube shows such as "4 days ago", so it can be off by up to that label\'s unit (a day, a week, a month). Multiply by 1000 for a JS Date in milliseconds.',
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    likes: int
    published_time: str = Field(
        alias="publishedTime",
        description="Populated whenever the provider has data for the entity.",
    )


class YoutubeCommunityPostData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel_handle: str = Field(
        alias="channelHandle",
        description="Populated whenever the provider has data for the entity.",
    )
    channel_id: str | None = Field(
        default=None,
        alias="channelId",
        description="YouTube channel ID of the channel that published the post.",
    )
    channel_title: str = Field(
        alias="channelTitle",
        description="Populated whenever the provider has data for the entity.",
    )
    content: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time), estimated from the relative age YouTube shows such as "4 days ago", so it can be off by up to that label\'s unit (a day, a week, a month). Multiply by 1000 for a JS Date in milliseconds.',
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None, description="URL of the post's primary image."
    )
    images: list[str] | None = Field(
        default=None, description="URLs of every image attached to the post."
    )
    like_count: int | None = Field(
        default=None, alias="likeCount", description="Number of likes on the post."
    )
    published_time: str = Field(
        alias="publishedTime",
        description="Populated whenever the provider has data for the entity.",
    )


class YoutubeCommunityPostCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[YoutubeCommunityPostCommentsComment] = Field(
        description="One page of comments, about 20, in YouTube's order. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )


class YoutubeCommunityPostCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Commenter's handle, without the @. Populated whenever the provider has data for the entity."
    )
    author_id: str | None = Field(
        default=None, alias="authorId", description="Commenter's YouTube channel ID."
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Commenter's channel URL, https://www.youtube.com/channel/ followed by the channel ID.",
    )
    id: str = Field(
        description="Comment ID. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None,
        description='Like count, rounded by YouTube ("2.6K" becomes 2600). Null when not shown.',
    )
    published_time: str | None = Field(
        default=None,
        alias="publishedTime",
        description='Relative time as YouTube shows it, e.g. "1 month ago".',
    )
    replies: int | None = Field(
        default=None, description="Reply count. Null when not shown."
    )
    text: str = Field(
        description="Comment text. Populated whenever the provider has data for the entity."
    )


class YoutubePlaylistData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="The playlist owner's @handle, without the leading @.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the playlist owner.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the playlist owner's channel, tracking query parameters stripped.",
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when there are no more. Pass it back as cursor to continue.",
    )
    owner: str | None = Field(
        description="Name of the channel that owns the playlist. Filled on the first page only; null on a page fetched with cursor. Populated whenever the provider has data for the entity."
    )
    title: str | None = Field(
        description="Playlist title. Filled on the first page only; null on a page fetched with cursor. Populated whenever the provider has data for the entity."
    )
    total_videos: int | None = Field(
        alias="totalVideos",
        description="Number of videos in the playlist. Filled on the first page only; null on a page fetched with cursor.",
    )
    videos: list[YoutubePlaylistVideo] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubePlaylistVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    length_seconds: int = Field(alias="lengthSeconds")
    length_text: str = Field(
        alias="lengthText",
        description="Video length as YouTube shows it, such as 11:56; empty while a video is live or not yet started. Populated whenever the provider has data for the entity.",
    )
    thumbnail: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    title: str
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeRelatedVideosData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )
    videos: list[YoutubeRelatedVideosVideo] = Field(
        description="One page of related videos in YouTube's order, excluding the separate Shorts shelf. Videos without a channel name keep their place. Populated whenever the provider has data for the entity."
    )


class YoutubeRelatedVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="The channel's YouTube channel ID. Null when the source does not report it.",
    )
    channel: str | None = Field(
        description="Name of the channel that published the video. The key is always present and its value is null when the name is unavailable."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Estimated from the relative publish time, so it can be off by up to that label's unit (a day, a month, a year).",
    )
    id: str = Field(
        description="YouTube video ID. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Thumbnail image URL.")
    length_text: str | None = Field(
        default=None,
        alias="lengthText",
        description="Video length as YouTube shows it, e.g. 3:24 or 00:03:24. Null for a live stream or when not shown.",
    )
    published_time: str | None = Field(
        default=None,
        alias="publishedTime",
        description='Relative publish time as YouTube shows it, e.g. "17y ago". Null when not shown.',
    )
    title: str = Field(
        description="Video title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Watch URL of the video. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description='View count, rounded by YouTube ("2.5B" becomes 2500000000). Null when not shown.',
    )


class YoutubeSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of results, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    videos: list[YoutubeSearchVideo] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeSearchVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_avatar_url: str | None = Field(
        default=None,
        alias="authorAvatarUrl",
        description="URL of the publishing channel's avatar image.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the publishing channel.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="URL of the publishing channel, by its @handle or by its channel ID depending on the source that answered, tracking query parameters stripped. Absent when that source does not report it; name authorUrl in requireFields to be served only by a source that does.",
    )
    channel: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time), estimated from the relative age YouTube shows such as "4 days ago", so it can be off by up to that label\'s unit (a day, a week, a month). Multiply by 1000 for a JS Date in milliseconds.',
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the video thumbnail image, tracking query parameters stripped.",
    )
    length_text: str = Field(alias="lengthText")
    published_time: str = Field(
        alias="publishedTime",
        description="Populated whenever the provider has data for the entity.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int


class YoutubeSearchChannelsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    channels: list[YoutubeSearchChannelsChannel] = Field(
        description="One page of matching channels, about 20, in YouTube's order. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Cursor for the next page; pass it back as cursor. Null when there are no more results.",
    )


class YoutubeSearchChannelsChannel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    channel_id: str = Field(
        alias="channelId",
        description="YouTube channel ID (UC...). Populated whenever the provider has data for the entity.",
    )
    description: str | None = Field(
        default=None, description="Channel description snippet. Null when not shown."
    )
    handle: str | None = Field(
        default=None,
        description="Channel handle with the @, e.g. @MinecraftCurios. Null when the channel has none.",
    )
    image: str | None = Field(default=None, description="Channel avatar image URL.")
    name: str = Field(
        description="Channel name. Populated whenever the provider has data for the entity."
    )
    subscribers: int | None = Field(
        default=None,
        description='Subscriber count, rounded by YouTube ("1.68M" becomes 1680000). Null when hidden.',
    )
    url: str = Field(
        description="Channel URL. Populated whenever the provider has data for the entity."
    )
    verified: bool | None = Field(
        default=None,
        description="True when the channel has YouTube's verified badge. Null when the source does not report it.",
    )


class YoutubeSearchHashtagData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    videos: list[YoutubeSearchHashtagVideo] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeSearchHashtagVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_avatar_url: str | None = Field(
        default=None,
        alias="authorAvatarUrl",
        description="URL of the publishing channel's avatar image.",
    )
    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="The publishing channel's @handle, without the leading @.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the publishing channel.",
    )
    channel_title: str = Field(
        alias="channelTitle",
        description="Populated whenever the provider has data for the entity.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description='UTC epoch timestamp in seconds (Unix time), estimated from the relative age YouTube shows such as "4 days ago", so it can be off by up to that label\'s unit (a day, a week, a month). Multiply by 1000 for a JS Date in milliseconds.',
    )
    duration_seconds: int | None = Field(
        default=None,
        alias="durationSeconds",
        description="Length of the video in seconds.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the video thumbnail image, tracking query parameters stripped.",
    )
    length_text: str = Field(alias="lengthText")
    published_time: str = Field(
        alias="publishedTime",
        description="Populated whenever the provider has data for the entity.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int


class YoutubeSearchShortsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        default=None,
        alias="nextCursor",
        description="Opaque cursor for the next page of results, or null when there are no more. Pass it back as cursor to continue.",
    )
    shorts: list[YoutubeSearchShortsShort] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeSearchShortsShort(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    content_type: str = Field(
        alias="contentType",
        description='Always "short": every row here comes from YouTube\'s Shorts shelf.',
    )
    id: str = Field(
        description="YouTube video id of the Short. Populated whenever the provider has data for the entity."
    )
    title: str = Field(
        description="Title of the Short. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Watch URL for the Short. Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description="View count, or 0 when the source did not publish one. Read viewsAvailable before trusting a 0. Rounded as YouTube shows it on Shorts (8.9M, 875K), so counts of 1,000 or more are approximate."
    )
    views_available: bool = Field(
        alias="viewsAvailable",
        description="False when the source published no view count, so views is a placeholder rather than a measured zero.",
    )


class YoutubeSearchSuggestionsData(BaseModel):
    model_config = ConfigDict(extra="allow")

    suggestions: list[str] = Field(
        description="Suggested search queries, most popular first, about 10 to 14. Populated whenever the provider has data for the entity."
    )


class YoutubeTrendingShortsData(BaseModel):
    shorts: list[YoutubeTrendingShortsShort] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeTrendingShortsShort(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="The publishing channel's @handle, without the leading @.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the publishing channel.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the publishing channel, tracking query parameters stripped.",
    )
    category: str | None = Field(
        default=None, description="YouTube category the short is filed under."
    )
    channel_title: str = Field(
        alias="channelTitle",
        description="Populated whenever the provider has data for the entity.",
    )
    comments: int | None = Field(
        default=None,
        description="Number of comments on the short. Rounded as YouTube shows it on Shorts (1.2K, 15K), so counts of 1,000 or more are approximate.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    duration: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    duration_ms: int | None = Field(
        default=None,
        alias="durationMs",
        description="Length of the short in milliseconds.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None,
        description="URL of the short thumbnail image, tracking query parameters stripped.",
    )
    likes: int
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    views: int


class YoutubeVideoData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_avatar_url: str | None = Field(
        default=None,
        alias="authorAvatarUrl",
        description="URL of the publishing channel's avatar image.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the publishing channel.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the publishing channel, tracking query parameters stripped.",
    )
    category: str | None = Field(
        default=None,
        description='YouTube category the video is filed under, for example "Music".',
    )
    channel: str = Field(
        description="Name of the channel that published the video. Populated whenever the provider has data for the entity."
    )
    comments: int = Field(
        description="Number of comments. Some sources round large counts (2.4M instead of 2,457,538); name `comments` in requireFields to be served only by a source that returns the exact count."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    description: str | None = Field(
        default=None,
        description="Video description text. Some sources return it as YouTube displays it, with long links shortened (https://colab.research.google.com/dri...) and YouTube or social links replaced by their titles; name `description` in requireFields to be served only by a source that returns every link intact.",
    )
    duration_ms: int = Field(
        alias="durationMs", description="Duration of the video in milliseconds."
    )
    id: str = Field(
        description="Unique identifier of the video. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(
        default=None, description="URL of the video thumbnail image."
    )
    is_short: bool | None = Field(
        default=None,
        alias="isShort",
        description="Whether the video is a YouTube Short. Absent when the source that answered does not report it; name isShort in requireFields to be served only by a source that does.",
    )
    keywords: list[str] | None = Field(
        default=None, description="Keywords the uploader tagged the video with."
    )
    likes: int = Field(description="Number of likes.")
    title: str = Field(
        description="Title of the video. Populated whenever the provider has data for the entity."
    )
    views: int = Field(description="Number of views.")


class YoutubeVideoCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[YoutubeVideoCommentsComment] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of comments, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class YoutubeVideoCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    author_avatar_url: str | None = Field(
        default=None,
        alias="authorAvatarUrl",
        description="URL of the comment author's avatar image.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="The comment author's YouTube channel ID.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the comment author's channel, tracking query parameters stripped.",
    )
    id: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    likes: int = Field(
        description="Number of likes on the comment. Some sources round large counts (291K instead of the exact figure); name `likes` in requireFields to be served only by a source that returns the exact count."
    )
    published_time: str = Field(
        alias="publishedTime",
        description="Populated whenever the provider has data for the entity.",
    )
    replies: int
    replies_continuation_token: str | None = Field(
        default=None,
        alias="repliesContinuationToken",
        description="Token for this comment's replies. Pass it as continuationToken to youtube.comment_replies. Absent when the comment has no replies or the serving source does not return one.",
    )
    text: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeVideoDownloadData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: int = Field(
        alias="durationSeconds",
        description="Length of the video in seconds, the figure the maximum charge is computed from.",
    )
    expires_utc: float = Field(
        alias="expiresUtc",
        description="UTC epoch timestamp in seconds (Unix time) after which videoUrl stops working. Multiply by 1000 for a JS Date in milliseconds.",
    )
    file_size_bytes: int = Field(
        alias="fileSizeBytes", description="Size of the MP4 file in bytes."
    )
    height: int = Field(
        description="Height in pixels of the video in the file, read from the file itself."
    )
    quality: str = Field(
        description="The quality of the file you got: the one you asked for, or the nearest one YouTube has in H.264 when it has no H.264 file at that quality."
    )
    video_url: str = Field(
        alias="videoUrl",
        description="Link to the MP4 file (H.264 video with AAC audio). It plays and downloads with no API key, until expiresUtc.",
    )
    width: int = Field(
        description="Width in pixels of the video in the file, read from the file itself. A vertical Short is narrower than it is tall."
    )


class YoutubeVideoMostReplayedData(BaseModel):
    model_config = ConfigDict(extra="allow")

    channel: str | None = Field(
        default=None,
        description="Name of the channel that published the video. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    curve: list[YoutubeVideoMostReplayedCurve] = Field(
        description="How often each part of the video is replayed, in playing order: YouTube splits the video into 100 equal parts. Empty when YouTube shows no curve for the video. Populated whenever the provider has data for the entity."
    )
    id: str = Field(
        description="YouTube video ID. Populated whenever the provider has data for the entity."
    )
    peaks: list[YoutubeVideoMostReplayedPeak] = Field(
        description='The parts YouTube marks as "Most replayed". Empty when YouTube marks none. Populated whenever the provider has data for the entity.'
    )
    title: str = Field(
        description="Title of the video. Populated whenever the provider has data for the entity."
    )
    views: int | None = Field(
        default=None,
        description="Number of views. Less watched videos often have no curve.",
    )


class YoutubeVideoMostReplayedCurve(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_ms: int = Field(
        alias="durationMs", description="Length of this part in milliseconds."
    )
    intensity: float = Field(
        description="How often this part is replayed compared with the rest of the same video, from 0 (least) to 1 (most). It is not a number of views and cannot be compared between videos. Range: 0 to 1."
    )
    start_ms: int = Field(
        alias="startMs",
        description="Where this part starts, in milliseconds from the start of the video.",
    )


class YoutubeVideoMostReplayedPeak(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    end_ms: int = Field(
        alias="endMs",
        description="Where the marked part ends, in milliseconds from the start of the video.",
    )
    peak_ms: int = Field(
        alias="peakMs",
        description='Where YouTube places the "Most replayed" label, in milliseconds from the start of the video.',
    )
    start_ms: int = Field(
        alias="startMs",
        description="Where the marked part starts, in milliseconds from the start of the video.",
    )


class YoutubeVideoSponsorsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    author_avatar_url: str | None = Field(
        default=None,
        alias="authorAvatarUrl",
        description="URL of the publishing channel's avatar image.",
    )
    author_handle: str | None = Field(
        default=None,
        alias="authorHandle",
        description="The publishing channel's @handle, without the leading @.",
    )
    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the publishing channel.",
    )
    author_name: str | None = Field(
        default=None,
        alias="authorName",
        description="Display name of the publishing channel.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the publishing channel, tracking query parameters stripped.",
    )
    detection_status: str = Field(
        alias="detectionStatus",
        description="Populated whenever the provider has data for the entity.",
    )
    is_paid_promotion: bool = Field(alias="isPaidPromotion")
    suspected_sponsors: list[YoutubeVideoSponsorsSuspectedSponsor] = Field(
        alias="suspectedSponsors"
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(default=None, description="Watch URL of the video.")
    video_id: str = Field(
        alias="videoId",
        description="Populated whenever the provider has data for the entity.",
    )


class YoutubeVideoSponsorsSuspectedSponsor(BaseModel):
    model_config = ConfigDict(extra="allow")

    confidence: str
    name: str
    website: str


class YoutubeVideoTranscriptData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    available_languages: list[YoutubeVideoTranscriptAvailableLanguage] | None = Field(
        default=None,
        alias="availableLanguages",
        description="Every transcript track YouTube lists for the video, uploaded and automatic, in the source's order. A language can appear twice, once uploaded and once automatic. Null when the source that answered does not report the list; name availableLanguages in requireFields to be served only by a source that does.",
    )
    is_auto_generated: bool | None = Field(
        default=None,
        alias="isAutoGenerated",
        description="Whether the returned transcript is YouTube's automatic speech recognition (true) or captions uploaded by the creator (false). Null when the source that answered does not report it; name isAutoGenerated in requireFields to be served only by a source that does.",
    )
    language: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    segments: list[YoutubeVideoTranscriptSegment] | None = Field(
        default=None,
        description="Timed transcript segments in source order when the serving lane supplies caption timing.",
    )
    transcript: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class YoutubeVideoTranscriptAvailableLanguage(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    is_auto_generated: bool | None = Field(
        default=None,
        alias="isAutoGenerated",
        description="Whether the track is automatic speech recognition (true) or uploaded captions (false). Null when the source that answered does not report it.",
    )
    language: str = Field(description="Language code of the track, e.g. en or pt-BR.")
    name: str | None = Field(
        default=None,
        description="YouTube's display name for the track, e.g. English (auto-generated). Null when the source that answered does not report it.",
    )


class YoutubeVideoTranscriptSegment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    duration_seconds: float = Field(
        alias="durationSeconds", description="Segment duration in seconds. Minimum: 0."
    )
    start_seconds: float = Field(
        alias="startSeconds", description="Segment start offset in seconds. Minimum: 0."
    )
    text: str = Field(description="Text of this transcript segment.")


class YoutubeVideoTranscriptFullData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_id: str | None = Field(
        default=None,
        alias="authorId",
        description="YouTube channel ID of the publishing channel.",
    )
    author_url: str | None = Field(
        default=None,
        alias="authorUrl",
        description="Canonical URL of the publishing channel, tracking query parameters stripped.",
    )
    category: str | None = Field(
        default=None,
        description='YouTube category the video is filed under, for example "Music". Only some sources report it; name it in requireFields to be served by one that does.',
    )
    channel: str | None = Field(
        default=None, description="Channel name that published the video."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Only some sources report it; name it in requireFields to be served by one that does.",
    )
    description: str | None = Field(
        default=None, description="Full video description text."
    )
    duration_seconds: float | None = Field(
        default=None,
        alias="durationSeconds",
        description="Video duration in seconds. Minimum: 0.",
    )
    image: str | None = Field(
        default=None, description="URL of the video thumbnail image."
    )
    is_ai_generated: bool | None = Field(
        default=None,
        alias="isAiGenerated",
        description="True when the words were recognized from the audio by the serving lane rather than read from any YouTube caption track, or null when the serving source does not say.",
    )
    is_auto_generated: bool = Field(
        alias="isAutoGenerated",
        description="True when YouTube generated the caption track by speech recognition rather than the creator supplying it. Automatic captions carry recognition errors, especially on names and jargon. Populated whenever the provider has data for the entity.",
    )
    keywords: list[str] | None = Field(
        default=None, description="Keywords the uploader tagged the video with."
    )
    language: str = Field(
        description='Caption language code (e.g. "en"). Populated whenever the provider has data for the entity.'
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes. Only some sources report it; name it in requireFields to be served by one that does.",
    )
    segments: list[YoutubeVideoTranscriptFullSegment] | None = Field(
        default=None,
        description="Timed transcript segments in playback order. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str | None = Field(default=None, description="Video title.")
    transcript: str = Field(
        description="Full transcript text, segments joined in playback order. Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(default=None, description="Watch URL of the video.")
    video_id: str | None = Field(
        default=None, alias="videoId", description="Unique identifier of the video."
    )
    views: int | None = Field(default=None, description="Number of views.")


class YoutubeVideoTranscriptFullSegment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    end_seconds: float = Field(
        alias="endSeconds", description="Segment end offset in seconds. Minimum: 0."
    )
    start_seconds: float = Field(
        alias="startSeconds", description="Segment start offset in seconds. Minimum: 0."
    )
    text: str = Field(description="Text of this transcript segment.")


class YoutubeNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def channel(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelInput],
    ) -> RunResult[YoutubeChannelData]:
        """YouTube Channel

        Fetch a YouTube channel's stats (subscribers, video count, total views,
        description) and the links on its About page, by handle or channel ID.

        Example:
            res = client.youtube.channel(handle="@mkbhd")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelData)

    def channel_community_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelCommunityPostsInput],
    ) -> RunResult[YoutubeChannelCommunityPostsData]:
        """YouTube Channel Community Posts

        List a YouTube channel's community posts by handle or channel ID with cursor
        pagination (text, likes, image, publish time).

        Example:
            res = client.youtube.channel_community_posts(handle="@MrBeast")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_community_posts", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelCommunityPostsData)

    def iter_channel_community_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelCommunityPostsInput],
    ) -> Paginator[YoutubeChannelCommunityPostsPost, YoutubeChannelCommunityPostsData]:
        """Iterate YouTube Channel Community Posts results, following pagination cursors.

        Yields validated `YoutubeChannelCommunityPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.channel_community_posts",
            dict(input),
            "posts",
            item_model=YoutubeChannelCommunityPostsPost,
            data_model=YoutubeChannelCommunityPostsData,
            bare=False,
            options=options,
        )

    def channel_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelContactInput],
    ) -> RunResult[YoutubeChannelContactData]:
        """YouTube Channel Contact Email

        Reveal the business inquiry email a YouTube creator publishes behind the
        channel's View email address button. YouTube gates that address behind a
        signed-in Google session and a CAPTCHA, so it is absent from the channel
        page a logged-out scraper reads. Each lookup runs on one source only and
        never moves to another: the cheapest source unless the call names one. An
        email found inside the call is charged that source's price, and a channel
        with no email is free. A lookup the source cannot answer yet takes minutes
        to hours: it is charged when the lookup starts, refunded automatically if no
        email is found within 48 hours, and the call returns a request id at once
        with a link that collects the answer later with no API key. A finished
        answer stays readable for 3 days after it is found, or for 24 hours when the
        account keeps no responses. Set `fresh` to true to have the address read
        from YouTube now instead of one a source already holds: that costs more per
        email found, and it runs only on the source that offers it.

        Example:
            res = client.youtube.channel_contact(handle="@mkbhd")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_contact", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelContactData)

    def channel_lives(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelLivesInput],
    ) -> RunResult[YoutubeChannelLivesData]:
        """YouTube Channel Live Streams

        List a YouTube channel's live and past-live streams by handle or channel ID
        with cursor pagination (title, views, length, publish time).

        Example:
            res = client.youtube.channel_lives(handle="@IShowSpeed")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_lives", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelLivesData)

    def iter_channel_lives(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelLivesInput],
    ) -> Paginator[YoutubeChannelLivesLive, YoutubeChannelLivesData]:
        """Iterate YouTube Channel Live Streams results, following pagination cursors.

        Yields validated `YoutubeChannelLivesLive` items from the `lives` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.channel_lives",
            dict(input),
            "lives",
            item_model=YoutubeChannelLivesLive,
            data_model=YoutubeChannelLivesData,
            bare=False,
            options=options,
        )

    def channel_playlists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelPlaylistsInput],
    ) -> RunResult[YoutubeChannelPlaylistsData]:
        """YouTube Channel Playlists

        List a YouTube channel's playlists by handle or channel ID with cursor
        pagination (title, video count, thumbnail).

        Example:
            res = client.youtube.channel_playlists(handle="@veritasium")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_playlists", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelPlaylistsData)

    def iter_channel_playlists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelPlaylistsInput],
    ) -> Paginator[YoutubeChannelPlaylistsPlaylist, YoutubeChannelPlaylistsData]:
        """Iterate YouTube Channel Playlists results, following pagination cursors.

        Yields validated `YoutubeChannelPlaylistsPlaylist` items from the `playlists` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.channel_playlists",
            dict(input),
            "playlists",
            item_model=YoutubeChannelPlaylistsPlaylist,
            data_model=YoutubeChannelPlaylistsData,
            bare=False,
            options=options,
        )

    def channel_public_email(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelPublicEmailInput],
    ) -> RunResult[YoutubeChannelPublicEmailData]:
        """YouTube Channel Public Email

        Get the email address a YouTube creator writes in the channel's public
        description, the text anyone can read on the About tab. It never returns the
        business email YouTube hides behind the View email address button;
        youtube.channel_contact reveals that one.

        Example:
            res = client.youtube.channel_public_email(handle="@mkbhd")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_public_email", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelPublicEmailData)

    def channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelSearchInput],
    ) -> RunResult[YoutubeChannelSearchData]:
        """YouTube Search Within Channel

        Search one YouTube channel's videos by keyword (title, views, length,
        publish time), by channel handle or channel ID.

        Example:
            res = client.youtube.channel_search(handle="@NASA", query="moon")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_search", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelSearchData)

    def iter_channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelSearchInput],
    ) -> Paginator[YoutubeChannelSearchVideo, YoutubeChannelSearchData]:
        """Iterate YouTube Search Within Channel results, following pagination cursors.

        Yields validated `YoutubeChannelSearchVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.channel_search",
            dict(input),
            "videos",
            item_model=YoutubeChannelSearchVideo,
            data_model=YoutubeChannelSearchData,
            bare=False,
            options=options,
        )

    def channel_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelShortsInput],
    ) -> RunResult[YoutubeChannelShortsData]:
        """YouTube Channel Shorts

        List a YouTube channel's Shorts by handle or channel ID with cursor
        pagination, views, and publish timestamps.

        Example:
            res = client.youtube.channel_shorts(handle="@zachking", sort="latest")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_shorts", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelShortsData)

    def iter_channel_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelShortsInput],
    ) -> Paginator[YoutubeChannelShortsShort, YoutubeChannelShortsData]:
        """Iterate YouTube Channel Shorts results, following pagination cursors.

        Yields validated `YoutubeChannelShortsShort` items from the `shorts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.channel_shorts",
            dict(input),
            "shorts",
            item_model=YoutubeChannelShortsShort,
            data_model=YoutubeChannelShortsData,
            bare=False,
            options=options,
        )

    def channel_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelVideosInput],
    ) -> RunResult[YoutubeChannelVideosData]:
        """YouTube Channel Videos

        List the regular videos on a YouTube channel's Videos tab by handle or
        channel ID, with cursor pagination (title, views, length, publish time).
        Shorts are not included; use youtube.channel_shorts for them and
        youtube.channel_lives for live streams.

        Example:
            res = client.youtube.channel_videos(handle="@mkbhd")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_videos", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelVideosData)

    def iter_channel_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelVideosInput],
    ) -> Paginator[YoutubeChannelVideosVideo, YoutubeChannelVideosData]:
        """Iterate YouTube Channel Videos results, following pagination cursors.

        Yields validated `YoutubeChannelVideosVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.channel_videos",
            dict(input),
            "videos",
            item_model=YoutubeChannelVideosVideo,
            data_model=YoutubeChannelVideosData,
            bare=False,
            options=options,
        )

    def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommentRepliesInput],
    ) -> RunResult[YoutubeCommentRepliesData]:
        """YouTube Comment Replies

        List replies to a YouTube comment using a continuation token with cursor
        pagination (text, author, likes, publish time).

        Example:
            res = client.youtube.comment_replies(continuationToken="Eg0SC1dMRGFTUS00aTBFGAYygwEaUBIaVWd3cEM3Q3Z4UTgzazVHYWNkQjRBYUFCQWciAggAKhhVQ2JsZnVXXzRyYWtJZjJoNmFxQU5lZkEyC1dMRGFTUS00aTBFQAFICoIBAggBQi9jb21tZW50LXJlcGxpZXMtaXRlbS1VZ3dwQzdDdnhRODNrNUdhY2RCNEFhQUJBZw==")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.comment_replies", dict(input), options
        )
        return parse_run_result(raw, YoutubeCommentRepliesData)

    def community_post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommunityPostInput],
    ) -> RunResult[YoutubeCommunityPostData]:
        """YouTube Community Post

        Fetch a single YouTube community post by URL (text, images, channel, publish
        time).

        Example:
            res = client.youtube.community_post(url="https://www.youtube.com/post/Ugkx1LonSRBBUqASv-J8j9_FesxwlMAhT3_e")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.community_post", dict(input), options
        )
        return parse_run_result(raw, YoutubeCommunityPostData)

    def community_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommunityPostCommentsInput],
    ) -> RunResult[YoutubeCommunityPostCommentsData]:
        """YouTube Community Post Comments

        List the comments on a YouTube community post by post URL (text, author,
        likes, replies, time).

        Example:
            res = client.youtube.community_post_comments(url="https://www.youtube.com/post/Ugkx2lkCYp85jak0n5z7-bq_4ug2Rntk9iWT")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.community_post_comments", dict(input), options
        )
        return parse_run_result(raw, YoutubeCommunityPostCommentsData)

    def iter_community_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommunityPostCommentsInput],
    ) -> Paginator[
        YoutubeCommunityPostCommentsComment, YoutubeCommunityPostCommentsData
    ]:
        """Iterate YouTube Community Post Comments results, following pagination cursors.

        Yields validated `YoutubeCommunityPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.community_post_comments",
            dict(input),
            "comments",
            item_model=YoutubeCommunityPostCommentsComment,
            data_model=YoutubeCommunityPostCommentsData,
            bare=False,
            options=options,
        )

    def playlist(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubePlaylistInput],
    ) -> RunResult[YoutubePlaylistData]:
        """YouTube Playlist

        List every video in a YouTube playlist (title, length, and channel per video
        plus playlist owner and totals).

        Example:
            res = client.youtube.playlist(playlistId="PLSQl0a2vh4HAIu1ZvUEjn1xWBBa7RPQFL")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.playlist", dict(input), options
        )
        return parse_run_result(raw, YoutubePlaylistData)

    def iter_playlist(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubePlaylistInput],
    ) -> Paginator[YoutubePlaylistVideo, YoutubePlaylistData]:
        """Iterate YouTube Playlist results, following pagination cursors.

        Yields validated `YoutubePlaylistVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.playlist",
            dict(input),
            "videos",
            item_model=YoutubePlaylistVideo,
            data_model=YoutubePlaylistData,
            bare=False,
            options=options,
        )

    def related_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeRelatedVideosInput],
    ) -> RunResult[YoutubeRelatedVideosData]:
        """YouTube Related Videos

        List the videos YouTube recommends for a video or Short URL, in YouTube's
        order. Results exclude the separate Shorts shelf.

        Example:
            res = client.youtube.related_videos(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.related_videos", dict(input), options
        )
        return parse_run_result(raw, YoutubeRelatedVideosData)

    def iter_related_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeRelatedVideosInput],
    ) -> Paginator[YoutubeRelatedVideosVideo, YoutubeRelatedVideosData]:
        """Iterate YouTube Related Videos results, following pagination cursors.

        Yields validated `YoutubeRelatedVideosVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.related_videos",
            dict(input),
            "videos",
            item_model=YoutubeRelatedVideosVideo,
            data_model=YoutubeRelatedVideosData,
            bare=False,
            options=options,
        )

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchInput],
    ) -> RunResult[YoutubeSearchData]:
        """YouTube Search

        Search YouTube and get matching videos (title, channel, views, length,
        publish time) as normalized JSON.

        Example:
            res = client.youtube.search(query="how to cook rice")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchInput],
    ) -> Paginator[YoutubeSearchVideo, YoutubeSearchData]:
        """Iterate YouTube Search results, following pagination cursors.

        Yields validated `YoutubeSearchVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.search",
            dict(input),
            "videos",
            item_model=YoutubeSearchVideo,
            data_model=YoutubeSearchData,
            bare=False,
            options=options,
        )

    def search_channels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchChannelsInput],
    ) -> RunResult[YoutubeSearchChannelsData]:
        """YouTube Channel Search

        Search YouTube channels by keyword: channel ID, name, handle, description,
        subscriber count and avatar.

        Example:
            res = client.youtube.search_channels(query="minecraft")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_channels", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchChannelsData)

    def iter_search_channels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchChannelsInput],
    ) -> Paginator[YoutubeSearchChannelsChannel, YoutubeSearchChannelsData]:
        """Iterate YouTube Channel Search results, following pagination cursors.

        Yields validated `YoutubeSearchChannelsChannel` items from the `channels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.search_channels",
            dict(input),
            "channels",
            item_model=YoutubeSearchChannelsChannel,
            data_model=YoutubeSearchChannelsData,
            bare=False,
            options=options,
        )

    def search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchHashtagInput],
    ) -> RunResult[YoutubeSearchHashtagData]:
        """YouTube Hashtag Search

        Search YouTube videos by hashtag with cursor pagination (title, channel,
        views, length, publish time).

        Example:
            res = client.youtube.search_hashtag(hashtag="nasa")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_hashtag", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchHashtagData)

    def iter_search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchHashtagInput],
    ) -> Paginator[YoutubeSearchHashtagVideo, YoutubeSearchHashtagData]:
        """Iterate YouTube Hashtag Search results, following pagination cursors.

        Yields validated `YoutubeSearchHashtagVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.search_hashtag",
            dict(input),
            "videos",
            item_model=YoutubeSearchHashtagVideo,
            data_model=YoutubeSearchHashtagData,
            bare=False,
            options=options,
        )

    def search_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchShortsInput],
    ) -> RunResult[YoutubeSearchShortsData]:
        """YouTube Shorts Search

        Search YouTube Shorts by keyword and get matching Shorts (title, views, URL)
        with cursor pagination as normalized JSON.

        Example:
            res = client.youtube.search_shorts(query="cats")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_shorts", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchShortsData)

    def iter_search_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchShortsInput],
    ) -> Paginator[YoutubeSearchShortsShort, YoutubeSearchShortsData]:
        """Iterate YouTube Shorts Search results, following pagination cursors.

        Yields validated `YoutubeSearchShortsShort` items from the `shorts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.search_shorts",
            dict(input),
            "shorts",
            item_model=YoutubeSearchShortsShort,
            data_model=YoutubeSearchShortsData,
            bare=False,
            options=options,
        )

    def search_suggestions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchSuggestionsInput],
    ) -> RunResult[YoutubeSearchSuggestionsData]:
        """YouTube Search Suggestions

        Get the search suggestions YouTube shows as you type a query, for keyword
        research.

        Example:
            res = client.youtube.search_suggestions(query="minecraft")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_suggestions", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchSuggestionsData)

    def trending_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeTrendingShortsInput],
    ) -> RunResult[YoutubeTrendingShortsData]:
        """YouTube Trending Shorts

        List currently trending YouTube Shorts (title, channel, views, likes,
        duration).

        Example:
            res = client.youtube.trending_shorts()
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.trending_shorts", dict(input), options
        )
        return parse_run_result(raw, YoutubeTrendingShortsData)

    def video(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoInput],
    ) -> RunResult[YoutubeVideoData]:
        """YouTube Video

        Fetch a YouTube video or Short's metadata (title, channel, views, likes,
        duration, publish date) by URL or ID.

        Example:
            res = client.youtube.video(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoData)

    def video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoCommentsInput],
    ) -> RunResult[YoutubeVideoCommentsData]:
        """YouTube Video Comments

        List the comments on a YouTube video or Short by URL with cursor pagination
        (text, author, likes, reply count).

        Example:
            res = client.youtube.video_comments(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_comments", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoCommentsData)

    def iter_video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoCommentsInput],
    ) -> Paginator[YoutubeVideoCommentsComment, YoutubeVideoCommentsData]:
        """Iterate YouTube Video Comments results, following pagination cursors.

        Yields validated `YoutubeVideoCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "youtube.video_comments",
            dict(input),
            "comments",
            item_model=YoutubeVideoCommentsComment,
            data_model=YoutubeVideoCommentsData,
            bare=False,
            options=options,
        )

    def video_download(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoDownloadInput],
    ) -> RunResult[YoutubeVideoDownloadData]:
        """YouTube Video Download

        Download one YouTube video or Short as an MP4 file (H.264 video with AAC
        audio) at the quality you choose, 360p, 480p, 720p or 1080p, and get a link
        to the file that works with no API key for 3 days. When YouTube has no H.264
        file of the video at that quality, you get the nearest quality it has, which
        can be higher or lower; quality, width and height in the answer report what
        you got. Videos an hour long work. The price is a small amount per call plus
        an amount per GB of the file you get, never more than a maximum per minute
        of video at the quality you choose, metered by the second on the video's
        length plus one second. The video's length is looked up first, so the call
        is refused with no charge when its maximum is more than your maxCost, and a
        live stream or a premiere that has not aired yet is refused with no charge
        too. A download takes from a few seconds to a few minutes, so the call
        returns a request id with a link that collects the file when it is ready.

        Example:
            res = client.youtube.video_download(quality="360p", url="https://www.youtube.com/shorts/_ak28Nr7JAU")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_download", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoDownloadData)

    def video_most_replayed(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoMostReplayedInput],
    ) -> RunResult[YoutubeVideoMostReplayedData]:
        """YouTube Most Replayed

        Get the parts of a YouTube video people watch again: the "most replayed"
        curve above the progress bar and its marked peaks. Less watched videos often
        have no curve.

        Example:
            res = client.youtube.video_most_replayed(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_most_replayed", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoMostReplayedData)

    def video_sponsors(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoSponsorsInput],
    ) -> RunResult[YoutubeVideoSponsorsData]:
        """YouTube Video Sponsors

        Detect suspected sponsors and paid promotions in a YouTube video by URL
        (sponsor names, websites, confidence).

        Example:
            res = client.youtube.video_sponsors(url="https://www.youtube.com/watch?v=AVO0ifle-OU")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_sponsors", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoSponsorsData)

    def video_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoTranscriptInput],
    ) -> RunResult[YoutubeVideoTranscriptData]:
        """YouTube Video Transcript

        Get a YouTube transcript: the captions or subtitles of a YouTube video or
        Short, by URL or video ID.

        Example:
            res = client.youtube.video_transcript(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_transcript", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoTranscriptData)

    def video_transcript_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoTranscriptFullInput],
    ) -> RunResult[YoutubeVideoTranscriptFullData]:
        """YouTube Video Transcript (Provenance)

        Get a YouTube transcript with timestamps: timed caption segments for a video
        or Short, and whether they are creator-written or auto-generated.

        Example:
            res = client.youtube.video_transcript_full(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_transcript_full", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoTranscriptFullData)


class AsyncYoutubeNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def channel(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelInput],
    ) -> RunResult[YoutubeChannelData]:
        """YouTube Channel

        Fetch a YouTube channel's stats (subscribers, video count, total views,
        description) and the links on its About page, by handle or channel ID.

        Example:
            res = client.youtube.channel(handle="@mkbhd")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelData)

    async def channel_community_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelCommunityPostsInput],
    ) -> RunResult[YoutubeChannelCommunityPostsData]:
        """YouTube Channel Community Posts

        List a YouTube channel's community posts by handle or channel ID with cursor
        pagination (text, likes, image, publish time).

        Example:
            res = client.youtube.channel_community_posts(handle="@MrBeast")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_community_posts", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelCommunityPostsData)

    def iter_channel_community_posts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelCommunityPostsInput],
    ) -> AsyncPaginator[
        YoutubeChannelCommunityPostsPost, YoutubeChannelCommunityPostsData
    ]:
        """Iterate YouTube Channel Community Posts results, following pagination cursors.

        Yields validated `YoutubeChannelCommunityPostsPost` items from the `posts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.channel_community_posts",
            dict(input),
            "posts",
            item_model=YoutubeChannelCommunityPostsPost,
            data_model=YoutubeChannelCommunityPostsData,
            bare=False,
            options=options,
        )

    async def channel_contact(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelContactInput],
    ) -> RunResult[YoutubeChannelContactData]:
        """YouTube Channel Contact Email

        Reveal the business inquiry email a YouTube creator publishes behind the
        channel's View email address button. YouTube gates that address behind a
        signed-in Google session and a CAPTCHA, so it is absent from the channel
        page a logged-out scraper reads. Each lookup runs on one source only and
        never moves to another: the cheapest source unless the call names one. An
        email found inside the call is charged that source's price, and a channel
        with no email is free. A lookup the source cannot answer yet takes minutes
        to hours: it is charged when the lookup starts, refunded automatically if no
        email is found within 48 hours, and the call returns a request id at once
        with a link that collects the answer later with no API key. A finished
        answer stays readable for 3 days after it is found, or for 24 hours when the
        account keeps no responses. Set `fresh` to true to have the address read
        from YouTube now instead of one a source already holds: that costs more per
        email found, and it runs only on the source that offers it.

        Example:
            res = client.youtube.channel_contact(handle="@mkbhd")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_contact", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelContactData)

    async def channel_lives(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelLivesInput],
    ) -> RunResult[YoutubeChannelLivesData]:
        """YouTube Channel Live Streams

        List a YouTube channel's live and past-live streams by handle or channel ID
        with cursor pagination (title, views, length, publish time).

        Example:
            res = client.youtube.channel_lives(handle="@IShowSpeed")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_lives", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelLivesData)

    def iter_channel_lives(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelLivesInput],
    ) -> AsyncPaginator[YoutubeChannelLivesLive, YoutubeChannelLivesData]:
        """Iterate YouTube Channel Live Streams results, following pagination cursors.

        Yields validated `YoutubeChannelLivesLive` items from the `lives` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.channel_lives",
            dict(input),
            "lives",
            item_model=YoutubeChannelLivesLive,
            data_model=YoutubeChannelLivesData,
            bare=False,
            options=options,
        )

    async def channel_playlists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelPlaylistsInput],
    ) -> RunResult[YoutubeChannelPlaylistsData]:
        """YouTube Channel Playlists

        List a YouTube channel's playlists by handle or channel ID with cursor
        pagination (title, video count, thumbnail).

        Example:
            res = client.youtube.channel_playlists(handle="@veritasium")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_playlists", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelPlaylistsData)

    def iter_channel_playlists(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelPlaylistsInput],
    ) -> AsyncPaginator[YoutubeChannelPlaylistsPlaylist, YoutubeChannelPlaylistsData]:
        """Iterate YouTube Channel Playlists results, following pagination cursors.

        Yields validated `YoutubeChannelPlaylistsPlaylist` items from the `playlists` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.channel_playlists",
            dict(input),
            "playlists",
            item_model=YoutubeChannelPlaylistsPlaylist,
            data_model=YoutubeChannelPlaylistsData,
            bare=False,
            options=options,
        )

    async def channel_public_email(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelPublicEmailInput],
    ) -> RunResult[YoutubeChannelPublicEmailData]:
        """YouTube Channel Public Email

        Get the email address a YouTube creator writes in the channel's public
        description, the text anyone can read on the About tab. It never returns the
        business email YouTube hides behind the View email address button;
        youtube.channel_contact reveals that one.

        Example:
            res = client.youtube.channel_public_email(handle="@mkbhd")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_public_email", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelPublicEmailData)

    async def channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelSearchInput],
    ) -> RunResult[YoutubeChannelSearchData]:
        """YouTube Search Within Channel

        Search one YouTube channel's videos by keyword (title, views, length,
        publish time), by channel handle or channel ID.

        Example:
            res = client.youtube.channel_search(handle="@NASA", query="moon")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_search", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelSearchData)

    def iter_channel_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelSearchInput],
    ) -> AsyncPaginator[YoutubeChannelSearchVideo, YoutubeChannelSearchData]:
        """Iterate YouTube Search Within Channel results, following pagination cursors.

        Yields validated `YoutubeChannelSearchVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.channel_search",
            dict(input),
            "videos",
            item_model=YoutubeChannelSearchVideo,
            data_model=YoutubeChannelSearchData,
            bare=False,
            options=options,
        )

    async def channel_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelShortsInput],
    ) -> RunResult[YoutubeChannelShortsData]:
        """YouTube Channel Shorts

        List a YouTube channel's Shorts by handle or channel ID with cursor
        pagination, views, and publish timestamps.

        Example:
            res = client.youtube.channel_shorts(handle="@zachking", sort="latest")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_shorts", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelShortsData)

    def iter_channel_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelShortsInput],
    ) -> AsyncPaginator[YoutubeChannelShortsShort, YoutubeChannelShortsData]:
        """Iterate YouTube Channel Shorts results, following pagination cursors.

        Yields validated `YoutubeChannelShortsShort` items from the `shorts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.channel_shorts",
            dict(input),
            "shorts",
            item_model=YoutubeChannelShortsShort,
            data_model=YoutubeChannelShortsData,
            bare=False,
            options=options,
        )

    async def channel_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelVideosInput],
    ) -> RunResult[YoutubeChannelVideosData]:
        """YouTube Channel Videos

        List the regular videos on a YouTube channel's Videos tab by handle or
        channel ID, with cursor pagination (title, views, length, publish time).
        Shorts are not included; use youtube.channel_shorts for them and
        youtube.channel_lives for live streams.

        Example:
            res = client.youtube.channel_videos(handle="@mkbhd")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.channel_videos", dict(input), options
        )
        return parse_run_result(raw, YoutubeChannelVideosData)

    def iter_channel_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeChannelVideosInput],
    ) -> AsyncPaginator[YoutubeChannelVideosVideo, YoutubeChannelVideosData]:
        """Iterate YouTube Channel Videos results, following pagination cursors.

        Yields validated `YoutubeChannelVideosVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.channel_videos",
            dict(input),
            "videos",
            item_model=YoutubeChannelVideosVideo,
            data_model=YoutubeChannelVideosData,
            bare=False,
            options=options,
        )

    async def comment_replies(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommentRepliesInput],
    ) -> RunResult[YoutubeCommentRepliesData]:
        """YouTube Comment Replies

        List replies to a YouTube comment using a continuation token with cursor
        pagination (text, author, likes, publish time).

        Example:
            res = client.youtube.comment_replies(continuationToken="Eg0SC1dMRGFTUS00aTBFGAYygwEaUBIaVWd3cEM3Q3Z4UTgzazVHYWNkQjRBYUFCQWciAggAKhhVQ2JsZnVXXzRyYWtJZjJoNmFxQU5lZkEyC1dMRGFTUS00aTBFQAFICoIBAggBQi9jb21tZW50LXJlcGxpZXMtaXRlbS1VZ3dwQzdDdnhRODNrNUdhY2RCNEFhQUJBZw==")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.comment_replies", dict(input), options
        )
        return parse_run_result(raw, YoutubeCommentRepliesData)

    async def community_post(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommunityPostInput],
    ) -> RunResult[YoutubeCommunityPostData]:
        """YouTube Community Post

        Fetch a single YouTube community post by URL (text, images, channel, publish
        time).

        Example:
            res = client.youtube.community_post(url="https://www.youtube.com/post/Ugkx1LonSRBBUqASv-J8j9_FesxwlMAhT3_e")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.community_post", dict(input), options
        )
        return parse_run_result(raw, YoutubeCommunityPostData)

    async def community_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommunityPostCommentsInput],
    ) -> RunResult[YoutubeCommunityPostCommentsData]:
        """YouTube Community Post Comments

        List the comments on a YouTube community post by post URL (text, author,
        likes, replies, time).

        Example:
            res = client.youtube.community_post_comments(url="https://www.youtube.com/post/Ugkx2lkCYp85jak0n5z7-bq_4ug2Rntk9iWT")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.community_post_comments", dict(input), options
        )
        return parse_run_result(raw, YoutubeCommunityPostCommentsData)

    def iter_community_post_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeCommunityPostCommentsInput],
    ) -> AsyncPaginator[
        YoutubeCommunityPostCommentsComment, YoutubeCommunityPostCommentsData
    ]:
        """Iterate YouTube Community Post Comments results, following pagination cursors.

        Yields validated `YoutubeCommunityPostCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.community_post_comments",
            dict(input),
            "comments",
            item_model=YoutubeCommunityPostCommentsComment,
            data_model=YoutubeCommunityPostCommentsData,
            bare=False,
            options=options,
        )

    async def playlist(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubePlaylistInput],
    ) -> RunResult[YoutubePlaylistData]:
        """YouTube Playlist

        List every video in a YouTube playlist (title, length, and channel per video
        plus playlist owner and totals).

        Example:
            res = client.youtube.playlist(playlistId="PLSQl0a2vh4HAIu1ZvUEjn1xWBBa7RPQFL")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.playlist", dict(input), options
        )
        return parse_run_result(raw, YoutubePlaylistData)

    def iter_playlist(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubePlaylistInput],
    ) -> AsyncPaginator[YoutubePlaylistVideo, YoutubePlaylistData]:
        """Iterate YouTube Playlist results, following pagination cursors.

        Yields validated `YoutubePlaylistVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.playlist",
            dict(input),
            "videos",
            item_model=YoutubePlaylistVideo,
            data_model=YoutubePlaylistData,
            bare=False,
            options=options,
        )

    async def related_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeRelatedVideosInput],
    ) -> RunResult[YoutubeRelatedVideosData]:
        """YouTube Related Videos

        List the videos YouTube recommends for a video or Short URL, in YouTube's
        order. Results exclude the separate Shorts shelf.

        Example:
            res = client.youtube.related_videos(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.related_videos", dict(input), options
        )
        return parse_run_result(raw, YoutubeRelatedVideosData)

    def iter_related_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeRelatedVideosInput],
    ) -> AsyncPaginator[YoutubeRelatedVideosVideo, YoutubeRelatedVideosData]:
        """Iterate YouTube Related Videos results, following pagination cursors.

        Yields validated `YoutubeRelatedVideosVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.related_videos",
            dict(input),
            "videos",
            item_model=YoutubeRelatedVideosVideo,
            data_model=YoutubeRelatedVideosData,
            bare=False,
            options=options,
        )

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchInput],
    ) -> RunResult[YoutubeSearchData]:
        """YouTube Search

        Search YouTube and get matching videos (title, channel, views, length,
        publish time) as normalized JSON.

        Example:
            res = client.youtube.search(query="how to cook rice")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchInput],
    ) -> AsyncPaginator[YoutubeSearchVideo, YoutubeSearchData]:
        """Iterate YouTube Search results, following pagination cursors.

        Yields validated `YoutubeSearchVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.search",
            dict(input),
            "videos",
            item_model=YoutubeSearchVideo,
            data_model=YoutubeSearchData,
            bare=False,
            options=options,
        )

    async def search_channels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchChannelsInput],
    ) -> RunResult[YoutubeSearchChannelsData]:
        """YouTube Channel Search

        Search YouTube channels by keyword: channel ID, name, handle, description,
        subscriber count and avatar.

        Example:
            res = client.youtube.search_channels(query="minecraft")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_channels", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchChannelsData)

    def iter_search_channels(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchChannelsInput],
    ) -> AsyncPaginator[YoutubeSearchChannelsChannel, YoutubeSearchChannelsData]:
        """Iterate YouTube Channel Search results, following pagination cursors.

        Yields validated `YoutubeSearchChannelsChannel` items from the `channels` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.search_channels",
            dict(input),
            "channels",
            item_model=YoutubeSearchChannelsChannel,
            data_model=YoutubeSearchChannelsData,
            bare=False,
            options=options,
        )

    async def search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchHashtagInput],
    ) -> RunResult[YoutubeSearchHashtagData]:
        """YouTube Hashtag Search

        Search YouTube videos by hashtag with cursor pagination (title, channel,
        views, length, publish time).

        Example:
            res = client.youtube.search_hashtag(hashtag="nasa")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_hashtag", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchHashtagData)

    def iter_search_hashtag(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchHashtagInput],
    ) -> AsyncPaginator[YoutubeSearchHashtagVideo, YoutubeSearchHashtagData]:
        """Iterate YouTube Hashtag Search results, following pagination cursors.

        Yields validated `YoutubeSearchHashtagVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.search_hashtag",
            dict(input),
            "videos",
            item_model=YoutubeSearchHashtagVideo,
            data_model=YoutubeSearchHashtagData,
            bare=False,
            options=options,
        )

    async def search_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchShortsInput],
    ) -> RunResult[YoutubeSearchShortsData]:
        """YouTube Shorts Search

        Search YouTube Shorts by keyword and get matching Shorts (title, views, URL)
        with cursor pagination as normalized JSON.

        Example:
            res = client.youtube.search_shorts(query="cats")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_shorts", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchShortsData)

    def iter_search_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchShortsInput],
    ) -> AsyncPaginator[YoutubeSearchShortsShort, YoutubeSearchShortsData]:
        """Iterate YouTube Shorts Search results, following pagination cursors.

        Yields validated `YoutubeSearchShortsShort` items from the `shorts` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.search_shorts",
            dict(input),
            "shorts",
            item_model=YoutubeSearchShortsShort,
            data_model=YoutubeSearchShortsData,
            bare=False,
            options=options,
        )

    async def search_suggestions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeSearchSuggestionsInput],
    ) -> RunResult[YoutubeSearchSuggestionsData]:
        """YouTube Search Suggestions

        Get the search suggestions YouTube shows as you type a query, for keyword
        research.

        Example:
            res = client.youtube.search_suggestions(query="minecraft")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.search_suggestions", dict(input), options
        )
        return parse_run_result(raw, YoutubeSearchSuggestionsData)

    async def trending_shorts(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeTrendingShortsInput],
    ) -> RunResult[YoutubeTrendingShortsData]:
        """YouTube Trending Shorts

        List currently trending YouTube Shorts (title, channel, views, likes,
        duration).

        Example:
            res = client.youtube.trending_shorts()
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.trending_shorts", dict(input), options
        )
        return parse_run_result(raw, YoutubeTrendingShortsData)

    async def video(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoInput],
    ) -> RunResult[YoutubeVideoData]:
        """YouTube Video

        Fetch a YouTube video or Short's metadata (title, channel, views, likes,
        duration, publish date) by URL or ID.

        Example:
            res = client.youtube.video(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoData)

    async def video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoCommentsInput],
    ) -> RunResult[YoutubeVideoCommentsData]:
        """YouTube Video Comments

        List the comments on a YouTube video or Short by URL with cursor pagination
        (text, author, likes, reply count).

        Example:
            res = client.youtube.video_comments(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_comments", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoCommentsData)

    def iter_video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoCommentsInput],
    ) -> AsyncPaginator[YoutubeVideoCommentsComment, YoutubeVideoCommentsData]:
        """Iterate YouTube Video Comments results, following pagination cursors.

        Yields validated `YoutubeVideoCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "youtube.video_comments",
            dict(input),
            "comments",
            item_model=YoutubeVideoCommentsComment,
            data_model=YoutubeVideoCommentsData,
            bare=False,
            options=options,
        )

    async def video_download(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoDownloadInput],
    ) -> RunResult[YoutubeVideoDownloadData]:
        """YouTube Video Download

        Download one YouTube video or Short as an MP4 file (H.264 video with AAC
        audio) at the quality you choose, 360p, 480p, 720p or 1080p, and get a link
        to the file that works with no API key for 3 days. When YouTube has no H.264
        file of the video at that quality, you get the nearest quality it has, which
        can be higher or lower; quality, width and height in the answer report what
        you got. Videos an hour long work. The price is a small amount per call plus
        an amount per GB of the file you get, never more than a maximum per minute
        of video at the quality you choose, metered by the second on the video's
        length plus one second. The video's length is looked up first, so the call
        is refused with no charge when its maximum is more than your maxCost, and a
        live stream or a premiere that has not aired yet is refused with no charge
        too. A download takes from a few seconds to a few minutes, so the call
        returns a request id with a link that collects the file when it is ready.

        Example:
            res = client.youtube.video_download(quality="360p", url="https://www.youtube.com/shorts/_ak28Nr7JAU")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_download", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoDownloadData)

    async def video_most_replayed(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoMostReplayedInput],
    ) -> RunResult[YoutubeVideoMostReplayedData]:
        """YouTube Most Replayed

        Get the parts of a YouTube video people watch again: the "most replayed"
        curve above the progress bar and its marked peaks. Less watched videos often
        have no curve.

        Example:
            res = client.youtube.video_most_replayed(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_most_replayed", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoMostReplayedData)

    async def video_sponsors(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoSponsorsInput],
    ) -> RunResult[YoutubeVideoSponsorsData]:
        """YouTube Video Sponsors

        Detect suspected sponsors and paid promotions in a YouTube video by URL
        (sponsor names, websites, confidence).

        Example:
            res = client.youtube.video_sponsors(url="https://www.youtube.com/watch?v=AVO0ifle-OU")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_sponsors", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoSponsorsData)

    async def video_transcript(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoTranscriptInput],
    ) -> RunResult[YoutubeVideoTranscriptData]:
        """YouTube Video Transcript

        Get a YouTube transcript: the captions or subtitles of a YouTube video or
        Short, by URL or video ID.

        Example:
            res = client.youtube.video_transcript(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_transcript", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoTranscriptData)

    async def video_transcript_full(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YoutubeVideoTranscriptFullInput],
    ) -> RunResult[YoutubeVideoTranscriptFullData]:
        """YouTube Video Transcript (Provenance)

        Get a YouTube transcript with timestamps: timed caption segments for a video
        or Short, and whether they are creator-written or auto-generated.

        Example:
            res = client.youtube.video_transcript_full(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "youtube.video_transcript_full", dict(input), options
        )
        return parse_run_result(raw, YoutubeVideoTranscriptFullData)
