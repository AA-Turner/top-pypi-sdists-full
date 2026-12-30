# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the twitch platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class TwitchChannelVideosInput(TypedDict, total=False):
    """Input for Twitch Channel Videos."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Public Twitch channel login, such as ninja. Use the name from the channel URL without an @ sign."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Videos per page, up to 100. The price is the same for every page size. Range: 1 to 100. Default: 100."""
    page: NotRequired[int]
    """Page number, starting at 1. Pass the previous response's nextPage and keep limit the same. Only the newest 1,000 videos are available. Range: 1 to 1000. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TwitchChannelVideosData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_page: int | None = Field(
        alias="nextPage",
        description="Pass this number as page with the same login and limit to continue. Null when no next page is reported.",
    )
    page: int = Field(description="Current page number, starting at 1.")
    videos: list[TwitchChannelVideosVideo] = Field(
        description="Channel videos, newest first. Populated whenever the provider has data for the entity."
    )
    window_end_utc: int = Field(
        alias="windowEndUtc",
        description="UTC epoch timestamp in seconds (Unix time) at midnight on the last day covered by this page. Multiply by 1000 for a JS Date in milliseconds.",
    )
    window_start_utc: int = Field(
        alias="windowStartUtc",
        description="UTC epoch timestamp in seconds (Unix time) at midnight on the first day covered by this page. Multiply by 1000 for a JS Date in milliseconds.",
    )


class TwitchChannelVideosVideo(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    animated_preview_url: str = Field(
        alias="animatedPreviewUrl",
        description="URL of the image strip Twitch uses to preview the video.",
    )
    broadcast_type: str = Field(
        alias="broadcastType",
        description="Twitch video type, such as ARCHIVE for a past broadcast or HIGHLIGHT for a highlight.",
    )
    broadcaster_display_name: str = Field(
        alias="broadcasterDisplayName", description="Display name of the broadcaster."
    )
    broadcaster_id: str = Field(
        alias="broadcasterId", description="ID of the channel that hosts the video."
    )
    broadcaster_image: str = Field(
        alias="broadcasterImage", description="Profile image URL of the broadcaster."
    )
    broadcaster_login: str = Field(
        alias="broadcasterLogin",
        description="Login of the channel that hosts the video.",
    )
    created_utc: int = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    creator_display_name: str = Field(
        alias="creatorDisplayName", description="Display name of the video creator."
    )
    creator_id: str = Field(
        alias="creatorId", description="ID of the account that created the video."
    )
    creator_login: str = Field(
        alias="creatorLogin",
        description="Login of the video creator, who may differ from the broadcaster on a highlight.",
    )
    description: str | None = Field(
        default=None, description="Video description, if available."
    )
    duration_seconds: int = Field(
        alias="durationSeconds", description="Video duration in seconds."
    )
    game_id: str | None = Field(
        default=None,
        alias="gameId",
        description="Twitch game or category ID, if assigned.",
    )
    game_name: str | None = Field(
        default=None,
        alias="gameName",
        description="Game or category name, such as Just Chatting, if assigned.",
    )
    id: str = Field(description="Twitch video ID.")
    image: str = Field(description="Video thumbnail URL.")
    published_utc: int = Field(
        alias="publishedUtc",
        description="Publication time as a UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds.",
    )
    title: str = Field(description="Video title.")
    url: str = Field(description="Twitch video permalink.")
    views: int = Field(description="Number of views of the video.")


class TwitchNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def channel_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitchChannelVideosInput],
    ) -> RunResult[TwitchChannelVideosData]:
        """Twitch Channel Videos

        List a Twitch channel's past broadcasts, highlights and uploads by login,
        newest first. Get up to 100 videos per page with views, duration, game,
        broadcaster and video creator.

        Example:
            res = client.twitch.channel_videos(handle="ninja")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "twitch.channel_videos", dict(input), options
        )
        return parse_run_result(raw, TwitchChannelVideosData)


class AsyncTwitchNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def channel_videos(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TwitchChannelVideosInput],
    ) -> RunResult[TwitchChannelVideosData]:
        """Twitch Channel Videos

        List a Twitch channel's past broadcasts, highlights and uploads by login,
        newest first. Get up to 100 videos per page with views, duration, game,
        broadcaster and video creator.

        Example:
            res = client.twitch.channel_videos(handle="ninja")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "twitch.channel_videos", dict(input), options
        )
        return parse_run_result(raw, TwitchChannelVideosData)
