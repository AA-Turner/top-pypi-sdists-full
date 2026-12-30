# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the naver platform."""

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


class NaverBlogSearchInput(TypedDict, total=False):
    """Input for Naver Blog Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of title-enriched posts to return, from 1 to 5 (default 5). Range: 1 to 5."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Keyword phrase to search across Naver blogs."""
    sort: NotRequired[Literal["relevance", "recent"]]
    """Order posts by Naver relevance or newest publication date (default relevance)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class NaverNewsInput(TypedDict, total=False):
    """Input for Naver News."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """Which page of 10 articles to return, from 1 to 40. Each page is billed as one request. Range: 1 to 40. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The Naver News search query, usually in Korean, e.g. 삼성전자."""
    sort: NotRequired[Literal["relevance"]]
    """Order of the articles: relevance, Naver's own ranking, the only one a source offers. Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class NaverSearchInput(TypedDict, total=False):
    """Input for Naver Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """Which page of 15 web results to return, from 1 to 40. Each page is billed as one request. Range: 1 to 40. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """The Naver search query, usually in Korean, e.g. 삼성전자."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class NaverBlogSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[NaverBlogSearchItem] = Field(
        description="Blog posts in Naver's requested search order. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page, or an empty string when no next page is available.",
    )
    total: int = Field(
        description="Naver's reported number of matching blog posts. Minimum: 0."
    )


class NaverBlogSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    blogger_name: str = Field(alias="bloggerName", description="Blogger display name.")
    blogger_url: str = Field(
        alias="bloggerUrl",
        description="Public root URL for the blog that published the post.",
    )
    created_utc: float = Field(
        alias="createdUtc",
        description="Publication date as a UTC epoch timestamp in seconds.",
    )
    description: str = Field(description="Search-result excerpt from the post.")
    language: str | None = Field(
        default=None,
        description="Two-letter language code Naver detected for the post text.",
    )
    rank: int = Field(description="One-based rank within this result page. Minimum: 1.")
    title: str = Field(description="Blog post title.")
    url: str = Field(description="Public blog post URL.")


class NaverNewsData(BaseModel):
    items: list[NaverNewsItem] = Field(
        description="Articles in the requested order. Populated whenever the provider has data for the entity."
    )
    query: str = Field(description="The query Naver News searched.")


class NaverNewsItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: int | None = Field(
        default=None,
        alias="createdUtc",
        description="Publication date at day precision (Naver shows the day, or an age such as 12시간 전), so the time of day is not known. UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    image: str | None = Field(
        default=None,
        description="Article thumbnail served from Naver's image proxy. The query string carries the image identity, so it is kept. null when the article has none.",
    )
    position: int = Field(
        description="1-based rank of the article on this page. Populated whenever the provider has data for the entity."
    )
    snippet: str | None = Field(
        default=None,
        description="Article excerpt Naver shows, null when it shows none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    source: str | None = Field(
        default=None,
        description="Publisher name, e.g. 연합뉴스. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Article headline. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Article URL on the publisher's site, with trailing utm_* tracking parameters removed. Query parameters a publisher needs to open the article are kept. Populated whenever the provider has data for the entity."
    )


class NaverSearchData(BaseModel):
    items: list[NaverSearchItem] = Field(
        description="Web results in Naver's ranked order. Populated whenever the provider has data for the entity."
    )
    query: str = Field(description="The query Naver searched.")


class NaverSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    display_url: str | None = Field(
        default=None,
        alias="displayUrl",
        description="The URL as Naver displays it under the title, e.g. www.samsung.com.",
    )
    domain: str | None = Field(
        default=None,
        description="Host of the result URL without a leading www., e.g. samsung.com.",
    )
    image: str | None = Field(
        default=None,
        description="Site icon or thumbnail Naver shows beside the result, served from Naver's image proxy. The query string carries the image identity, so it is kept. null when Naver shows none.",
    )
    position: int = Field(
        description="1-based rank of the result on this page; every page starts again at 1. Populated whenever the provider has data for the entity."
    )
    site_name: str | None = Field(
        default=None,
        alias="siteName",
        description="Site name Naver shows beside the result, e.g. 나무위키.",
    )
    snippet: str | None = Field(
        default=None,
        description="Text excerpt Naver shows under the result, null when it shows none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Result title as Naver shows it. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Destination URL of the result. Populated whenever the provider has data for the entity."
    )


class NaverNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def blog_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[NaverBlogSearchInput],
    ) -> RunResult[NaverBlogSearchData]:
        """Naver Blog Search

        Search up to five enriched Naver blog results by keyword with stable cursor
        pagination: result rank, title, excerpt, post and blogger URLs, blogger
        name, publish time, and Naver's total match count.

        Example:
            res = client.naver.blog_search(limit=5, query="제주도 맛집", sort="relevance")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "naver.blog_search", dict(input), options
        )
        return parse_run_result(raw, NaverBlogSearchData)

    def iter_blog_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[NaverBlogSearchInput],
    ) -> Paginator[NaverBlogSearchItem, NaverBlogSearchData]:
        """Iterate Naver Blog Search results, following pagination cursors.

        Yields validated `NaverBlogSearchItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "naver.blog_search",
            dict(input),
            "items",
            item_model=NaverBlogSearchItem,
            data_model=NaverBlogSearchData,
            bare=False,
            options=options,
        )

    def news(
        self, *, options: RequestOptions | None = None, **input: Unpack[NaverNewsInput]
    ) -> RunResult[NaverNewsData]:
        """Naver News

        Search Naver News, Korea's leading news search, and get the matching
        articles (headline, article URL, snippet, publisher, publish date,
        thumbnail) as clean JSON, 10 per page, by relevance or newest first. Page
        through deeper results with page.

        Example:
            res = client.naver.news(page=1, query="삼성전자")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "naver.news", dict(input), options
        )
        return parse_run_result(raw, NaverNewsData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[NaverSearchInput],
    ) -> RunResult[NaverSearchData]:
        """Naver Search

        Run a Naver web search, Korea's leading search engine, and get the ranked
        web results (position, title, URL, snippet, display URL, domain, site name,
        site icon) as clean JSON, 15 per page. Page through deeper results with
        page.

        Example:
            res = client.naver.search(page=1, query="삼성전자")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "naver.search", dict(input), options
        )
        return parse_run_result(raw, NaverSearchData)


class AsyncNaverNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def blog_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[NaverBlogSearchInput],
    ) -> RunResult[NaverBlogSearchData]:
        """Naver Blog Search

        Search up to five enriched Naver blog results by keyword with stable cursor
        pagination: result rank, title, excerpt, post and blogger URLs, blogger
        name, publish time, and Naver's total match count.

        Example:
            res = client.naver.blog_search(limit=5, query="제주도 맛집", sort="relevance")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "naver.blog_search", dict(input), options
        )
        return parse_run_result(raw, NaverBlogSearchData)

    def iter_blog_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[NaverBlogSearchInput],
    ) -> AsyncPaginator[NaverBlogSearchItem, NaverBlogSearchData]:
        """Iterate Naver Blog Search results, following pagination cursors.

        Yields validated `NaverBlogSearchItem` items from the `items` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "naver.blog_search",
            dict(input),
            "items",
            item_model=NaverBlogSearchItem,
            data_model=NaverBlogSearchData,
            bare=False,
            options=options,
        )

    async def news(
        self, *, options: RequestOptions | None = None, **input: Unpack[NaverNewsInput]
    ) -> RunResult[NaverNewsData]:
        """Naver News

        Search Naver News, Korea's leading news search, and get the matching
        articles (headline, article URL, snippet, publisher, publish date,
        thumbnail) as clean JSON, 10 per page, by relevance or newest first. Page
        through deeper results with page.

        Example:
            res = client.naver.news(page=1, query="삼성전자")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "naver.news", dict(input), options
        )
        return parse_run_result(raw, NaverNewsData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[NaverSearchInput],
    ) -> RunResult[NaverSearchData]:
        """Naver Search

        Run a Naver web search, Korea's leading search engine, and get the ranked
        web results (position, title, URL, snippet, display URL, domain, site name,
        site icon) as clean JSON, 15 per page. Page through deeper results with
        page.

        Example:
            res = client.naver.search(page=1, query="삼성전자")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "naver.search", dict(input), options
        )
        return parse_run_result(raw, NaverSearchData)
