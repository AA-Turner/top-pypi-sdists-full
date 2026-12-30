# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the wechat platform."""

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


class WechatAccountArticlesInput(TypedDict, total=False):
    """Input for WeChat Account Articles."""

    account: Required[str]
    """The Official Account: its original ID starting with gh_ (wechat.article returns it as accountId) or its WeChat ID, e.g. rmrbwx."""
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
    requireFields: NotRequired[list[Literal["digest", "isOriginal"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isOriginal`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on an article that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class WechatArticleInput(TypedDict, total=False):
    """Input for WeChat Article."""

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
    """Link to one WeChat Official Account article: the short https://mp.weixin.qq.com/s/... link, or the long link carrying __biz, mid, idx and sn. A temporary link copied from search results (with signature and timestamp) may not open."""


class WechatArticleStatsInput(TypedDict, total=False):
    """Input for WeChat Article Stats."""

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
    """Link to one WeChat Official Account article: the short https://mp.weixin.qq.com/s/... link, or the long link carrying __biz, mid, idx and sn. A temporary link copied from search results (with signature and timestamp) may not open."""


class WechatSearchInput(TypedDict, total=False):
    """Input for WeChat Article Search."""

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
    publishedWithin: NotRequired[int]
    """Publication window in days: 0 for any time, 1 for the last day, 7 for the last week, or 180 for the last half year. Default: 0."""
    query: Required[str]
    """Keyword to search for, 1 to 100 characters."""
    sort: NotRequired[Literal["relevance", "latest", "hot"]]
    """Sort order: relevance, latest (newest first) or hot (most liked first). Default: relevance."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class WechatAccountArticlesData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    articles: list[WechatAccountArticlesArticle] = Field(
        description="One page of the account's articles, newest first. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of articles, or null when there are no more. Pass it back as cursor to continue.",
    )


class WechatAccountArticlesArticle(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the article was published. On some sources this is when the post was drafted, which can be earlier than publication for scheduled posts. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    digest: str | None = Field(
        default=None,
        description="Short summary the account wrote for the article; null when the serving source does not report it.",
    )
    id: str | None = Field(
        default=None,
        description="Message id of the group send the article went out in. Articles sent together share it; position tells them apart. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    image: str | None = Field(
        default=None,
        description="URL of the article cover image. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    is_original: bool | None = Field(
        default=None,
        alias="isOriginal",
        description="True when the account marked the article as original content; null when the serving source does not report it.",
    )
    position: int | None = Field(
        default=None,
        description="Position of the article in its group send, 1 for the lead article. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str | None = Field(
        default=None,
        description="Article title. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Link to the article (https, with tracking parameters removed). Pass it to wechat.article or wechat.article_stats."
    )


class WechatArticleData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    account_id: str | None = Field(
        default=None,
        alias="accountId",
        description="Original ID of the publishing Official Account (starts with gh_). Pass it to wechat.account_articles. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    account_name: str | None = Field(
        default=None,
        alias="accountName",
        description="Display name of the Official Account that published the article. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    author: str | None = Field(
        default=None, description="Author byline shown on the article, when it has one."
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the article was published. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    digest: str | None = Field(
        default=None, description="Short summary the account wrote for the article."
    )
    image: str | None = Field(
        default=None,
        description="URL of the article cover image. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    ip_region: str | None = Field(
        default=None,
        alias="ipRegion",
        description="IP region WeChat shows for the publisher, usually a Chinese province such as 北京.",
    )
    is_original: bool | None = Field(
        default=None,
        alias="isOriginal",
        description="True when the account marked the article as original content.",
    )
    text: str | None = Field(
        default=None,
        description="Full article text as plain text, without images or formatting. Line breaks may be kept or turned into spaces depending on the source. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Article title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Link to the article as requested, with tracking parameters removed (the __biz, mid, idx and sn of a long link are kept)."
    )


class WechatArticleStatsData(BaseModel):
    model_config = ConfigDict(extra="allow")

    comments: int | None = Field(
        default=None,
        description="Number of comments. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    likes: int | None = Field(
        default=None,
        description="Number of likes (赞). Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    reads: int = Field(
        description='Number of reads. WeChat caps the count it reports at 100001, which it shows as "100k+" (10万+); 100001 means at least that many.'
    )
    saves: int | None = Field(
        default=None,
        description="Number of times the article was saved to favorites. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    shares: int | None = Field(
        default=None,
        description="Number of shares. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    watching: int | None = Field(
        default=None,
        description='Number of "Wow" / watching marks (在看), WeChat\'s separate recommend-to-friends button. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )


class WechatSearchData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    articles: list[WechatSearchArticle] = Field(
        description="One page of matching articles. Results that are not articles (such as account or video cards) are left out, so a page can hold fewer rows than WeChat's page size. Populated whenever the provider has data for the entity."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of results, or null when there are no more. Pass it back as cursor to continue.",
    )


class WechatSearchArticle(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    account_name: str | None = Field(
        default=None,
        alias="accountName",
        description="Display name of the Official Account that published the article. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    created_utc: float | None = Field(
        default=None,
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the article was published. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    description: str | None = Field(
        default=None,
        description="Snippet of the article text around the match, often cut off; highlighting removed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    image: str | None = Field(default=None, description="URL of the article thumbnail.")
    title: str | None = Field(
        default=None,
        description="Article title, with search-match highlighting removed. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="Link to the article (https, with tracking parameters removed). Pass it to wechat.article or wechat.article_stats."
    )


class WechatNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def account_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatAccountArticlesInput],
    ) -> RunResult[WechatAccountArticlesData]:
        """WeChat Account Articles

        List the articles a WeChat Official Account has published, newest first, one
        page at a time, by its original ID (gh_...) or WeChat ID.

        Example:
            res = client.wechat.account_articles(account="gh_363b924965e9")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.account_articles", dict(input), options
        )
        return parse_run_result(raw, WechatAccountArticlesData)

    def iter_account_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatAccountArticlesInput],
    ) -> Paginator[WechatAccountArticlesArticle, WechatAccountArticlesData]:
        """Iterate WeChat Account Articles results, following pagination cursors.

        Yields validated `WechatAccountArticlesArticle` items from the `articles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "wechat.account_articles",
            dict(input),
            "articles",
            item_model=WechatAccountArticlesArticle,
            data_model=WechatAccountArticlesData,
            bare=False,
            options=options,
        )

    def article(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatArticleInput],
    ) -> RunResult[WechatArticleData]:
        """WeChat Article

        Read one WeChat Official Account article by its link: title, account,
        author, summary, cover image, publish time, full text, IP region and
        original-content flag.

        Example:
            res = client.wechat.article(url="https://mp.weixin.qq.com/s/TSNQKkRpN1qbKsT7BvzqIw")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.article", dict(input), options
        )
        return parse_run_result(raw, WechatArticleData)

    def article_stats(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatArticleStatsInput],
    ) -> RunResult[WechatArticleStatsData]:
        """WeChat Article Stats

        Get the engagement counts of one WeChat Official Account article by its
        link: reads, likes, watching, shares, saves and comments.

        Example:
            res = client.wechat.article_stats(url="https://mp.weixin.qq.com/s/TSNQKkRpN1qbKsT7BvzqIw")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.article_stats", dict(input), options
        )
        return parse_run_result(raw, WechatArticleStatsData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatSearchInput],
    ) -> RunResult[WechatSearchData]:
        """WeChat Article Search

        Search WeChat Official Account articles by keyword, sorted by relevance,
        newest or most liked, optionally limited to a recent time window, one page
        at a time.

        Example:
            res = client.wechat.search(query="人民日报")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.search", dict(input), options
        )
        return parse_run_result(raw, WechatSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatSearchInput],
    ) -> Paginator[WechatSearchArticle, WechatSearchData]:
        """Iterate WeChat Article Search results, following pagination cursors.

        Yields validated `WechatSearchArticle` items from the `articles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "wechat.search",
            dict(input),
            "articles",
            item_model=WechatSearchArticle,
            data_model=WechatSearchData,
            bare=False,
            options=options,
        )


class AsyncWechatNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def account_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatAccountArticlesInput],
    ) -> RunResult[WechatAccountArticlesData]:
        """WeChat Account Articles

        List the articles a WeChat Official Account has published, newest first, one
        page at a time, by its original ID (gh_...) or WeChat ID.

        Example:
            res = client.wechat.account_articles(account="gh_363b924965e9")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.account_articles", dict(input), options
        )
        return parse_run_result(raw, WechatAccountArticlesData)

    def iter_account_articles(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatAccountArticlesInput],
    ) -> AsyncPaginator[WechatAccountArticlesArticle, WechatAccountArticlesData]:
        """Iterate WeChat Account Articles results, following pagination cursors.

        Yields validated `WechatAccountArticlesArticle` items from the `articles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "wechat.account_articles",
            dict(input),
            "articles",
            item_model=WechatAccountArticlesArticle,
            data_model=WechatAccountArticlesData,
            bare=False,
            options=options,
        )

    async def article(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatArticleInput],
    ) -> RunResult[WechatArticleData]:
        """WeChat Article

        Read one WeChat Official Account article by its link: title, account,
        author, summary, cover image, publish time, full text, IP region and
        original-content flag.

        Example:
            res = client.wechat.article(url="https://mp.weixin.qq.com/s/TSNQKkRpN1qbKsT7BvzqIw")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.article", dict(input), options
        )
        return parse_run_result(raw, WechatArticleData)

    async def article_stats(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatArticleStatsInput],
    ) -> RunResult[WechatArticleStatsData]:
        """WeChat Article Stats

        Get the engagement counts of one WeChat Official Account article by its
        link: reads, likes, watching, shares, saves and comments.

        Example:
            res = client.wechat.article_stats(url="https://mp.weixin.qq.com/s/TSNQKkRpN1qbKsT7BvzqIw")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.article_stats", dict(input), options
        )
        return parse_run_result(raw, WechatArticleStatsData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatSearchInput],
    ) -> RunResult[WechatSearchData]:
        """WeChat Article Search

        Search WeChat Official Account articles by keyword, sorted by relevance,
        newest or most liked, optionally limited to a recent time window, one page
        at a time.

        Example:
            res = client.wechat.search(query="人民日报")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "wechat.search", dict(input), options
        )
        return parse_run_result(raw, WechatSearchData)

    def iter_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[WechatSearchInput],
    ) -> AsyncPaginator[WechatSearchArticle, WechatSearchData]:
        """Iterate WeChat Article Search results, following pagination cursors.

        Yields validated `WechatSearchArticle` items from the `articles` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "wechat.search",
            dict(input),
            "articles",
            item_model=WechatSearchArticle,
            data_model=WechatSearchData,
            bare=False,
            options=options,
        )
