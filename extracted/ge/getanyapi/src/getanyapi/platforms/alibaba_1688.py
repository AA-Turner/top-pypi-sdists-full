# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the alibaba_1688 platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class Alibaba1688ProductInput(TypedDict, total=False):
    """Input for 1688 Product."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    productId: Required[str]
    """1688 offer id, the number in the offer URL (https://detail.1688.com/offer/<id>.html), e.g. 873514490218. The 1688 Search SKU returns it as productId."""
    requireFields: NotRequired[list[Literal["video"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `video`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class Alibaba1688SearchInput(TypedDict, total=False):
    """Input for 1688 Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keywords in English or Chinese, e.g. "bluetooth earbuds"; English keywords return matching Chinese listings."""
    requireFields: NotRequired[list[Literal["isSponsored", "unit"] | str]]
    """Optional; omit it and routing is unchanged, with the cheapest source serving. Name the output fields this request must be able to return, for example `isSponsored`, and it is served only by a source that returns every one of them. Fields you do not name are still returned whenever the serving source has them. This can raise your price: when the cheapest source cannot return a named field, a dearer source serves, and you are quoted and charged its price. Naming a combination that no single source returns together is refused as invalid input, with no charge."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class Alibaba1688ProductData(BaseModel):
    items: list[Alibaba1688ProductItem] = Field(
        description="Offer detail records (one per requested offer). Populated whenever the provider has data for the entity."
    )


class Alibaba1688ProductItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str | None = Field(
        default=None,
        description='Price currency code, normally "CNY". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    images: list[str] = Field(description="All offer image URLs, primary first.")
    max_price: float | None = Field(
        default=None,
        alias="maxPrice",
        description="Highest variant price, or null when the serving source does not report it.",
    )
    min_order_quantity: int | None = Field(
        default=None,
        alias="minOrderQuantity",
        description="Fewest units one order may buy, or null when not shown.",
    )
    price: float | None = Field(
        default=None,
        description="Lowest wholesale price, in the currency given, or null when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_id: str = Field(
        alias="productId",
        description="1688 offer id. Populated whenever the provider has data for the entity.",
    )
    quantity_available: int | None = Field(
        default=None,
        alias="quantityAvailable",
        description="Units in stock across all variants, or null when not shown.",
    )
    sold_count: int | None = Field(
        default=None,
        alias="soldCount",
        description="Units sold, or null when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    specifications: list[Alibaba1688ProductSpecification] = Field(
        description="Offer attributes as name and value pairs, in Chinese."
    )
    supplier_name: str | None = Field(
        default=None,
        alias="supplierName",
        description="Supplier company name, or null when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    title: str = Field(
        description="Offer title, usually in Chinese. Populated whenever the provider has data for the entity."
    )
    unit: str | None = Field(
        default=None,
        description='Selling unit as 1688 shows it, e.g. "件" (piece), or null when not shown.',
    )
    url: str = Field(
        description="1688 offer page URL (https://detail.1688.com/offer/<id>.html). Populated whenever the provider has data for the entity."
    )
    variants: list[Alibaba1688ProductVariant] = Field(
        description="Every variant (SKU) of the offer with its own price and stock."
    )
    video: str | None = Field(
        default=None,
        description="Offer video URL, or null when the offer has none or the serving source does not report it.",
    )


class Alibaba1688ProductSpecification(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str | None = Field(default=None, description="Attribute name.")
    value: str | None = Field(default=None, description="Attribute value.")


class Alibaba1688ProductVariant(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    image: str | None = Field(
        default=None,
        description="Image of this variant, or null when it has none or the serving source does not report it.",
    )
    name: str | None = Field(
        default=None,
        description='The variant\'s options as 1688 names them, e.g. "Pro6蓝牙耳机 白色", or null when not shown.',
    )
    price: float | None = Field(
        default=None, description="Price of this variant, or null when not shown."
    )
    quantity_available: int | None = Field(
        default=None,
        alias="quantityAvailable",
        description="Units of this variant in stock, or null when not shown.",
    )
    sku_id: str = Field(alias="skuId", description="1688 variant id.")


class Alibaba1688SearchData(BaseModel):
    items: list[Alibaba1688SearchItem] = Field(
        description="Matching 1688 offers, about 20 per search. Populated whenever the provider has data for the entity."
    )


class Alibaba1688SearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    currency: str | None = Field(
        default=None,
        description='Price currency code, normally "CNY", or null when no price is shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    image: str | None = Field(
        default=None,
        description="Primary offer image URL, or null when the card shows none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    is_sponsored: bool | None = Field(
        default=None,
        alias="isSponsored",
        description="True when the card is a paid placement, or null when the serving source does not report it.",
    )
    price: float | None = Field(
        default=None,
        description="Lowest wholesale price, in the currency given, or null when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_id: str = Field(
        alias="productId",
        description="1688 offer id, the number in the offer URL; pass it to the 1688 Product SKU. Populated whenever the provider has data for the entity.",
    )
    repurchase_rate: float | None = Field(
        default=None,
        alias="repurchaseRate",
        description="Share of buyers who ordered again, in percent (34.18 means 34.18%), or null when not shown.",
    )
    service_tags: list[str] = Field(
        alias="serviceTags",
        description='Service badges 1688 shows on the offer, in Chinese, e.g. "48H发货" (ships in 48 hours); empty when none.',
    )
    supplier_name: str | None = Field(
        default=None,
        alias="supplierName",
        description="Supplier company name, or null when not shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    supplier_years: int | None = Field(
        default=None,
        alias="supplierYears",
        description="Years the supplier has sold on 1688, or null when not shown.",
    )
    title: str = Field(
        description="Offer title, usually in Chinese. Populated whenever the provider has data for the entity."
    )
    unit: str | None = Field(
        default=None,
        description='Selling unit as 1688 shows it, e.g. "件" (piece), or null when the serving source does not report it.',
    )
    url: str = Field(
        description="1688 offer page URL (https://detail.1688.com/offer/<id>.html). Populated whenever the provider has data for the entity."
    )


class Alibaba1688Namespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[Alibaba1688ProductInput],
    ) -> RunResult[Alibaba1688ProductData]:
        """1688 Product

        Look up one 1688.com wholesale offer by id and get its CNY price, minimum
        order, stock, units sold, supplier, specifications and every variant with
        its own price and stock in one normalized response.

        Example:
            res = client.alibaba_1688.product(productId="873514490218")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "alibaba_1688.product", dict(input), options
        )
        return parse_run_result(raw, Alibaba1688ProductData)

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[Alibaba1688SearchInput],
    ) -> RunResult[Alibaba1688SearchData]:
        """1688 Search

        Search 1688.com, Alibaba's China wholesale marketplace, by keyword (English
        or Chinese) and get title, wholesale price in CNY, supplier, supplier years
        and repurchase rate for each offer in one normalized response.

        Example:
            res = client.alibaba_1688.search(query="bluetooth earbuds")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "alibaba_1688.search", dict(input), options
        )
        return parse_run_result(raw, Alibaba1688SearchData)


class AsyncAlibaba1688Namespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[Alibaba1688ProductInput],
    ) -> RunResult[Alibaba1688ProductData]:
        """1688 Product

        Look up one 1688.com wholesale offer by id and get its CNY price, minimum
        order, stock, units sold, supplier, specifications and every variant with
        its own price and stock in one normalized response.

        Example:
            res = client.alibaba_1688.product(productId="873514490218")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "alibaba_1688.product", dict(input), options
        )
        return parse_run_result(raw, Alibaba1688ProductData)

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[Alibaba1688SearchInput],
    ) -> RunResult[Alibaba1688SearchData]:
        """1688 Search

        Search 1688.com, Alibaba's China wholesale marketplace, by keyword (English
        or Chinese) and get title, wholesale price in CNY, supplier, supplier years
        and repurchase rate for each offer in one normalized response.

        Example:
            res = client.alibaba_1688.search(query="bluetooth earbuds")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "alibaba_1688.search", dict(input), options
        )
        return parse_run_result(raw, Alibaba1688SearchData)
