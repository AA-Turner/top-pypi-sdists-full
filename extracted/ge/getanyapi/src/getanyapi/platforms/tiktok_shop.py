# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the tiktok_shop platform."""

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


class TiktokShopCategoriesInput(TypedDict, total=False):
    """Input for TikTok Shop Categories."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[Literal["US", "VN"]]
    """Country code of the TikTok Shop market whose category tree to list. Only US and VN publish a category tree. Default: US."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopCreatorInput(TypedDict, total=False):
    """Input for TikTok Shop Creator."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    handle: Required[str]
    """TikTok handle of the creator or shop account, without the @ (e.g. golinutrition)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[Literal["us", "US"]]
    """Country code of the TikTok Shop market. Only the US market is served; creators in other markets are not available. Default: us."""
    requireFields: NotRequired[
        list[
            Literal[
                "audienceAge",
                "audienceGender",
                "audienceLocations",
                "avgCommissionRange",
                "avgLiveLikes",
                "avgLiveViews",
                "avgVideoComments",
                "avgVideoLikes",
                "avgVideoViews",
                "brandCollaborations",
                "bucket",
                "categoryId",
                "gender",
                "gpm",
                "liveCount",
                "liveEngagementRate",
                "postRate",
                "promotedProducts",
                "rating",
                "sharePct",
                "state",
                "videoCount",
                "videoEngagementRate",
            ]
            | str
        ]
    ]
    """Optional; omit it and a creator not collected yet may come back as the shorter record. Name the output fields this request must be able to return, for example `promotedProducts` or `audienceAge`, and it is served only by a source that returns every one of them, so you never get the shorter record and a creator not collected yet fails as before. Fields you do not name are still returned whenever the serving source has them. A named field can still be absent on a creator that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopProductInput(TypedDict, total=False):
    """Input for TikTok Shop Product."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[str]
    """Two-letter code of the country the product is sold in (e.g. US, GB, FR). Without it we look in the US shop only, and a product sold elsewhere comes back as not found."""
    requireFields: NotRequired[
        list[
            Literal[
                "amountOff",
                "brand",
                "couponId",
                "coupons",
                "flashSaleEndsUtc",
                "maxAmountOff",
                "minimumOrder",
                "name",
                "newCustomersOnly",
                "options",
                "percentOff",
                "priceBeforeCoupons",
                "specifications",
                "stock",
                "takenOffPrice",
                "value",
                "variantId",
                "variants",
            ]
            | str
        ]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `brand`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a product that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """TikTok Shop product detail page URL (e.g. https://www.tiktok.com/shop/pdp/.../1729587769570529799)."""


class TiktokShopProductAffiliatesInput(TypedDict, total=False):
    """Input for TikTok Shop Product Affiliates."""

    activeWithinDays: NotRequired[int]
    """Only creators who promoted a product within this many days. Range: 1 to 3650."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryIds: NotRequired[str]
    """Comma-separated TikTok Shop category ids: only creators who promote products in them."""
    excludePromotersOfProducts: NotRequired[str]
    """Comma-separated TikTok Shop product ids or links: leave out creators who promoted any of them."""
    excludePromotersOfShops: NotRequired[str]
    """Comma-separated TikTok Shop shop ids or links: leave out creators who promoted any of their products."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """How many creators to return, 1 to 25. Default 10. You are charged per creator returned. Range: 1 to 25. Default: 10."""
    markets: NotRequired[str]
    """Comma-separated TikTok Shop markets to search: US, GB, SG (up to 3). Default all three."""
    maxFollowers: NotRequired[int]
    """Maximum followers. Minimum: 0."""
    maxGmvUsd: NotRequired[float]
    """Maximum sales (GMV) over the period, USD. Minimum: 0."""
    maxGpmUsd: NotRequired[float]
    """Maximum sales per 1,000 video views, USD. Minimum: 0."""
    maxMedianComments: NotRequired[int]
    """Maximum median comments of the creator's recent videos. Minimum: 0."""
    maxMedianLikes: NotRequired[int]
    """Maximum median likes of the creator's recent videos. Minimum: 0."""
    maxMedianPlays: NotRequired[int]
    """Maximum median plays of the creator's recent videos. Minimum: 0."""
    minFollowers: NotRequired[int]
    """Minimum followers. Minimum: 0."""
    minGmvUsd: NotRequired[float]
    """Minimum sales (GMV) over the period, USD. Minimum: 0."""
    minGpmUsd: NotRequired[float]
    """Minimum sales per 1,000 video views, USD. Minimum: 0."""
    minGrowthPct: NotRequired[float]
    """Minimum sales growth on the period before, percent."""
    minMedianComments: NotRequired[int]
    """Minimum median comments of the creator's recent videos. Minimum: 0."""
    minMedianLikes: NotRequired[int]
    """Minimum median likes of the creator's recent videos. Minimum: 0."""
    minMedianPlays: NotRequired[int]
    """Minimum median plays of the creator's recent videos. Minimum: 0."""
    periodDays: NotRequired[Literal["7", "30", "90"]]
    """The period, in days, that the sales figures and the sort use: 7, 30 or 90. Default 30."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sortBy: NotRequired[Literal["gmv", "growth", "followers"]]
    """Order, highest first: gmv (sales, the default), growth (sales growth on the period before) or followers."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """The product's TikTok Shop link, such as https://shop.tiktok.com/us/pdp/1732321194921726640, or its 19-digit product id."""


class TiktokShopProductReviewsInput(TypedDict, total=False):
    """Input for TikTok Shop Product Reviews."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """1-based results page. Use with hasMore in the output to paginate. Minimum: 1. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[str]
    """Two-letter code of the country the product is sold in (e.g. US, GB, FR). Without it we look in the US shop only, and a product sold elsewhere comes back as not found."""
    requireFields: NotRequired[list[Literal["rating"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `rating`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be empty on a review that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """TikTok Shop product URL (e.g. https://www.tiktok.com/shop/pdp/.../1729385633899532161)."""


class TiktokShopSearchInput(TypedDict, total=False):
    """Input for TikTok Shop Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    country: NotRequired[
        Literal[
            "US",
            "VN",
            "TH",
            "PH",
            "MY",
            "ID",
            "GB",
            "SG",
            "ES",
            "MX",
            "DE",
            "IT",
            "FR",
            "BR",
            "JP",
        ]
    ]
    """Country code of the TikTok Shop market to search (e.g. US). Without it we search the US shop only. Default: US."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum products to return, honoured on US searches up to 30. Other countries and larger values return every product TikTok Shop gives for the query, typically about 30 and occasionally more than 50. The price per call is the same either way. Minimum: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keyword for TikTok Shop products (e.g. wireless earbuds)."""
    requireFields: NotRequired[list[Literal["reviewCount"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `reviewCount`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a product that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopSearchAffiliatesInput(TypedDict, total=False):
    """Input for TikTok Shop Affiliate Search."""

    activeWithinDays: NotRequired[int]
    """Only creators who promoted a product within this many days. Range: 1 to 3650."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryIds: NotRequired[str]
    """Comma-separated TikTok Shop category ids: only creators who promote products in them."""
    excludePromotersOfProducts: NotRequired[str]
    """Comma-separated TikTok Shop product ids or links: leave out creators who promoted any of them."""
    excludePromotersOfShops: NotRequired[str]
    """Comma-separated TikTok Shop shop ids or links: leave out creators who promoted any of their products."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """How many creators to return, 1 to 25. Default 10. You are charged per creator returned. Range: 1 to 25. Default: 10."""
    markets: NotRequired[str]
    """Comma-separated TikTok Shop markets to search: US, GB, SG (up to 3). Default all three."""
    maxFollowers: NotRequired[int]
    """Maximum followers. Minimum: 0."""
    maxGmvUsd: NotRequired[float]
    """Maximum sales (GMV) over the period, USD. Minimum: 0."""
    maxGpmUsd: NotRequired[float]
    """Maximum sales per 1,000 video views, USD. Minimum: 0."""
    maxMedianComments: NotRequired[int]
    """Maximum median comments of the creator's recent videos. Minimum: 0."""
    maxMedianLikes: NotRequired[int]
    """Maximum median likes of the creator's recent videos. Minimum: 0."""
    maxMedianPlays: NotRequired[int]
    """Maximum median plays of the creator's recent videos. Minimum: 0."""
    minFollowers: NotRequired[int]
    """Minimum followers. Minimum: 0."""
    minGmvUsd: NotRequired[float]
    """Minimum sales (GMV) over the period, USD. Minimum: 0."""
    minGpmUsd: NotRequired[float]
    """Minimum sales per 1,000 video views, USD. Minimum: 0."""
    minGrowthPct: NotRequired[float]
    """Minimum sales growth on the period before, percent."""
    minMedianComments: NotRequired[int]
    """Minimum median comments of the creator's recent videos. Minimum: 0."""
    minMedianLikes: NotRequired[int]
    """Minimum median likes of the creator's recent videos. Minimum: 0."""
    minMedianPlays: NotRequired[int]
    """Minimum median plays of the creator's recent videos. Minimum: 0."""
    periodDays: NotRequired[Literal["7", "30", "90"]]
    """The period, in days, that the sales figures and the sort use: 7, 30 or 90. Default 30."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    sortBy: NotRequired[Literal["gmv", "growth", "followers"]]
    """Order, highest first: gmv (sales, the default), growth (sales growth on the period before) or followers."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopSearchSuggestionsInput(TypedDict, total=False):
    """Input for TikTok Shop Search Suggestions."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    country: NotRequired[str]
    """Two-letter country code of the TikTok Shop market (e.g. US). Without it we return suggestions for the US shop only. Default: US."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    language: NotRequired[str]
    """Language tag for the suggestions (e.g. en-US). Default: en-US."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Seed keyword to expand (e.g. ashwagandha gummies)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopShopProductsInput(TypedDict, total=False):
    """Input for TikTok Shop Store Products."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[str]
    """Two-letter country code of the store's market (e.g. US)."""
    requireFields: NotRequired[
        list[Literal["productCount", "shopRating", "soldCount"] | str]
    ]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `shopRating`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. A named field can still be absent on a store that genuinely lacks it. Naming a combination that no single source returns together is refused as invalid input, with no charge. On a paginated walk it applies to the first page only; later pages stay with the source that page chose, at the price it was quoted."""
    sortBy: NotRequired[Literal["top", "new_releases"]]
    """Product ordering within the store. Default: top."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """TikTok Shop store URL (e.g. https://www.tiktok.com/shop/store/<name>/<id> or https://shop.tiktok.com/us/store/<name>/<id>). The link must include the store's numeric id, the long number after the store name: a link with only the name (tiktok.com/shop/store/<name>) does not open a store page on TikTok. A link without the store id, a vt.tiktok.com or vm.tiktok.com share link, or any link that is not a store page, is refused as invalid input, with no charge; send the store page link with its id (tiktok.com/shop/store/<name>/<id>) instead."""


class TiktokShopSimilarAffiliatesInput(TypedDict, total=False):
    """Input for TikTok Shop Similar Affiliates."""

    activeWithinDays: NotRequired[int]
    """Only creators who promoted a product within this many days. Range: 1 to 3650."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    categoryIds: NotRequired[str]
    """Comma-separated TikTok Shop category ids: only creators who promote products in them."""
    excludePromotersOfProducts: NotRequired[str]
    """Comma-separated TikTok Shop product ids or links: leave out creators who promoted any of them."""
    excludePromotersOfShops: NotRequired[str]
    """Comma-separated TikTok Shop shop ids or links: leave out creators who promoted any of their products."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """How many creators to return, 1 to 25. Default 10. You are charged per creator returned. Range: 1 to 25. Default: 10."""
    markets: NotRequired[str]
    """Comma-separated TikTok Shop markets to search: US, GB, SG (up to 3). Default all three."""
    maxFollowers: NotRequired[int]
    """Maximum followers. Minimum: 0."""
    maxGmvUsd: NotRequired[float]
    """Maximum sales (GMV) over the period, USD. Minimum: 0."""
    maxGpmUsd: NotRequired[float]
    """Maximum sales per 1,000 video views, USD. Minimum: 0."""
    maxMedianComments: NotRequired[int]
    """Maximum median comments of the creator's recent videos. Minimum: 0."""
    maxMedianLikes: NotRequired[int]
    """Maximum median likes of the creator's recent videos. Minimum: 0."""
    maxMedianPlays: NotRequired[int]
    """Maximum median plays of the creator's recent videos. Minimum: 0."""
    minFollowers: NotRequired[int]
    """Minimum followers. Minimum: 0."""
    minGmvUsd: NotRequired[float]
    """Minimum sales (GMV) over the period, USD. Minimum: 0."""
    minGpmUsd: NotRequired[float]
    """Minimum sales per 1,000 video views, USD. Minimum: 0."""
    minGrowthPct: NotRequired[float]
    """Minimum sales growth on the period before, percent."""
    minMedianComments: NotRequired[int]
    """Minimum median comments of the creator's recent videos. Minimum: 0."""
    minMedianLikes: NotRequired[int]
    """Minimum median likes of the creator's recent videos. Minimum: 0."""
    minMedianPlays: NotRequired[int]
    """Minimum median plays of the creator's recent videos. Minimum: 0."""
    periodDays: NotRequired[Literal["7", "30", "90"]]
    """The period, in days, that the sales figures and the sort use: 7, 30 or 90. Default 30."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Describe your product in 3 to 500 characters, such as "vitamin C face serum"."""
    sortBy: NotRequired[Literal["gmv", "growth", "followers"]]
    """Order, highest first: gmv (sales, the default), growth (sales growth on the period before) or followers."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopUserShowcaseInput(TypedDict, total=False):
    """Input for TikTok Shop User Showcase."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Pagination token for retrieving subsequent product pages."""
    handle: Required[str]
    """The handle of the TikTok user (e.g. mrtiktokreviews)."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[str]
    """Geographical region for proxy placement (defaults to US)."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TiktokShopCategoriesData(BaseModel):
    categories: list[TiktokShopCategoriesCategorie] = Field(
        description="Top-level TikTok Shop categories for the market, each with its child categories. Populated whenever the provider has data for the entity."
    )


class TiktokShopCategoriesCategorie(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    category_id: str = Field(
        alias="categoryId",
        description="TikTok Shop category id. Populated whenever the provider has data for the entity.",
    )
    children: list[TiktokShopCategoriesChildren] | None = Field(
        default=None, description="Child categories one level down."
    )
    image: str | None = Field(default=None, description="Category tile image URL.")
    is_leaf: bool | None = Field(
        default=None,
        alias="isLeaf",
        description="True when the category has no children.",
    )
    name: str = Field(
        description="Display name of the category. Populated whenever the provider has data for the entity."
    )
    slug: str | None = Field(default=None, description="URL slug of the category.")


class TiktokShopCategoriesChildren(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    category_id: str = Field(alias="categoryId", description="TikTok Shop category id.")
    image: str | None = Field(default=None, description="Category image URL.")
    is_leaf: bool | None = Field(
        default=None,
        alias="isLeaf",
        description="True when the category has no children.",
    )
    name: str = Field(description="Display name of the category.")
    slug: str | None = Field(default=None, description="URL slug of the category.")


class TiktokShopCreatorData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    audience_age: list[TiktokShopCreatorAudienceAge] | None = Field(
        default=None,
        alias="audienceAge",
        description="Follower age distribution. Null on the shorter record.",
    )
    audience_gender: list[TiktokShopCreatorAudienceGender] | None = Field(
        default=None,
        alias="audienceGender",
        description="Follower gender distribution. Null on the shorter record.",
    )
    audience_locations: list[TiktokShopCreatorAudienceLocation] | None = Field(
        default=None,
        alias="audienceLocations",
        description="Top follower locations. Null on the shorter record.",
    )
    avg_commission_range: str | None = Field(
        default=None,
        alias="avgCommissionRange",
        description="Banded average affiliate commission rate the creator earns. Empty when upstream does not publish it. Null on the shorter record.",
    )
    avg_live_likes: float | None = Field(
        default=None,
        alias="avgLiveLikes",
        description="Average likes per live stream. Null on the shorter record.",
    )
    avg_live_views: float | None = Field(
        default=None,
        alias="avgLiveViews",
        description="Average viewers per live stream. Null on the shorter record.",
    )
    avg_video_comments: float | None = Field(
        default=None,
        alias="avgVideoComments",
        description="Average comments per video. Null on the shorter record.",
    )
    avg_video_likes: float | None = Field(
        default=None,
        alias="avgVideoLikes",
        description="Average likes per video. Null on the shorter record.",
    )
    avg_video_views: float | None = Field(
        default=None,
        alias="avgVideoViews",
        description="Average views per video. Null on the shorter record.",
    )
    bio: str | None = Field(default=None, description="Creator bio text.")
    brand_collaborations: int | None = Field(
        default=None,
        alias="brandCollaborations",
        description="Number of distinct brands the creator has collaborated with. Null on the shorter record.",
    )
    categories: list[TiktokShopCreatorCategorie] | None = Field(
        default=None,
        description="TikTok Shop categories the creator sells in. On the shorter record, names only.",
    )
    followers: int | None = Field(default=None, description="Follower count.")
    gmv_range: str | None = Field(
        default=None,
        alias="gmvRange",
        description='Banded gross merchandise value the creator has driven, e.g. "$25K-$60K". The source publishes a band rather than an exact figure, and on the shorter record it covers the last 30 days.',
    )
    gpm: float | None = Field(
        default=None,
        description="Gross merchandise value per thousand views. Null when upstream does not publish it. Null on the shorter record.",
    )
    handle: str = Field(
        description="TikTok handle of the creator, without the @. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Creator avatar URL.")
    live_count: int | None = Field(
        default=None,
        alias="liveCount",
        description="Number of live streams in the measured window. Null on the shorter record.",
    )
    live_engagement_rate: float | None = Field(
        default=None,
        alias="liveEngagementRate",
        description="Engagement rate on live streams, as a percentage. Null on the shorter record.",
    )
    nickname: str | None = Field(
        default=None,
        description="Display name of the creator. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    post_rate: float | None = Field(
        default=None,
        alias="postRate",
        description="Share of the creator's posts that carry a shop product, as a percentage. Null on the shorter record.",
    )
    promoted_products: int | None = Field(
        default=None,
        alias="promotedProducts",
        description="Number of TikTok Shop products the creator has promoted. Null on the shorter record.",
    )
    rating: float | None = Field(
        default=None,
        description="Creator rating. Null when upstream does not publish it. Null on the shorter record.",
    )
    region: str | None = Field(
        default=None,
        description="Two-letter country code of the creator's TikTok Shop market.",
    )
    video_count: int | None = Field(
        default=None,
        alias="videoCount",
        description="Number of videos posted in the measured window. Null on the shorter record.",
    )
    video_engagement_rate: float | None = Field(
        default=None,
        alias="videoEngagementRate",
        description="Engagement rate on videos, as a percentage. Null on the shorter record.",
    )


class TiktokShopCreatorAudienceAge(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    bucket: str | None = Field(default=None, description="Age bucket, e.g. 25-34.")
    share_pct: float | None = Field(
        default=None,
        alias="sharePct",
        description="Share of followers in this bucket, as a percentage.",
    )


class TiktokShopCreatorAudienceGender(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    gender: str | None = Field(
        default=None, description="Gender label as published upstream."
    )
    share_pct: float | None = Field(
        default=None,
        alias="sharePct",
        description="Share of followers, as a percentage.",
    )


class TiktokShopCreatorAudienceLocation(BaseModel):
    model_config = ConfigDict(extra="allow")

    followers: int | None = Field(
        default=None, description="Followers in this location."
    )
    state: str | None = Field(default=None, description="State or region name.")


class TiktokShopCreatorCategorie(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    category_id: str | None = Field(
        default=None,
        alias="categoryId",
        description="TikTok Shop category id. Null on the shorter record.",
    )
    name: str | None = Field(default=None, description="Category display name.")


class TiktokShopProductData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    brand: str | None = Field(
        default=None,
        description="Brand as the seller listed it. Omitted when not listed or when the serving source does not report it.",
    )
    category: str | None = Field(
        default=None,
        description='Top-level TikTok Shop category, e.g. "Health". Omitted when the serving source does not report it.',
    )
    coupons: list[TiktokShopProductCoupon] | None = Field(
        default=None,
        description="The coupons on the product's price that TikTok Shop offered the visitor `price` is for. `takenOffPrice` says which are already in `price`. Shipping coupons are left out. Empty when there are none, null when the serving source does not report them.",
    )
    currency: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    flash_sale_ends_utc: float | None = Field(
        default=None,
        alias="flashSaleEndsUtc",
        description="UTC epoch timestamp in seconds (Unix time) when the running flash sale ends. Multiply by 1000 for milliseconds. Null when no flash sale is running or the serving source does not report it.",
    )
    images: list[str] | None = Field(
        default=None,
        description="Product photo URLs, main photo first. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    original_price: str = Field(
        alias="originalPrice",
        description="The struck-through list price the seller sets, as displayed. Customers usually pay less than this even without a coupon. Populated whenever the provider has data for the entity.",
    )
    price: str = Field(
        description="The price TikTok Shop showed one visitor for the cheapest variant, as displayed, with the coupons that visitor gets already taken off. That is often a coupon for first-time customers, so it can be well below what others see and can change from call to call. For the price without coupons, read `priceBeforeCoupons`. Populated whenever the provider has data for the entity."
    )
    price_before_coupons: float | None = Field(
        default=None,
        alias="priceBeforeCoupons",
        description="What the product costs without any coupon, in `currency`: the price a returning customer without a coupon pays. A running flash sale is included, because everyone gets it. Equal to `price` when no coupon was taken off. For a product with variants it is the lowest price without coupons among those in stock, which can be another variant than the one `price` belongs to; `variants` has each. Null means unknown, never that there is no coupon: some sources for the US, the UK and Southeast Asia do not report it. Name it in `requireFields` to be served only by a source that does.",
    )
    product_id: str = Field(
        alias="productId",
        description="Populated whenever the provider has data for the entity.",
    )
    rating: float
    review_count: int = Field(alias="reviewCount")
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="TikTok Shop seller id, for joining to the seller's other products. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    seller_location: str | None = Field(
        alias="sellerLocation",
        description="Where the seller is based, or null when the serving source does not report it.",
    )
    seller_name: str = Field(
        alias="sellerName",
        description="Populated whenever the provider has data for the entity.",
    )
    sold_count: int = Field(alias="soldCount")
    specifications: list[TiktokShopProductSpecification] | None = Field(
        default=None,
        description="The product's attribute table as the seller filled it in (brand, flavor, manufacturer and so on); the set of names varies by category. Omitted when the serving source does not report it.",
    )
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None,
        description="Product detail page URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    variants: list[TiktokShopProductVariant] | None = Field(
        default=None,
        description="Every variant of the product, such as one per color and size, each with its own price. A product can have several hundred. Null when the serving source does not report variant prices.",
    )


class TiktokShopProductCoupon(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    amount_off: float | None = Field(
        default=None,
        alias="amountOff",
        description="Fixed amount taken off, in `currency`. Null for a percentage coupon.",
    )
    coupon_id: str = Field(
        alias="couponId", description="TikTok Shop's id of this coupon."
    )
    max_amount_off: float | None = Field(
        default=None,
        alias="maxAmountOff",
        description="The most a percentage coupon takes off, in `currency`. Null for a coupon of a fixed amount.",
    )
    minimum_order: float | None = Field(
        default=None,
        alias="minimumOrder",
        description="Order value from which the coupon works, in `currency`. Null when there is no minimum.",
    )
    new_customers_only: bool | None = Field(
        default=None,
        alias="newCustomersOnly",
        description="True when only first-time customers can use it, of TikTok Shop or of this shop. False when everyone can.",
    )
    percent_off: float | None = Field(
        default=None,
        alias="percentOff",
        description="Percentage taken off, e.g. 60. Null for a coupon of a fixed amount.",
    )
    taken_off_price: bool | None = Field(
        default=None,
        alias="takenOffPrice",
        description="True when this coupon is already taken off `price`. False when `price` is still without it, for example because the order is below its minimum; in the US that is the usual case. Left out when unknown.",
    )


class TiktokShopProductSpecification(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str = Field(description="Attribute name, e.g. Brand.")
    value: str = Field(description="Attribute value as the seller entered it.")


class TiktokShopProductVariant(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    options: list[TiktokShopProductOption] | None = Field(
        default=None,
        description="The choices that make up this variant, such as its color and size.",
    )
    original_price: float | None = Field(
        default=None,
        alias="originalPrice",
        description="This variant's struck-through list price, in `currency`.",
    )
    price: float | None = Field(
        default=None,
        description="This variant's price for one visitor in `currency`, with that visitor's coupons already taken off.",
    )
    price_before_coupons: float | None = Field(
        default=None,
        alias="priceBeforeCoupons",
        description="This variant's price without any coupon, in `currency`. Equal to `price` when no coupon was taken off. Null means unknown, not that there is no coupon.",
    )
    stock: int | None = Field(
        default=None, description="Units of this variant in stock."
    )
    variant_id: str = Field(
        alias="variantId", description="TikTok Shop's id of this variant."
    )


class TiktokShopProductOption(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str = Field(description="Name of the choice, e.g. Size.")
    value: str = Field(description="The value chosen, e.g. M.")


class TiktokShopProductAffiliatesData(BaseModel):
    creators: list[TiktokShopProductAffiliatesCreator] = Field(
        description="Matching TikTok Shop affiliate creators, highest first by the chosen sort."
    )


class TiktokShopProductAffiliatesCreator(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avg_item_price_usd: float | None = Field(
        default=None,
        alias="avgItemPriceUsd",
        description="Average price of the items the creator sold, USD.",
    )
    bio: str | None = Field(default=None, description="The creator's profile bio.")
    categories: list[str] | None = Field(
        default=None,
        description="TikTok Shop categories of the products the creator promotes.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="The creator's display name."
    )
    followers: int | None = Field(default=None, description="Follower count.")
    following: int | None = Field(
        default=None, description="How many accounts the creator follows."
    )
    gmv_growth_pct30d: float | None = Field(
        default=None,
        alias="gmvGrowthPct30d",
        description="Sales growth over the last 30 days against the 30 days before, percent.",
    )
    gmv_growth_pct7d: float | None = Field(
        default=None,
        alias="gmvGrowthPct7d",
        description="Sales growth over the last 7 days against the 7 days before, percent.",
    )
    gmv_growth_pct90d: float | None = Field(
        default=None,
        alias="gmvGrowthPct90d",
        description="Sales growth over the last 90 days against the 90 days before, percent. Often null.",
    )
    gmv_usd30d: float | None = Field(
        default=None,
        alias="gmvUsd30d",
        description="Sales the creator drove in the last 30 days, USD.",
    )
    gmv_usd7d: float | None = Field(
        default=None,
        alias="gmvUsd7d",
        description="Sales (gross merchandise value) the creator drove in the last 7 days, USD.",
    )
    gmv_usd90d: float | None = Field(
        default=None,
        alias="gmvUsd90d",
        description="Sales the creator drove in the last 90 days, USD.",
    )
    gpm_usd: float | None = Field(
        default=None, alias="gpmUsd", description="Sales per 1,000 video views, USD."
    )
    handle: str = Field(
        description="The creator's TikTok username, without the @. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Avatar image URL. Often null.")
    last_promotion_utc: int | None = Field(
        default=None,
        alias="lastPromotionUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. The day the creator last promoted a product.",
    )
    lifetime_gmv_usd: float | None = Field(
        default=None,
        alias="lifetimeGmvUsd",
        description="Sales the creator has driven in total, USD.",
    )
    likes: int | None = Field(
        default=None, description="Total likes across the creator's videos."
    )
    products: list[TiktokShopProductAffiliatesProduct] | None = Field(
        default=None,
        description="Products the creator promotes, with their sales through the creator.",
    )
    products_promoted: int | None = Field(
        default=None,
        alias="productsPromoted",
        description="How many products the creator has promoted.",
    )
    sales_market: str | None = Field(
        default=None,
        alias="salesMarket",
        description="The TikTok Shop market the sales figures are for: US, GB or SG.",
    )
    sec_uid: str | None = Field(
        default=None,
        alias="secUid",
        description="TikTok's secure user id for the creator, accepted by the other TikTok APIs.",
    )
    shops_promoted: int | None = Field(
        default=None,
        alias="shopsPromoted",
        description="How many shops' products the creator has promoted.",
    )
    units_sold: int | None = Field(
        default=None,
        alias="unitsSold",
        description="Units sold through the creator over the requested period.",
    )
    url: str | None = Field(
        default=None, description="The creator's TikTok profile URL."
    )
    verified: bool | None = Field(
        default=None, description="True when the account carries a verified badge."
    )
    videos: int | None = Field(
        default=None, description="How many videos the creator has posted."
    )


class TiktokShopProductAffiliatesProduct(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    gmv_usd30d: float | None = Field(
        default=None,
        alias="gmvUsd30d",
        description="Sales of the product through the creator in the last 30 days, USD.",
    )
    last_promoted_utc: int | None = Field(
        default=None,
        alias="lastPromotedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. The day the creator last promoted the product.",
    )
    name: str | None = Field(default=None, description="Product name.")
    price_usd: float | None = Field(
        default=None, alias="priceUsd", description="Product price, USD."
    )
    product_id: str = Field(alias="productId", description="TikTok Shop product id.")
    seller_id: str | None = Field(
        default=None, alias="sellerId", description="TikTok Shop seller id."
    )
    shop_name: str | None = Field(
        default=None,
        alias="shopName",
        description="Name of the shop selling the product.",
    )
    units_sold30d: int | None = Field(
        default=None,
        alias="unitsSold30d",
        description="Units of the product sold through the creator in the last 30 days.",
    )
    url: str | None = Field(default=None, description="TikTok Shop product page URL.")
    videos: int | None = Field(
        default=None,
        description="How many of the creator's videos promote the product.",
    )


class TiktokShopProductReviewsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool = Field(
        alias="hasMore",
        description="True when more reviews are available beyond this page.",
    )
    rating: float | None = Field(
        description="Overall product score (1-5), or null when the serving source does not report it."
    )
    reviews: list[TiktokShopProductReviewsReview] = Field(
        description="Product reviews. Populated whenever the provider has data for the entity."
    )
    total_reviews: int | None = Field(
        alias="totalReviews",
        description="Total number of reviews for the product, or null when the serving source does not report it.",
    )


class TiktokShopProductReviewsReview(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avatar_url: str | None = Field(
        default=None,
        alias="avatarUrl",
        description="Reviewer's avatar image URL. Signed and short-lived, so the query string is load-bearing and kept intact.",
    )
    country: str = Field(description="Reviewer's country code.")
    created_utc: float = Field(
        alias="createdUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the review was posted. Populated whenever the provider has data for the entity.",
    )
    id: str = Field(
        description="Review identifier. Populated whenever the provider has data for the entity."
    )
    images: list[str] | None = Field(
        default=None,
        description="Photos the reviewer attached, as image URLs; empty when the review has none. Some are signed and short-lived, so the query string is kept intact. Omitted when the serving source does not report review photos.",
    )
    product_id: str | None = Field(
        default=None,
        alias="productId",
        description="Identifier of the reviewed product.",
    )
    rating: float = Field(description="Star rating for this review (1-5).")
    reviewer_name: str = Field(
        alias="reviewerName",
        description="Display name of the reviewer. Populated whenever the provider has data for the entity.",
    )
    sku: str = Field(
        description='Variant bought, e.g. "Color: Black". Populated whenever the provider has data for the entity.'
    )
    text: str = Field(
        description="Review text content. Populated whenever the provider has data for the entity."
    )
    verified_purchase: bool = Field(
        alias="verifiedPurchase",
        description="True when the review is from a verified purchase.",
    )


class TiktokShopSearchData(BaseModel):
    items: list[TiktokShopSearchItem] = Field(
        description="Product records matching the search query, one per product. Populated whenever the provider has data for the entity."
    )


class TiktokShopSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str | None = Field(
        default=None, description="ISO currency name, e.g. USD."
    )
    discount_pct: float | None = Field(
        default=None,
        alias="discountPct",
        description="Discount off the original price as a percentage, e.g. 10 for 10% off. Omitted when the product is not discounted.",
    )
    image: str | None = Field(default=None, description="Product image URL.")
    original_price: float | None = Field(
        default=None,
        alias="originalPrice",
        description="Pre-discount list price. Omitted when the product is not on sale.",
    )
    price: float | None = Field(
        default=None,
        description="The price TikTok Shop showed one visitor. It can have a coupon already taken off, often one for first-time customers, so it can be well below what others see and can change from call to call. For the price without coupons, ask `tiktok_shop.product` for the product and read `priceBeforeCoupons`.",
    )
    product_id: str = Field(
        alias="productId",
        description="TikTok Shop product id. Populated whenever the provider has data for the entity.",
    )
    rating: float | None = Field(
        default=None,
        description="Average review score. Omitted when the product has no rating yet.",
    )
    review_count: int | None = Field(
        default=None,
        alias="reviewCount",
        description="Number of reviews. Omitted when the lane that served this request does not report it.",
    )
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="TikTok Shop seller id, for joining to the seller's other products.",
    )
    shop_name: str | None = Field(
        default=None, alias="shopName", description="Seller shop name."
    )
    sold_count: int | None = Field(
        default=None, alias="soldCount", description="Units sold."
    )
    title: str = Field(
        description="Product title. Populated whenever the provider has data for the entity."
    )
    url: str | None = Field(
        default=None,
        description="Canonical product detail page URL. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )


class TiktokShopSearchAffiliatesData(BaseModel):
    creators: list[TiktokShopSearchAffiliatesCreator] = Field(
        description="Matching TikTok Shop affiliate creators, highest first by the chosen sort."
    )


class TiktokShopSearchAffiliatesCreator(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avg_item_price_usd: float | None = Field(
        default=None,
        alias="avgItemPriceUsd",
        description="Average price of the items the creator sold, USD.",
    )
    bio: str | None = Field(default=None, description="The creator's profile bio.")
    categories: list[str] | None = Field(
        default=None,
        description="TikTok Shop categories of the products the creator promotes.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="The creator's display name."
    )
    followers: int | None = Field(default=None, description="Follower count.")
    following: int | None = Field(
        default=None, description="How many accounts the creator follows."
    )
    gmv_growth_pct30d: float | None = Field(
        default=None,
        alias="gmvGrowthPct30d",
        description="Sales growth over the last 30 days against the 30 days before, percent.",
    )
    gmv_growth_pct7d: float | None = Field(
        default=None,
        alias="gmvGrowthPct7d",
        description="Sales growth over the last 7 days against the 7 days before, percent.",
    )
    gmv_growth_pct90d: float | None = Field(
        default=None,
        alias="gmvGrowthPct90d",
        description="Sales growth over the last 90 days against the 90 days before, percent. Often null.",
    )
    gmv_usd30d: float | None = Field(
        default=None,
        alias="gmvUsd30d",
        description="Sales the creator drove in the last 30 days, USD.",
    )
    gmv_usd7d: float | None = Field(
        default=None,
        alias="gmvUsd7d",
        description="Sales (gross merchandise value) the creator drove in the last 7 days, USD.",
    )
    gmv_usd90d: float | None = Field(
        default=None,
        alias="gmvUsd90d",
        description="Sales the creator drove in the last 90 days, USD.",
    )
    gpm_usd: float | None = Field(
        default=None, alias="gpmUsd", description="Sales per 1,000 video views, USD."
    )
    handle: str = Field(
        description="The creator's TikTok username, without the @. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Avatar image URL. Often null.")
    last_promotion_utc: int | None = Field(
        default=None,
        alias="lastPromotionUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. The day the creator last promoted a product.",
    )
    lifetime_gmv_usd: float | None = Field(
        default=None,
        alias="lifetimeGmvUsd",
        description="Sales the creator has driven in total, USD.",
    )
    likes: int | None = Field(
        default=None, description="Total likes across the creator's videos."
    )
    products: list[TiktokShopSearchAffiliatesProduct] | None = Field(
        default=None,
        description="Products the creator promotes, with their sales through the creator.",
    )
    products_promoted: int | None = Field(
        default=None,
        alias="productsPromoted",
        description="How many products the creator has promoted.",
    )
    sales_market: str | None = Field(
        default=None,
        alias="salesMarket",
        description="The TikTok Shop market the sales figures are for: US, GB or SG.",
    )
    sec_uid: str | None = Field(
        default=None,
        alias="secUid",
        description="TikTok's secure user id for the creator, accepted by the other TikTok APIs.",
    )
    shops_promoted: int | None = Field(
        default=None,
        alias="shopsPromoted",
        description="How many shops' products the creator has promoted.",
    )
    units_sold: int | None = Field(
        default=None,
        alias="unitsSold",
        description="Units sold through the creator over the requested period.",
    )
    url: str | None = Field(
        default=None, description="The creator's TikTok profile URL."
    )
    verified: bool | None = Field(
        default=None, description="True when the account carries a verified badge."
    )
    videos: int | None = Field(
        default=None, description="How many videos the creator has posted."
    )


class TiktokShopSearchAffiliatesProduct(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    gmv_usd30d: float | None = Field(
        default=None,
        alias="gmvUsd30d",
        description="Sales of the product through the creator in the last 30 days, USD.",
    )
    last_promoted_utc: int | None = Field(
        default=None,
        alias="lastPromotedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. The day the creator last promoted the product.",
    )
    name: str | None = Field(default=None, description="Product name.")
    price_usd: float | None = Field(
        default=None, alias="priceUsd", description="Product price, USD."
    )
    product_id: str = Field(alias="productId", description="TikTok Shop product id.")
    seller_id: str | None = Field(
        default=None, alias="sellerId", description="TikTok Shop seller id."
    )
    shop_name: str | None = Field(
        default=None,
        alias="shopName",
        description="Name of the shop selling the product.",
    )
    units_sold30d: int | None = Field(
        default=None,
        alias="unitsSold30d",
        description="Units of the product sold through the creator in the last 30 days.",
    )
    url: str | None = Field(default=None, description="TikTok Shop product page URL.")
    videos: int | None = Field(
        default=None,
        description="How many of the creator's videos promote the product.",
    )


class TiktokShopSearchSuggestionsData(BaseModel):
    model_config = ConfigDict(extra="allow")

    suggestions: list[str] = Field(
        description="Autocomplete terms TikTok Shop suggests for the seed keyword, most relevant first. Populated whenever the provider has data for the entity."
    )


class TiktokShopShopProductsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_more: bool = Field(alias="hasMore")
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of products, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    product_count: int | None = Field(
        alias="productCount",
        description="Number of products the store has on sale, or null when the serving source does not report it.",
    )
    products: list[TiktokShopShopProductsProduct] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    shop_name: str = Field(
        alias="shopName",
        description="Populated whenever the provider has data for the entity.",
    )
    shop_rating: float | None = Field(
        alias="shopRating",
        description="The store's rating out of 5, or null when the serving source does not report it.",
    )
    sold_count: int | None = Field(
        alias="soldCount",
        description="Units the store has sold across all its products, or null when the serving source does not report it.",
    )


class TiktokShopShopProductsProduct(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str
    discount_pct: float | None = Field(
        default=None,
        alias="discountPct",
        description="Discount off the original price as a percentage, e.g. 10 for 10% off. Omitted when the product is not discounted.",
    )
    image: str | None = Field(default=None, description="Product image URL.")
    original_price: float | None = Field(
        alias="originalPrice",
        description="Pre-discount list price, or null when the product is not on sale.",
    )
    price: float = Field(
        description="The price TikTok Shop showed one visitor. It can have a coupon already taken off, often one for first-time customers, so it can be well below what others see and can change from call to call. For the price without coupons, ask `tiktok_shop.product` for the product and read `priceBeforeCoupons`."
    )
    product_id: str = Field(
        alias="productId",
        description="Populated whenever the provider has data for the entity.",
    )
    rating: float | None = Field(
        description="Average review score out of 5, or null when the product has no rating yet."
    )
    review_count: int = Field(alias="reviewCount")
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="TikTok Shop seller id, for joining to the seller's other products. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    sold_count: int = Field(alias="soldCount")
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class TiktokShopSimilarAffiliatesData(BaseModel):
    creators: list[TiktokShopSimilarAffiliatesCreator] = Field(
        description="Matching TikTok Shop affiliate creators, highest first by the chosen sort."
    )


class TiktokShopSimilarAffiliatesCreator(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    avg_item_price_usd: float | None = Field(
        default=None,
        alias="avgItemPriceUsd",
        description="Average price of the items the creator sold, USD.",
    )
    bio: str | None = Field(default=None, description="The creator's profile bio.")
    categories: list[str] | None = Field(
        default=None,
        description="TikTok Shop categories of the products the creator promotes.",
    )
    display_name: str | None = Field(
        default=None, alias="displayName", description="The creator's display name."
    )
    followers: int | None = Field(default=None, description="Follower count.")
    following: int | None = Field(
        default=None, description="How many accounts the creator follows."
    )
    gmv_growth_pct30d: float | None = Field(
        default=None,
        alias="gmvGrowthPct30d",
        description="Sales growth over the last 30 days against the 30 days before, percent.",
    )
    gmv_growth_pct7d: float | None = Field(
        default=None,
        alias="gmvGrowthPct7d",
        description="Sales growth over the last 7 days against the 7 days before, percent.",
    )
    gmv_growth_pct90d: float | None = Field(
        default=None,
        alias="gmvGrowthPct90d",
        description="Sales growth over the last 90 days against the 90 days before, percent. Often null.",
    )
    gmv_usd30d: float | None = Field(
        default=None,
        alias="gmvUsd30d",
        description="Sales the creator drove in the last 30 days, USD.",
    )
    gmv_usd7d: float | None = Field(
        default=None,
        alias="gmvUsd7d",
        description="Sales (gross merchandise value) the creator drove in the last 7 days, USD.",
    )
    gmv_usd90d: float | None = Field(
        default=None,
        alias="gmvUsd90d",
        description="Sales the creator drove in the last 90 days, USD.",
    )
    gpm_usd: float | None = Field(
        default=None, alias="gpmUsd", description="Sales per 1,000 video views, USD."
    )
    handle: str = Field(
        description="The creator's TikTok username, without the @. Populated whenever the provider has data for the entity."
    )
    image: str | None = Field(default=None, description="Avatar image URL. Often null.")
    last_promotion_utc: int | None = Field(
        default=None,
        alias="lastPromotionUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. The day the creator last promoted a product.",
    )
    lifetime_gmv_usd: float | None = Field(
        default=None,
        alias="lifetimeGmvUsd",
        description="Sales the creator has driven in total, USD.",
    )
    likes: int | None = Field(
        default=None, description="Total likes across the creator's videos."
    )
    products: list[TiktokShopSimilarAffiliatesProduct] | None = Field(
        default=None,
        description="Products the creator promotes, with their sales through the creator.",
    )
    products_promoted: int | None = Field(
        default=None,
        alias="productsPromoted",
        description="How many products the creator has promoted.",
    )
    sales_market: str | None = Field(
        default=None,
        alias="salesMarket",
        description="The TikTok Shop market the sales figures are for: US, GB or SG.",
    )
    sec_uid: str | None = Field(
        default=None,
        alias="secUid",
        description="TikTok's secure user id for the creator, accepted by the other TikTok APIs.",
    )
    shops_promoted: int | None = Field(
        default=None,
        alias="shopsPromoted",
        description="How many shops' products the creator has promoted.",
    )
    units_sold: int | None = Field(
        default=None,
        alias="unitsSold",
        description="Units sold through the creator over the requested period.",
    )
    url: str | None = Field(
        default=None, description="The creator's TikTok profile URL."
    )
    verified: bool | None = Field(
        default=None, description="True when the account carries a verified badge."
    )
    videos: int | None = Field(
        default=None, description="How many videos the creator has posted."
    )


class TiktokShopSimilarAffiliatesProduct(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    gmv_usd30d: float | None = Field(
        default=None,
        alias="gmvUsd30d",
        description="Sales of the product through the creator in the last 30 days, USD.",
    )
    last_promoted_utc: int | None = Field(
        default=None,
        alias="lastPromotedUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. The day the creator last promoted the product.",
    )
    name: str | None = Field(default=None, description="Product name.")
    price_usd: float | None = Field(
        default=None, alias="priceUsd", description="Product price, USD."
    )
    product_id: str = Field(alias="productId", description="TikTok Shop product id.")
    seller_id: str | None = Field(
        default=None, alias="sellerId", description="TikTok Shop seller id."
    )
    shop_name: str | None = Field(
        default=None,
        alias="shopName",
        description="Name of the shop selling the product.",
    )
    units_sold30d: int | None = Field(
        default=None,
        alias="unitsSold30d",
        description="Units of the product sold through the creator in the last 30 days.",
    )
    url: str | None = Field(default=None, description="TikTok Shop product page URL.")
    videos: int | None = Field(
        default=None,
        description="How many of the creator's videos promote the product.",
    )


class TiktokShopUserShowcaseData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of products, or null when this lane has no more. Pass it back as cursor to continue.",
    )
    products: list[TiktokShopUserShowcaseProduct] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class TiktokShopUserShowcaseProduct(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str
    discount_pct: float | None = Field(
        default=None,
        alias="discountPct",
        description="Discount off the original price as a percentage, e.g. 10 for 10% off. Omitted when the product is not discounted.",
    )
    image_url: str = Field(
        alias="imageUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    original_price: str | None = Field(
        alias="originalPrice",
        description="Pre-discount list price, or null when the product is not on sale.",
    )
    price: str
    product_id: str = Field(
        alias="productId",
        description="Populated whenever the provider has data for the entity.",
    )
    rating: float | None = Field(
        description="Average review score out of 5, or null when the product has no rating yet."
    )
    review_count: int = Field(alias="reviewCount")
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="Identifier of the seller listing the product.",
    )
    sold_count: int = Field(alias="soldCount")
    title: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class TiktokShopNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def categories(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopCategoriesInput],
    ) -> RunResult[TiktokShopCategoriesData]:
        """TikTok Shop Categories

        List the TikTok Shop category tree for a market: top-level categories with
        ids, slugs, and images, each with its child categories.

        Example:
            res = client.tiktok_shop.categories(region="US")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.categories", dict(input), options
        )
        return parse_run_result(raw, TiktokShopCategoriesData)

    def creator(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopCreatorInput],
    ) -> RunResult[TiktokShopCreatorData]:
        """TikTok Shop Creator

        TikTok Shop creator performance by handle: GMV range, promoted product
        count, brand collaborations, follower age/gender/location demographics,
        category GMV split, and video versus live engagement. When the creator has
        not been collected yet, a second source answers with a shorter record:
        handle, display name, avatar, region, bio, followers, the last 30 days GMV
        range and category names, with every other field null. That lookup costs
        $12.02 per 1,000 calls. Name a field of the full record in requireFields to
        never get the shorter one. A creator neither source has fails while the data
        is still being collected; that call is charged at cost, a little less than a
        found creator.

        Example:
            res = client.tiktok_shop.creator(handle="golinutrition")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.creator", dict(input), options
        )
        return parse_run_result(raw, TiktokShopCreatorData)

    def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopProductInput],
    ) -> RunResult[TiktokShopProductData]:
        """TikTok Shop Product

        Fetch TikTok Shop product details (title, price, sales, seller, and ratings)
        from a product URL.

        Example:
            res = client.tiktok_shop.product(url="https://www.tiktok.com/shop/pdp/goli-ashwagandha-gummies-with-vitamin-d-ksm-66-vegan-non-gmo/1729587769570529799")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.product", dict(input), options
        )
        return parse_run_result(raw, TiktokShopProductData)

    def product_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopProductAffiliatesInput],
    ) -> RunResult[TiktokShopProductAffiliatesData]:
        """TikTok Shop Product Affiliates

        Find the TikTok creators who promote a TikTok Shop product, with the sales
        each drives and the other products they promote. Charged per creator
        returned.

        Example:
            res = client.tiktok_shop.product_affiliates(limit=2, url="https://shop.tiktok.com/us/pdp/1732321194921726640")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.product_affiliates", dict(input), options
        )
        return parse_run_result(raw, TiktokShopProductAffiliatesData)

    def product_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopProductReviewsInput],
    ) -> RunResult[TiktokShopProductReviewsData]:
        """TikTok Shop Product Reviews

        Fetch customer reviews for a TikTok Shop product by URL (rating, text,
        reviewer, country, and verified-purchase flag).

        Example:
            res = client.tiktok_shop.product_reviews(url="https://www.tiktok.com/shop/pdp/cat-nail-clipper-by-potaroma-adjustable-sizes-built-in-file-safe-for-kittens-cats/1731578642912612516")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.product_reviews", dict(input), options
        )
        return parse_run_result(raw, TiktokShopProductReviewsData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSearchInput],
    ) -> RunResult[TiktokShopSearchData]:
        """TikTok Shop Search

        Search TikTok Shop products by keyword across 15 countries: price, sales,
        rating, and seller info per product, in one normalized response.

        Example:
            res = client.tiktok_shop.search(limit=3, query="phone case")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.search", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSearchData)

    def search_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSearchAffiliatesInput],
    ) -> RunResult[TiktokShopSearchAffiliatesData]:
        """TikTok Shop Affiliate Search

        Find TikTok Shop affiliate creators ranked by the sales they drive, their
        sales growth or their followers, filtered by market, category, sales,
        followers and engagement. Each creator comes with their sales figures and
        the products they promote. Charged per creator returned.

        Example:
            res = client.tiktok_shop.search_affiliates(limit=2, markets="US")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.search_affiliates", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSearchAffiliatesData)

    def search_suggestions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSearchSuggestionsInput],
    ) -> RunResult[TiktokShopSearchSuggestionsData]:
        """TikTok Shop Search Suggestions

        Get TikTok Shop search autocomplete terms for a keyword: the long-tail
        queries shoppers actually type, for keyword and demand research.

        Example:
            res = client.tiktok_shop.search_suggestions(country="US", query="ashwagandha gummies")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.search_suggestions", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSearchSuggestionsData)

    def shop_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopShopProductsInput],
    ) -> RunResult[TiktokShopShopProductsData]:
        """TikTok Shop Store Products

        List every product of a TikTok Shop store by URL (title, price, sales, and
        rating per product plus shop-level stats) with cursor pagination.

        Example:
            res = client.tiktok_shop.shop_products(url="https://www.tiktok.com/shop/store/goli-nutrition/7495794203056835079")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.shop_products", dict(input), options
        )
        return parse_run_result(raw, TiktokShopShopProductsData)

    def iter_shop_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopShopProductsInput],
    ) -> Paginator[TiktokShopShopProductsProduct, TiktokShopShopProductsData]:
        """Iterate TikTok Shop Store Products results, following pagination cursors.

        Yields validated `TiktokShopShopProductsProduct` items from the `products` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "tiktok_shop.shop_products",
            dict(input),
            "products",
            item_model=TiktokShopShopProductsProduct,
            data_model=TiktokShopShopProductsData,
            bare=False,
            options=options,
        )

    def similar_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSimilarAffiliatesInput],
    ) -> RunResult[TiktokShopSimilarAffiliatesData]:
        """TikTok Shop Similar Affiliates

        Describe a product and find the TikTok Shop affiliate creators who promote
        products like it, with their sales figures and the products they promote.
        Charged per creator returned.

        Example:
            res = client.tiktok_shop.similar_affiliates(limit=2, query="vitamin C face serum")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.similar_affiliates", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSimilarAffiliatesData)

    def user_showcase(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopUserShowcaseInput],
    ) -> RunResult[TiktokShopUserShowcaseData]:
        """TikTok Shop User Showcase

        List the TikTok Shop products a creator showcases (title, price, rating, and
        sales per product).

        Example:
            res = client.tiktok_shop.user_showcase(handle="mrtiktokreviews")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.user_showcase", dict(input), options
        )
        return parse_run_result(raw, TiktokShopUserShowcaseData)

    def iter_user_showcase(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopUserShowcaseInput],
    ) -> Paginator[TiktokShopUserShowcaseProduct, TiktokShopUserShowcaseData]:
        """Iterate TikTok Shop User Showcase results, following pagination cursors.

        Yields validated `TiktokShopUserShowcaseProduct` items from the `products` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "tiktok_shop.user_showcase",
            dict(input),
            "products",
            item_model=TiktokShopUserShowcaseProduct,
            data_model=TiktokShopUserShowcaseData,
            bare=False,
            options=options,
        )


class AsyncTiktokShopNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def categories(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopCategoriesInput],
    ) -> RunResult[TiktokShopCategoriesData]:
        """TikTok Shop Categories

        List the TikTok Shop category tree for a market: top-level categories with
        ids, slugs, and images, each with its child categories.

        Example:
            res = client.tiktok_shop.categories(region="US")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.categories", dict(input), options
        )
        return parse_run_result(raw, TiktokShopCategoriesData)

    async def creator(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopCreatorInput],
    ) -> RunResult[TiktokShopCreatorData]:
        """TikTok Shop Creator

        TikTok Shop creator performance by handle: GMV range, promoted product
        count, brand collaborations, follower age/gender/location demographics,
        category GMV split, and video versus live engagement. When the creator has
        not been collected yet, a second source answers with a shorter record:
        handle, display name, avatar, region, bio, followers, the last 30 days GMV
        range and category names, with every other field null. That lookup costs
        $12.02 per 1,000 calls. Name a field of the full record in requireFields to
        never get the shorter one. A creator neither source has fails while the data
        is still being collected; that call is charged at cost, a little less than a
        found creator.

        Example:
            res = client.tiktok_shop.creator(handle="golinutrition")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.creator", dict(input), options
        )
        return parse_run_result(raw, TiktokShopCreatorData)

    async def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopProductInput],
    ) -> RunResult[TiktokShopProductData]:
        """TikTok Shop Product

        Fetch TikTok Shop product details (title, price, sales, seller, and ratings)
        from a product URL.

        Example:
            res = client.tiktok_shop.product(url="https://www.tiktok.com/shop/pdp/goli-ashwagandha-gummies-with-vitamin-d-ksm-66-vegan-non-gmo/1729587769570529799")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.product", dict(input), options
        )
        return parse_run_result(raw, TiktokShopProductData)

    async def product_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopProductAffiliatesInput],
    ) -> RunResult[TiktokShopProductAffiliatesData]:
        """TikTok Shop Product Affiliates

        Find the TikTok creators who promote a TikTok Shop product, with the sales
        each drives and the other products they promote. Charged per creator
        returned.

        Example:
            res = client.tiktok_shop.product_affiliates(limit=2, url="https://shop.tiktok.com/us/pdp/1732321194921726640")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.product_affiliates", dict(input), options
        )
        return parse_run_result(raw, TiktokShopProductAffiliatesData)

    async def product_reviews(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopProductReviewsInput],
    ) -> RunResult[TiktokShopProductReviewsData]:
        """TikTok Shop Product Reviews

        Fetch customer reviews for a TikTok Shop product by URL (rating, text,
        reviewer, country, and verified-purchase flag).

        Example:
            res = client.tiktok_shop.product_reviews(url="https://www.tiktok.com/shop/pdp/cat-nail-clipper-by-potaroma-adjustable-sizes-built-in-file-safe-for-kittens-cats/1731578642912612516")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.product_reviews", dict(input), options
        )
        return parse_run_result(raw, TiktokShopProductReviewsData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSearchInput],
    ) -> RunResult[TiktokShopSearchData]:
        """TikTok Shop Search

        Search TikTok Shop products by keyword across 15 countries: price, sales,
        rating, and seller info per product, in one normalized response.

        Example:
            res = client.tiktok_shop.search(limit=3, query="phone case")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.search", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSearchData)

    async def search_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSearchAffiliatesInput],
    ) -> RunResult[TiktokShopSearchAffiliatesData]:
        """TikTok Shop Affiliate Search

        Find TikTok Shop affiliate creators ranked by the sales they drive, their
        sales growth or their followers, filtered by market, category, sales,
        followers and engagement. Each creator comes with their sales figures and
        the products they promote. Charged per creator returned.

        Example:
            res = client.tiktok_shop.search_affiliates(limit=2, markets="US")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.search_affiliates", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSearchAffiliatesData)

    async def search_suggestions(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSearchSuggestionsInput],
    ) -> RunResult[TiktokShopSearchSuggestionsData]:
        """TikTok Shop Search Suggestions

        Get TikTok Shop search autocomplete terms for a keyword: the long-tail
        queries shoppers actually type, for keyword and demand research.

        Example:
            res = client.tiktok_shop.search_suggestions(country="US", query="ashwagandha gummies")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.search_suggestions", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSearchSuggestionsData)

    async def shop_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopShopProductsInput],
    ) -> RunResult[TiktokShopShopProductsData]:
        """TikTok Shop Store Products

        List every product of a TikTok Shop store by URL (title, price, sales, and
        rating per product plus shop-level stats) with cursor pagination.

        Example:
            res = client.tiktok_shop.shop_products(url="https://www.tiktok.com/shop/store/goli-nutrition/7495794203056835079")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.shop_products", dict(input), options
        )
        return parse_run_result(raw, TiktokShopShopProductsData)

    def iter_shop_products(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopShopProductsInput],
    ) -> AsyncPaginator[TiktokShopShopProductsProduct, TiktokShopShopProductsData]:
        """Iterate TikTok Shop Store Products results, following pagination cursors.

        Yields validated `TiktokShopShopProductsProduct` items from the `products` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "tiktok_shop.shop_products",
            dict(input),
            "products",
            item_model=TiktokShopShopProductsProduct,
            data_model=TiktokShopShopProductsData,
            bare=False,
            options=options,
        )

    async def similar_affiliates(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopSimilarAffiliatesInput],
    ) -> RunResult[TiktokShopSimilarAffiliatesData]:
        """TikTok Shop Similar Affiliates

        Describe a product and find the TikTok Shop affiliate creators who promote
        products like it, with their sales figures and the products they promote.
        Charged per creator returned.

        Example:
            res = client.tiktok_shop.similar_affiliates(limit=2, query="vitamin C face serum")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.similar_affiliates", dict(input), options
        )
        return parse_run_result(raw, TiktokShopSimilarAffiliatesData)

    async def user_showcase(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopUserShowcaseInput],
    ) -> RunResult[TiktokShopUserShowcaseData]:
        """TikTok Shop User Showcase

        List the TikTok Shop products a creator showcases (title, price, rating, and
        sales per product).

        Example:
            res = client.tiktok_shop.user_showcase(handle="mrtiktokreviews")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "tiktok_shop.user_showcase", dict(input), options
        )
        return parse_run_result(raw, TiktokShopUserShowcaseData)

    def iter_user_showcase(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TiktokShopUserShowcaseInput],
    ) -> AsyncPaginator[TiktokShopUserShowcaseProduct, TiktokShopUserShowcaseData]:
        """Iterate TikTok Shop User Showcase results, following pagination cursors.

        Yields validated `TiktokShopUserShowcaseProduct` items from the `products` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "tiktok_shop.user_showcase",
            dict(input),
            "products",
            item_model=TiktokShopUserShowcaseProduct,
            data_model=TiktokShopUserShowcaseData,
            bare=False,
            options=options,
        )
