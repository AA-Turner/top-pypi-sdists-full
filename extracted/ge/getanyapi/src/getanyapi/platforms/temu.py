# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the temu platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class TemuProductInput(TypedDict, total=False):
    """Input for Temu Product."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    productId: Required[str]
    """Temu product id (goods_id), the goods_id in the product URL (https://www.temu.com/goods.html?goods_id=<id>), e.g. 607587797956228. The Temu Search SKU returns it as productId."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TemuSearchInput(TypedDict, total=False):
    """Input for Temu Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    page: NotRequired[int]
    """1-based results page of up to 40 products, 1 to 10. Each page is billed as one request. Range: 1 to 10. Default: 1."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Search keywords, e.g. "phone case"."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class TemuProductData(BaseModel):
    items: list[TemuProductItem] = Field(
        description="Product detail records (one per requested product). Populated whenever the provider has data for the entity."
    )


class TemuProductItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    brand: str | None = Field(
        default=None, description="Brand name, or null when the product has none."
    )
    currency: str | None = Field(
        default=None,
        description='Price currency code, e.g. "USD". Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    images: list[str] = Field(description="All product image URLs, primary first.")
    local_warehouse: bool | None = Field(
        default=None,
        alias="localWarehouse",
        description="True when the product ships from a US warehouse, or null when not shown.",
    )
    max_price: float | None = Field(
        default=None,
        alias="maxPrice",
        description="High end of the price range Temu's storefront shows, or null when not shown. A variant can be priced higher; each variant's own price is in variants.",
    )
    price: float | None = Field(
        default=None,
        description="Headline price in USD, the low end of the price range Temu's storefront shows, or null when no price is shown. A variant can be priced lower; each variant's own price is in variants. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_id: str = Field(
        alias="productId",
        description="Temu product id (goods_id). Populated whenever the provider has data for the entity.",
    )
    rating: float | None = Field(
        default=None,
        description="Average customer rating, 0-5, or null when the product is unrated.",
    )
    reviews_count: int | None = Field(
        default=None,
        alias="reviewsCount",
        description="Number of customer reviews, or null when not shown.",
    )
    seller_id: str | None = Field(
        default=None,
        alias="sellerId",
        description="Temu seller id, or null when not shown.",
    )
    seller_name: str | None = Field(
        default=None,
        alias="sellerName",
        description="Temu seller (store) name, or null when not shown.",
    )
    sold_count: int | None = Field(
        default=None,
        alias="soldCount",
        description="Units sold, from Temu's rounded figure (1.1K+ comes back as 1100); null when not shown.",
    )
    sold_out: bool | None = Field(
        default=None,
        alias="soldOut",
        description="True when every variant is sold out, or null when not shown.",
    )
    specifications: list[TemuProductSpecification] = Field(
        description="Product attributes, each a name with one or more values, e.g. Main Material: TPU."
    )
    title: str = Field(
        description="Product title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Temu product page URL. Populated whenever the provider has data for the entity."
    )
    variants: list[TemuProductVariant] = Field(
        description="Variants (SKUs) of the product, each with its own price and stock. Every variant when variantsComplete is true; when it is false, only the one variant Temu's search listing shows."
    )
    variants_complete: bool | None = Field(
        default=None,
        alias="variantsComplete",
        description="True when variants lists every variant of the product. False when Temu's product page could not be read and the record was built from its search listing: variants then holds that listing's one variant, and stock, seller name and attributes are empty.",
    )
    videos: list[str] = Field(
        description="Product video URLs; empty when the listing has none."
    )


class TemuProductSpecification(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str | None = Field(default=None, description="Attribute name.")
    values: list[str] | None = Field(default=None, description="Attribute values.")


class TemuProductVariant(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    attributes: list[TemuProductAttribute] = Field(
        description="The options that define this variant."
    )
    image: str | None = Field(
        default=None, description="Image of this variant, or null when it has none."
    )
    in_stock: bool | None = Field(
        default=None,
        alias="inStock",
        description="Whether this variant can be bought, or null when not shown.",
    )
    original_price: float | None = Field(
        default=None,
        alias="originalPrice",
        description="Price of this variant before the discount, or null when not shown.",
    )
    price: float | None = Field(
        default=None,
        description="Current price of this variant, or null when not shown.",
    )
    quantity_available: int | None = Field(
        default=None,
        alias="quantityAvailable",
        description="Units of this variant in stock, or null when not shown.",
    )
    sku_id: str = Field(alias="skuId", description="Temu variant id.")


class TemuProductAttribute(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str | None = Field(default=None, description="Option name, e.g. Color.")
    value: str | None = Field(default=None, description="Option value, e.g. Red.")


class TemuSearchData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[TemuSearchItem] = Field(
        description="Matching Temu product cards for the requested page. Populated whenever the provider has data for the entity."
    )
    next_page: int | None = Field(
        default=None,
        alias="nextPage",
        description="The page number to request next, or null on the last page.",
    )


class TemuSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    brand: str | None = Field(
        default=None, description="Brand name, or null when the product has none."
    )
    currency: str | None = Field(
        default=None,
        description='Price currency code, e.g. "USD", or null when no price is shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.',
    )
    image: str | None = Field(
        default=None,
        description="Primary product image URL, or null when the card shows none. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    local_warehouse: bool | None = Field(
        default=None,
        alias="localWarehouse",
        description="True when the product ships from a US warehouse, or null when not shown.",
    )
    original_price: float | None = Field(
        default=None,
        alias="originalPrice",
        description="Price before the current discount, or null when not shown.",
    )
    price: float | None = Field(
        default=None,
        description="Current price in USD as the card shows it, or null when no price is shown. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    product_id: str = Field(
        alias="productId",
        description="Temu product id (goods_id); pass it to the Temu Product SKU. Populated whenever the provider has data for the entity.",
    )
    rating: float | None = Field(
        default=None,
        description="Average customer rating, 0-5, or null when the product is unrated.",
    )
    reviews_count: int | None = Field(
        default=None,
        alias="reviewsCount",
        description="Number of customer reviews, or null when not shown.",
    )
    sku_id: str | None = Field(
        default=None,
        alias="skuId",
        description="Temu id of the variant the card shows, or null when not shown.",
    )
    sold_count: int | None = Field(
        default=None,
        alias="soldCount",
        description='Units sold, read from Temu\'s rounded label, so "1.1K+ sold" comes back as 1100; null when not shown.',
    )
    title: str = Field(
        description="Product title. Populated whenever the provider has data for the entity."
    )
    url: str = Field(
        description="Temu product page URL (https://www.temu.com/goods.html?goods_id=<id>). Populated whenever the provider has data for the entity."
    )


class TemuNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TemuProductInput],
    ) -> RunResult[TemuProductData]:
        """Temu Product

        Look up one Temu product by id in the US store and get its price range,
        units sold, rating, seller, attributes and its variants with their own price
        and stock in one normalized response. When Temu's product page cannot be
        read, only the search listing's one variant comes back and variantsComplete
        is false.

        Example:
            res = client.temu.product(productId="607587797956228")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "temu.product", dict(input), options
        )
        return parse_run_result(raw, TemuProductData)

    def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[TemuSearchInput]
    ) -> RunResult[TemuSearchData]:
        """Temu Search

        Search the Temu US store by keyword and get title, price, original price,
        units sold, rating, review count, brand and image for each product in one
        normalized response.

        Example:
            res = client.temu.search(query="phone case")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "temu.search", dict(input), options
        )
        return parse_run_result(raw, TemuSearchData)


class AsyncTemuNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def product(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[TemuProductInput],
    ) -> RunResult[TemuProductData]:
        """Temu Product

        Look up one Temu product by id in the US store and get its price range,
        units sold, rating, seller, attributes and its variants with their own price
        and stock in one normalized response. When Temu's product page cannot be
        read, only the search listing's one variant comes back and variantsComplete
        is false.

        Example:
            res = client.temu.product(productId="607587797956228")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "temu.product", dict(input), options
        )
        return parse_run_result(raw, TemuProductData)

    async def search(
        self, *, options: RequestOptions | None = None, **input: Unpack[TemuSearchInput]
    ) -> RunResult[TemuSearchData]:
        """Temu Search

        Search the Temu US store by keyword and get title, price, original price,
        units sold, rating, review count, brand and image for each product in one
        normalized response.

        Example:
            res = client.temu.search(query="phone case")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "temu.search", dict(input), options
        )
        return parse_run_result(raw, TemuSearchData)
