# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the hackernews platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class HackernewsProfileInput(TypedDict, total=False):
    """Input for Hacker News Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Hacker News username, e.g. "pg"."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class HackernewsSearchInput(TypedDict, total=False):
    """Input for Hacker News Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword, e.g. "ai"."""
    requireFields: NotRequired[list[Literal["text"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `text`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an item that genuinely lacks it, such as a link story with no text."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    tags: NotRequired[str]
    """Optional result filter, e.g. "story" or "comment". With "comment", results are comments; add `text` to requireFields to be sure each one carries its text and the title of the story it was posted on."""


class HackernewsStoryInput(TypedDict, total=False):
    """Input for Hacker News Story."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: Required[str]
    """Hacker News story id, e.g. "47340079"."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class HackernewsStoryCommentsInput(TypedDict, total=False):
    """Input for Hacker News Story Comments."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    id: Required[str]
    """Hacker News story id, e.g. "47340079"."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class HackernewsProfileData(BaseModel):
    model_config = ConfigDict(extra="allow")

    bio: str
    karma: int
    username: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class HackernewsSearchData(BaseModel):
    results: list[HackernewsSearchResult] = Field(
        description='Matching Hacker News stories, or comments when tags is "comment". Populated whenever the provider has data for the entity.'
    )


class HackernewsSearchResult(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Submitting user's username. Populated whenever the provider has data for the entity."
    )
    comments: int = Field(description="Number of comments on the story.")
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Hacker News item id. Populated whenever the provider has data for the entity."
    )
    permalink: str | None = Field(
        default=None, description="Permalink to the item on news.ycombinator.com."
    )
    points: int = Field(description="Story score (upvotes).")
    text: str | None = Field(
        default=None,
        description="Plain text of the item: the comment's text when the result is a comment, or the post's own text for an Ask HN or other text post. Null for a link story with no text, or when the serving source does not report it.",
    )
    title: str = Field(
        description="Story title. For a comment, the title of the story it was posted on when the serving source returns text; a source that does not return text puts the comment body here. Populated whenever the provider has data for the entity."
    )
    url: str = Field(description="Story link.")


class HackernewsStoryData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Submitting user's username. Populated whenever the provider has data for the entity."
    )
    comments: int = Field(description="Number of comments on the story.")
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str | None = Field(
        default=None, description="Hacker News item ID of the story."
    )
    permalink: str | None = Field(
        default=None, description="Permalink to the item on news.ycombinator.com."
    )
    points: int = Field(description="Story score (upvotes).")
    title: str = Field(
        description="Story title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(description="Story link.")


class HackernewsStoryCommentsData(BaseModel):
    comments: list[HackernewsStoryCommentsComment] = Field(
        description="Comments on the story. Populated whenever the provider has data for the entity."
    )


class HackernewsStoryCommentsComment(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    author: str = Field(
        description="Commenting user's username. Populated whenever the provider has data for the entity."
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Hacker News comment id. Populated whenever the provider has data for the entity."
    )
    parent_id: str = Field(
        alias="parentId",
        description="Id of the parent item (story or comment) this reply belongs to.",
    )
    permalink: str | None = Field(
        default=None, description="Permalink to the item on news.ycombinator.com."
    )
    post_id: str | None = Field(
        default=None,
        alias="postId",
        description="Hacker News item ID of the story the comment belongs to.",
    )
    text: str = Field(description="Comment body text.")


class HackernewsNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsProfileInput],
    ) -> RunResult[HackernewsProfileData]:
        """Hacker News Profile

        Get a Hacker News user's public profile by username - karma, bio, and
        account details as clean JSON.

        Example:
            res = client.hackernews.profile(handle="pg")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.profile", dict(input), options
        )
        return parse_run_result(raw, HackernewsProfileData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsSearchInput],
    ) -> RunResult[HackernewsSearchData]:
        """Hacker News Search

        Search Hacker News by keyword - matching stories with title, link, author,
        points, and comment count as clean JSON. Set tags to "comment" to search
        comments instead, and add text to requireFields to be sure each result
        carries the comment's text and the title of the story it was posted on. For
        every comment on one story, use hackernews.story_comments.

        Example:
            res = client.hackernews.search(query="ai")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.search", dict(input), options
        )
        return parse_run_result(raw, HackernewsSearchData)

    def story(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsStoryInput],
    ) -> RunResult[HackernewsStoryData]:
        """Hacker News Story

        Get a Hacker News story by id - title, link, author, points, and comment
        count as clean JSON.

        Example:
            res = client.hackernews.story(id="47340079")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.story", dict(input), options
        )
        return parse_run_result(raw, HackernewsStoryData)

    def story_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsStoryCommentsInput],
    ) -> RunResult[HackernewsStoryCommentsData]:
        """Hacker News Story Comments

        List the comments on a Hacker News story by id - text, author, and timestamp
        as clean JSON.

        Example:
            res = client.hackernews.story_comments(id="47340079")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.story_comments", dict(input), options
        )
        return parse_run_result(raw, HackernewsStoryCommentsData)


class AsyncHackernewsNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def profile(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsProfileInput],
    ) -> RunResult[HackernewsProfileData]:
        """Hacker News Profile

        Get a Hacker News user's public profile by username - karma, bio, and
        account details as clean JSON.

        Example:
            res = client.hackernews.profile(handle="pg")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.profile", dict(input), options
        )
        return parse_run_result(raw, HackernewsProfileData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsSearchInput],
    ) -> RunResult[HackernewsSearchData]:
        """Hacker News Search

        Search Hacker News by keyword - matching stories with title, link, author,
        points, and comment count as clean JSON. Set tags to "comment" to search
        comments instead, and add text to requireFields to be sure each result
        carries the comment's text and the title of the story it was posted on. For
        every comment on one story, use hackernews.story_comments.

        Example:
            res = client.hackernews.search(query="ai")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.search", dict(input), options
        )
        return parse_run_result(raw, HackernewsSearchData)

    async def story(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsStoryInput],
    ) -> RunResult[HackernewsStoryData]:
        """Hacker News Story

        Get a Hacker News story by id - title, link, author, points, and comment
        count as clean JSON.

        Example:
            res = client.hackernews.story(id="47340079")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.story", dict(input), options
        )
        return parse_run_result(raw, HackernewsStoryData)

    async def story_comments(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[HackernewsStoryCommentsInput],
    ) -> RunResult[HackernewsStoryCommentsData]:
        """Hacker News Story Comments

        List the comments on a Hacker News story by id - text, author, and timestamp
        as clean JSON.

        Example:
            res = client.hackernews.story_comments(id="47340079")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "hackernews.story_comments", dict(input), options
        )
        return parse_run_result(raw, HackernewsStoryCommentsData)
