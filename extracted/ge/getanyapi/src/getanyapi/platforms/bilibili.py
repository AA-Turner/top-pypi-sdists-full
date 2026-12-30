# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the bilibili platform."""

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


class BilibiliProfileInput(TypedDict, total=False):
    """Input for Bilibili Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[list[Literal["likes", "videos"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `likes`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: Required[str]
    """Bilibili user id (mid), the number in https://space.bilibili.com/<mid>."""


class BilibiliSearchInput(TypedDict, total=False):
    """Input for Bilibili Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination cursor: pass the previous response's nextCursor; omit for the first page."""
    duration: NotRequired[Literal["any", "under-10m", "10-30m", "30-60m", "over-60m"]]
    """Video length filter: any, under 10 minutes, 10 to 30, 30 to 60, or over 60 minutes. Default: any."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword to search Bilibili videos for, in Chinese or any other language."""
    requireFields: NotRequired[
        list[Literal["aid", "authorImage", "category", "description", "likes"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `aid`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a video that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    sort: NotRequired[
        Literal["relevance", "newest", "most-viewed", "most-commented", "most-saved"]
    ]
    """Result order: relevance (Bilibili's default ranking), newest, most-viewed, most-commented, or most-saved (most favorited). Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class BilibiliUserVideosInput(TypedDict, total=False):
    """Input for Bilibili User Videos."""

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
    requireFields: NotRequired[
        list[
            Literal[
                "aid",
                "authorUserId",
                "category",
                "comments",
                "description",
                "likes",
                "nextCursor",
                "saves",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `aid`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a video that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    userId: Required[str]
    """Bilibili user id (mid), the number in https://space.bilibili.com/<mid>."""


class BilibiliVideoInput(TypedDict, total=False):
    """Input for Bilibili Video."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    requireFields: NotRequired[
        list[Literal["aid", "authorImage", "height", "tags", "width"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `aid`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a video that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Bilibili video URL carrying its BV id (https://www.bilibili.com/video/BV1...), or the bare BV id. A b23.tv short link or an av-number URL is refused as invalid input."""


class BilibiliVideoCommentsInput(TypedDict, total=False):
    """Input for Bilibili Video Comments."""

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
    requireFields: NotRequired[list[Literal["authorImage"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `authorImage`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a comment that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """Bilibili video URL carrying its BV id (https://www.bilibili.com/video/BV1...), or the bare BV id. A b23.tv short link or an av-number URL is refused as invalid input."""


class BilibiliProfileData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bio: str | None = Field(default=None, description="Profile signature (bio).")
    followers: int = Field(
        description="Follower count. Populated whenever the provider has data for the entity."
    )
    following: int = Field(description="Following count.")
    image: str = Field(
        description="Avatar image URL. Populated whenever the provider has data for the entity."
    )
    level: int = Field(description="Bilibili account level, 0 to 6.")
    likes: int | None = Field(
        default=None,
        description="Total likes received across videos, posts and articles, or null when the serving source does not report it.",
    )
    name: str = Field(
        description="Display name. Populated whenever the provider has data for the entity."
    )
    profile_url: str = Field(
        alias="profileUrl",
        description="Canonical URL of the Bilibili profile. Populated whenever the provider has data for the entity.",
    )
    user_id: str = Field(
        alias="userId",
        description="Bilibili user id (mid). Populated whenever the provider has data for the entity.",
    )
    verified: bool = Field(
        description="Whether the account carries Bilibili's personal or organization verification."
    )
    verified_reason: str | None = Field(
        default=None,
        alias="verifiedReason",
        description="Verification title shown on the profile.",
    )
    videos: int | None = Field(
        default=None,
        description="Number of published videos, or null when the serving source does not report it.",
    )


class BilibiliSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    videos: list[BilibiliSearchVideo] = Field(
        description="Matching Bilibili videos. Populated whenever the provider has data for the entity."
    )


class BilibiliSearchVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    aid: str | None = Field(
        default=None,
        description="Numeric av id of the video, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Uploader avatar image URL, or null when the serving source does not report it.",
    )
    author_name: str = Field(
        alias="authorName",
        description="Uploader display name. Populated whenever the provider has data for the entity.",
    )
    author_user_id: str = Field(
        alias="authorUserId",
        description="Uploader user id (mid). Populated whenever the provider has data for the entity.",
    )
    category: str | None = Field(
        default=None,
        description="Bilibili category name, or null when the serving source does not report it.",
    )
    comments: int = Field(
        description="Comment count. Populated whenever the provider has data for the entity."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    danmaku: int = Field(
        description="Danmaku (on-screen bullet comment) count. Populated whenever the provider has data for the entity."
    )
    description: str | None = Field(
        default=None,
        description="Video description, or null when the serving source does not report it.",
    )
    duration_seconds: int = Field(
        alias="durationSeconds",
        description="Video duration in seconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="BV id of the video. Populated whenever the provider has data for the entity."
    )
    image: str = Field(
        description="Video cover image URL. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None,
        description="Like count, or null when the serving source does not report it.",
    )
    saves: int = Field(
        description="Favorite (saved) count. Populated whenever the provider has data for the entity."
    )
    tags: list[str] | None = Field(default=None, description="Tags on the video.")
    title: str = Field(
        description="Video title as plain text. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical Bilibili video URL. Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description="Play count. Populated whenever the provider has data for the entity."
    )


class BilibiliUserVideosData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of videos, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    videos: list[BilibiliUserVideosVideo] = Field(
        description="The creator's uploaded videos, newest first. Populated whenever the provider has data for the entity."
    )


class BilibiliUserVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    aid: str | None = Field(
        default=None,
        description="Numeric av id of the video, or null when the serving source does not report it.",
    )
    author_name: str = Field(
        alias="authorName",
        description="Uploader display name. Populated whenever the provider has data for the entity.",
    )
    author_user_id: str | None = Field(
        default=None,
        alias="authorUserId",
        description="Uploader user id (mid), or null when the serving source does not report it.",
    )
    category: str | None = Field(
        default=None,
        description="Bilibili category name, or null when the serving source does not report it.",
    )
    comments: int | None = Field(
        default=None,
        description="Comment count, or null when the serving source does not report it.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    danmaku: int = Field(
        description="Danmaku (on-screen bullet comment) count. Populated whenever the provider has data for the entity."
    )
    description: str | None = Field(
        default=None,
        description="Video description, or null when the serving source does not report it.",
    )
    duration_seconds: int = Field(
        alias="durationSeconds",
        description="Video duration in seconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="BV id of the video. Populated whenever the provider has data for the entity."
    )
    image: str = Field(
        description="Video cover image URL. Populated whenever the provider has data for the entity."
    )
    likes: int | None = Field(
        default=None,
        description="Like count, or null when the serving source does not report it.",
    )
    saves: int | None = Field(
        default=None,
        description="Favorite (saved) count, or null when the serving source does not report it.",
    )
    title: str = Field(
        description="Video title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical Bilibili video URL. Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description="Play count. Populated whenever the provider has data for the entity."
    )


class BilibiliVideoData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    aid: str | None = Field(
        default=None,
        description="Numeric av id of the video, or null when the serving source does not report it.",
    )
    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Uploader avatar image URL, or null when the serving source does not report it.",
    )
    author_name: str = Field(
        alias="authorName",
        description="Uploader display name. Populated whenever the provider has data for the entity.",
    )
    author_user_id: str = Field(
        alias="authorUserId",
        description="Uploader user id (mid). Populated whenever the provider has data for the entity.",
    )
    coins: int = Field(
        description="Coins given to the video. Populated whenever the provider has data for the entity."
    )
    comments: int = Field(
        description="Comment count. Populated whenever the provider has data for the entity."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    danmaku: int = Field(
        description="Danmaku (on-screen bullet comment) count. Populated whenever the provider has data for the entity."
    )
    description: str | None = Field(default=None, description="Video description.")
    duration_seconds: int = Field(
        alias="durationSeconds",
        description="Video duration in seconds, all parts together for a multi-part video. Populated whenever the provider has data for the entity.",
    )
    height: int | None = Field(
        default=None,
        description="Pixel height of the video, or null when the serving source does not report it.",
    )
    id: str = Field(
        description="BV id of the video. Populated whenever the provider has data for the entity."
    )
    image: str = Field(
        description="Video cover image URL. Populated whenever the provider has data for the entity."
    )
    likes: int = Field(
        description="Like count. Populated whenever the provider has data for the entity."
    )
    saves: int = Field(
        description="Favorite (saved) count. Populated whenever the provider has data for the entity."
    )
    shares: int = Field(
        description="Share count. Populated whenever the provider has data for the entity."
    )
    tags: list[str] | None = Field(
        default=None,
        description="Tags the uploader set on the video, or null when the serving source does not report them.",
    )
    title: str = Field(
        description="Video title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Canonical Bilibili video URL. Populated whenever the provider has data for the entity."
    )
    views: int = Field(
        description="Play count. Populated whenever the provider has data for the entity."
    )
    width: int | None = Field(
        default=None,
        description="Pixel width of the video, or null when the serving source does not report it.",
    )


class BilibiliVideoCommentsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    comments: list[BilibiliVideoCommentsComment] = Field(
        description="Top-level comments on the video, hottest first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of comments, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class BilibiliVideoCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author_image: str | None = Field(
        default=None,
        alias="authorImage",
        description="Comment author avatar image URL, or null when the serving source does not report it.",
    )
    author_name: str = Field(
        alias="authorName",
        description="Comment author display name. Populated whenever the provider has data for the entity.",
    )
    author_user_id: str = Field(
        alias="authorUserId",
        description="Comment author user id (mid). Populated whenever the provider has data for the entity.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Comment identifier (rpid). Populated whenever the provider has data for the entity."
    )
    likes: int = Field(
        description="Comment like count. Populated whenever the provider has data for the entity."
    )
    reply_count: int = Field(
        alias="replyCount",
        description="Number of replies to the comment. Populated whenever the provider has data for the entity.",
    )
    text: str = Field(
        description="Comment text. Populated whenever the provider has data for the entity."
    )
    video_id: str = Field(
        alias="videoId",
        description="BV id of the commented video. Populated whenever the provider has data for the entity.",
    )


class BilibiliNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliProfileInput],
    ) -> RunResult[BilibiliProfileData]:
        """Bilibili Profile

        Fetch a public Bilibili creator profile by user id with follower, following,
        video and like counts.

        Example:
            res = client.bilibili.profile(userId="546195")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.profile", dict(input), options
        )
        return parse_run_result(raw, BilibiliProfileData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliSearchInput],
    ) -> RunResult[BilibiliSearchData]:
        """Bilibili Search

        Search public Bilibili videos by keyword with sort and duration filters,
        returning title, uploader, duration, cover, publish time and view, comment,
        danmaku and favorite counts, one page of up to 20 per call.

        Example:
            res = client.bilibili.search(duration="any", query="原神", sort="relevance")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.search", dict(input), options
        )
        return parse_run_result(raw, BilibiliSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliSearchInput],
    ) -> Paginator[BilibiliSearchVideo, BilibiliSearchData]:
        """Iterate Bilibili Search results, following pagination cursors.

        Yields validated `BilibiliSearchVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bilibili.search",
            dict(input),
            "videos",
            item_model=BilibiliSearchVideo,
            data_model=BilibiliSearchData,
            bare=False,
            options=options,
        )

    def user_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliUserVideosInput],
    ) -> RunResult[BilibiliUserVideosData]:
        """Bilibili User Videos

        List a Bilibili creator's uploaded videos, newest first, with title,
        duration, cover, publish time and view and danmaku counts, one page of 20
        per call.

        Example:
            res = client.bilibili.user_videos(userId="546195")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.user_videos", dict(input), options
        )
        return parse_run_result(raw, BilibiliUserVideosData)

    def iter_user_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliUserVideosInput],
    ) -> Paginator[BilibiliUserVideosVideo, BilibiliUserVideosData]:
        """Iterate Bilibili User Videos results, following pagination cursors.

        Yields validated `BilibiliUserVideosVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bilibili.user_videos",
            dict(input),
            "videos",
            item_model=BilibiliUserVideosVideo,
            data_model=BilibiliUserVideosData,
            bare=False,
            options=options,
        )

    def video(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliVideoInput],
    ) -> RunResult[BilibiliVideoData]:
        """Bilibili Video

        Fetch one public Bilibili video by URL or BV id with title, description,
        uploader, duration, cover and view, like, comment, danmaku, favorite, coin
        and share counts.

        Example:
            res = client.bilibili.video(url="https://www.bilibili.com/video/BV1gLkWzzETx")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.video", dict(input), options
        )
        return parse_run_result(raw, BilibiliVideoData)

    def video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliVideoCommentsInput],
    ) -> RunResult[BilibiliVideoCommentsData]:
        """Bilibili Video Comments

        List the top-level comments on a public Bilibili video, hottest first, with
        text, author, publish time, likes and reply count, one page of up to 20 per
        call.

        Example:
            res = client.bilibili.video_comments(url="https://www.bilibili.com/video/BV1gLkWzzETx")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.video_comments", dict(input), options
        )
        return parse_run_result(raw, BilibiliVideoCommentsData)

    def iter_video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliVideoCommentsInput],
    ) -> Paginator[BilibiliVideoCommentsComment, BilibiliVideoCommentsData]:
        """Iterate Bilibili Video Comments results, following pagination cursors.

        Yields validated `BilibiliVideoCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "bilibili.video_comments",
            dict(input),
            "comments",
            item_model=BilibiliVideoCommentsComment,
            data_model=BilibiliVideoCommentsData,
            bare=False,
            options=options,
        )


class AsyncBilibiliNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliProfileInput],
    ) -> RunResult[BilibiliProfileData]:
        """Bilibili Profile

        Fetch a public Bilibili creator profile by user id with follower, following,
        video and like counts.

        Example:
            res = client.bilibili.profile(userId="546195")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.profile", dict(input), options
        )
        return parse_run_result(raw, BilibiliProfileData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliSearchInput],
    ) -> RunResult[BilibiliSearchData]:
        """Bilibili Search

        Search public Bilibili videos by keyword with sort and duration filters,
        returning title, uploader, duration, cover, publish time and view, comment,
        danmaku and favorite counts, one page of up to 20 per call.

        Example:
            res = client.bilibili.search(duration="any", query="原神", sort="relevance")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.search", dict(input), options
        )
        return parse_run_result(raw, BilibiliSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliSearchInput],
    ) -> AsyncPaginator[BilibiliSearchVideo, BilibiliSearchData]:
        """Iterate Bilibili Search results, following pagination cursors.

        Yields validated `BilibiliSearchVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bilibili.search",
            dict(input),
            "videos",
            item_model=BilibiliSearchVideo,
            data_model=BilibiliSearchData,
            bare=False,
            options=options,
        )

    async def user_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliUserVideosInput],
    ) -> RunResult[BilibiliUserVideosData]:
        """Bilibili User Videos

        List a Bilibili creator's uploaded videos, newest first, with title,
        duration, cover, publish time and view and danmaku counts, one page of 20
        per call.

        Example:
            res = client.bilibili.user_videos(userId="546195")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.user_videos", dict(input), options
        )
        return parse_run_result(raw, BilibiliUserVideosData)

    def iter_user_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliUserVideosInput],
    ) -> AsyncPaginator[BilibiliUserVideosVideo, BilibiliUserVideosData]:
        """Iterate Bilibili User Videos results, following pagination cursors.

        Yields validated `BilibiliUserVideosVideo` items from the `videos` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bilibili.user_videos",
            dict(input),
            "videos",
            item_model=BilibiliUserVideosVideo,
            data_model=BilibiliUserVideosData,
            bare=False,
            options=options,
        )

    async def video(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliVideoInput],
    ) -> RunResult[BilibiliVideoData]:
        """Bilibili Video

        Fetch one public Bilibili video by URL or BV id with title, description,
        uploader, duration, cover and view, like, comment, danmaku, favorite, coin
        and share counts.

        Example:
            res = client.bilibili.video(url="https://www.bilibili.com/video/BV1gLkWzzETx")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.video", dict(input), options
        )
        return parse_run_result(raw, BilibiliVideoData)

    async def video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliVideoCommentsInput],
    ) -> RunResult[BilibiliVideoCommentsData]:
        """Bilibili Video Comments

        List the top-level comments on a public Bilibili video, hottest first, with
        text, author, publish time, likes and reply count, one page of up to 20 per
        call.

        Example:
            res = client.bilibili.video_comments(url="https://www.bilibili.com/video/BV1gLkWzzETx")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "bilibili.video_comments", dict(input), options
        )
        return parse_run_result(raw, BilibiliVideoCommentsData)

    def iter_video_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[BilibiliVideoCommentsInput],
    ) -> AsyncPaginator[BilibiliVideoCommentsComment, BilibiliVideoCommentsData]:
        """Iterate Bilibili Video Comments results, following pagination cursors.

        Yields validated `BilibiliVideoCommentsComment` items from the `comments` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "bilibili.video_comments",
            dict(input),
            "comments",
            item_model=BilibiliVideoCommentsComment,
            data_model=BilibiliVideoCommentsData,
            bare=False,
            options=options,
        )
