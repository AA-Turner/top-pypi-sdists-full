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


class BlueskyPostInput(TypedDict, total=False):
    """Input for Bluesky Post."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is refused with no charge, so omit `source` to be served by another. On a paginated walk, later pages must include the source that served page one, or omit `source`."""
    url: Required[str]
    """Bluesky post URL, e.g. "https://bsky.app/profile/bsky.app/post/3l6oveex3ii2l"."""


class BlueskyProfileInput(TypedDict, total=False):
    """Input for Bluesky Profile."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """Bluesky handle, e.g. "bsky.app" or "jay.bsky.team"."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    requireFields: NotRequired[list[Literal["createdUtc"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `createdUtc`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a profile that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is refused with no charge, so omit `source` to be served by another. On a paginated walk, later pages must include the source that served page one, or omit `source`."""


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
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    requireFields: NotRequired[list[Literal["isRepost"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isRepost`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is refused with no charge, so omit `source` to be served by another. On a paginated walk, later pages must include the source that served page one, or omit `source`."""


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
