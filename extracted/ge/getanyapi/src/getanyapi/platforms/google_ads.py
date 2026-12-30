# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the google_ads platform."""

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


class GoogleAdsAdDetailsInput(TypedDict, total=False):
    """Input for Google Ads Ad Details."""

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
    """Google Ads Transparency Center creative URL (e.g. "https://adstransparency.google.com/advertiser/AR.../creative/CR...")."""


class GoogleAdsAdvertiserSearchInput(TypedDict, total=False):
    """Input for Google Ads Advertiser Search."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    query: Required[str]
    """Advertiser name or keyword to search for (e.g. "lululemon")."""
    region: NotRequired[str]
    """Two-letter country code to scope results (e.g. "AU", "CA"). Defaults to US."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""


class GoogleAdsCompanyAdsInput(TypedDict, total=False):
    """Input for Google Ads Company Ads."""

    advertiserId: NotRequired[str]
    """Advertiser ID. Provide either domain or advertiserId."""
    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    cursor: NotRequired[str]
    """Opaque pagination cursor from a previous response's nextCursor."""
    domain: NotRequired[str]
    """Company domain (e.g. "lululemon.com"). Provide either domain or advertiserId."""
    endDate: NotRequired[str]
    """Only return ads first shown on or before this date, format YYYY-MM-DD (e.g. 2026-10-31)."""
    format: NotRequired[Literal["text", "image", "video"]]
    """Ad format filter."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    pages: NotRequired[int]
    """Omit for one page at the standard per-page price with nextCursor when available. Send pages: 1 for one final page without nextCursor. This unlocks first-page-only sources, full failover, more capacity and any lower single-page price. Send pages: 2 through 10 with a wallet balance to fetch up to that many pages in one final call without nextCursor. The call stops when results end. You pay only for billable pages returned, at the applicable per-page price including any multi-page discount. Note: pages cannot be combined with cursor, paginationToken, page > 1, requireCursor: true or requireFields containing nextCursor. To continue from a nextCursor, omit pages. Range: 1 to 10."""
    platform: NotRequired[
        Literal[
            "google_maps", "google_play", "google_search", "google_shopping", "youtube"
        ]
    ]
    """Platform filter."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    region: NotRequired[str]
    """Two-letter country code to scope results (e.g. "US", "AU")."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    startDate: NotRequired[str]
    """Only return ads first shown on or after this date, format YYYY-MM-DD (e.g. 2024-01-01)."""
    topic: NotRequired[Literal["all", "political"]]
    """Search topic. "political" requires a region."""


class GoogleAdsSearchInput(TypedDict, total=False):
    """Input for Google Ads Transparency."""

    allowFallbacks: NotRequired[bool]
    """Optional, default true. We recommend leaving it out. Setting it to false is experimental (its behavior may change) and ties the request to the sources listed in `source`: only they may serve, the request is refused with no charge if none of them can, and no other source rescues it when they fail. To control cost, set `max_cost_usd` instead: the REST query parameter or MCP `run_api` argument, on requests paid from your AnyAPI wallet. When true, the listed sources are tried first and any other source may serve after them, at the normal price. Default: true."""
    ignoreSources: NotRequired[list[str]]
    """Optional. Source ids to skip for this request, taken from this endpoint's `lanes[].source.id`. The cheapest remaining source serves. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the remaining sources. An id that does not serve this endpoint, or that is also in `source`, is rejected as invalid input with no charge; skipping every source is rejected the same way."""
    limit: NotRequired[int]
    """Maximum number of results to return (1-20, default 20). You are billed per result returned, so a lower limit costs less. Range: 1 to 20."""
    preferLatencyUnderMs: NotRequired[int]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Prefer sources whose typical response time (median over the trailing 30 days, as published on this endpoint's lane health) is under this many milliseconds; among those, the cheapest serves. This can raise your price: when the cheapest source misses the target, a faster and dearer one serves, and you are quoted and charged its price. If no source is that fast the request is still served, by whichever source offers the best speed for its price - it is never refused for being slow. Sources we have not timed are tried last. This is a preference, not a guarantee: the median describes past requests and is not a ceiling on this one, and it excludes any wait this request itself asks for. On a paginated walk it applies to the first page only: later pages stay with the source that page chose, at the price it was quoted. Minimum: 1."""
    preferQuality: NotRequired[Literal["best_value", "best_quality"]]
    """Optional; omit it and routing is unchanged, with the cheapest source usually serving. Choose `best_value` to prefer the source with the lowest price per quality-weighted benchmark score, or `best_quality` to prefer the source with the highest published benchmark score, which may choose a dearer source even for a small score difference. This can raise your price: when a dearer source scores better, you are quoted and charged its price. Sources without a current benchmark are tried last, and the request is never refused for lacking one. Cannot be combined with `preferLatencyUnderMs`. Has no effect on an API without a benchmark, and on a paginated walk applies to the first page only: later pages stay with the source that page chose, at the price it was quoted."""
    source: NotRequired[list[str]]
    """Optional and experimental: its behavior may change. We recommend leaving it out and letting automatic routing choose: routing usually serves the cheapest source, uses cheaper sources as they are added, and fails over to another source when one fails, so your requests are not tied to the uptime of one source. To control cost, set a price ceiling instead: on requests paid from your AnyAPI wallet, the `max_cost_usd` REST query parameter or MCP `run_api` argument skips any source that would charge more, and refuses the request with no charge if none is left. Avoid pinning a single source, especially with `allowFallbacks` false: when that source has an outage your requests fail while others are served. If you send it, list source ids from this endpoint's `lanes[].source.id` in /catalog or /apis; they are tried first in the order given, then the others, unless `allowFallbacks` is false. You are charged for the source that serves, plus any source tried before it that charged for its attempt, and never more than the most this endpoint can cost with the sources that may serve. An id that does not serve this endpoint is rejected as invalid input with no charge; a listed source that is not serving right now is skipped and another source serves, or, with `allowFallbacks` false, the request is refused with no charge. On a paginated walk, later pages must include the source that served page one, or omit `source`, unless no listed source is serving right now."""
    url: Required[str]
    """A Google Ads Transparency Center URL for a selected advertiser or domain (e.g. https://adstransparency.google.com/advertiser/AR01614014350098432001?region=US)."""


class GoogleAdsAdDetailsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    advertiser_id: str = Field(
        alias="advertiserId",
        description="Populated whenever the provider has data for the entity.",
    )
    creative_id: str = Field(
        alias="creativeId",
        description="Populated whenever the provider has data for the entity.",
    )
    first_shown: str = Field(alias="firstShown", description="ISO 8601 date.")
    format: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    impressions_max: int | None = Field(
        alias="impressionsMax",
        description="Upper bound of the impressions range. Null when Google does not publish one for this creative.",
    )
    impressions_min: int | None = Field(
        alias="impressionsMin",
        description="Lower bound of the impressions range. Null when Google does not publish one for this creative.",
    )
    last_shown: str = Field(alias="lastShown", description="ISO 8601 date.")
    regions: list[GoogleAdsAdDetailsRegion] = Field(
        description="Regions where Google shows this creative. Empty when Google lists none."
    )
    url: str | None = Field(
        default=None, description="Google Ads Transparency Center URL for the creative."
    )
    variations: list[GoogleAdsAdDetailsVariation] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class GoogleAdsAdDetailsRegion(BaseModel):
    model_config = ConfigDict(extra="allow")

    code: str = Field(description="Two-letter region code, e.g. US.")
    name: str = Field(description="Region name, e.g. United States.")


class GoogleAdsAdDetailsVariation(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    all_text: str = Field(alias="allText")
    description: str
    destination_url: str = Field(alias="destinationUrl")
    headline: str
    image_url: str = Field(alias="imageUrl")


class GoogleAdsAdvertiserSearchData(BaseModel):
    advertisers: list[GoogleAdsAdvertiserSearchAdvertiser] = Field(
        description="Populated whenever the provider has data for the entity."
    )


class GoogleAdsAdvertiserSearchAdvertiser(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ads_estimate: int = Field(
        alias="adsEstimate",
        description="Estimated number of ads for this advertiser/region.",
    )
    advertiser_id: str = Field(
        alias="advertiserId",
        description="Populated whenever the provider has data for the entity.",
    )
    name: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    region: str = Field(
        description="Populated whenever the provider has data for the entity."
    )


class GoogleAdsCompanyAdsData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ads: list[GoogleAdsCompanyAdsAd] = Field(
        description="Populated whenever the provider has data for the entity."
    )
    ads_estimate: int = Field(
        alias="adsEstimate", description="Estimated total number of ads."
    )
    next_cursor: str | None = Field(
        alias="nextCursor",
        description="Opaque cursor for the next page of ads, or null when this lane has no more. Pass it back as cursor to continue.",
    )


class GoogleAdsCompanyAdsAd(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ad_url: str = Field(
        alias="adUrl",
        description="Populated whenever the provider has data for the entity.",
    )
    advertiser_id: str = Field(
        alias="advertiserId",
        description="Populated whenever the provider has data for the entity.",
    )
    advertiser_name: str = Field(
        alias="advertiserName",
        description="Populated whenever the provider has data for the entity.",
    )
    creative_id: str = Field(
        alias="creativeId",
        description="Populated whenever the provider has data for the entity.",
    )
    domain: str | None = Field(
        default=None, description="Registrable domain the ad links to."
    )
    first_shown: str = Field(alias="firstShown", description="ISO 8601 date.")
    format: str = Field(
        description="Populated whenever the provider has data for the entity."
    )
    image_url: str = Field(alias="imageUrl")
    last_shown: str = Field(alias="lastShown", description="ISO 8601 date.")


class GoogleAdsSearchData(BaseModel):
    items: list[GoogleAdsSearchItem] = Field(
        description="Ad records from the Transparency Center: advertiser, ad format, creative details, preview URL, and first/last shown dates. Populated whenever the provider has data for the entity."
    )


class GoogleAdsSearchItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    advertiser: str | None = Field(
        default=None,
        description="Advertiser display name. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    advertiser_id: str | None = Field(
        default=None,
        alias="advertiserId",
        description="Google Ads advertiser identifier.",
    )
    first_shown_utc: float | None = Field(
        default=None,
        alias="firstShownUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the ad was first shown.",
    )
    format: str | None = Field(
        default=None, description="Ad format, e.g. TEXT, IMAGE, VIDEO."
    )
    id: str = Field(
        description="Google Ads creative identifier. Populated whenever the provider has data for the entity."
    )
    last_shown_utc: float | None = Field(
        default=None,
        alias="lastShownUtc",
        description="UTC epoch timestamp in seconds (Unix time). Multiply by 1000 for a JS Date in milliseconds. When the ad was last shown.",
    )
    num_served_days: int | None = Field(
        default=None,
        alias="numServedDays",
        description="Number of days the ad has been served.",
    )
    preview_url: str | None = Field(
        default=None,
        alias="previewUrl",
        description="URL to a rendered preview of the creative.",
    )
    url: str = Field(
        description="Ads Transparency Center URL for the creative. Populated whenever the provider has data for the entity."
    )
    variations: list[GoogleAdsSearchVariation] | None = Field(
        default=None,
        description="Creative variations for the ad, each with image, headline, and body text where present.",
    )


class GoogleAdsSearchVariation(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    headline: str | None = Field(default=None, description="Creative headline text.")
    image_url: str | None = Field(
        default=None, alias="imageUrl", description="Creative image URL."
    )
    text: str | None = Field(
        default=None, description="Creative body/description text."
    )


class GoogleAdsNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def ad_details(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsAdDetailsInput],
    ) -> RunResult[GoogleAdsAdDetailsData]:
        """Google Ads Ad Details

        Look up a single Google Ads Transparency Center creative by URL and get its
        format, run dates, impression range, regions, and creative variations as
        clean JSON.

        Example:
            res = client.google_ads.ad_details(url="https://adstransparency.google.com/advertiser/AR13309761427309854721/creative/CR00826878176251609089")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.ad_details", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsAdDetailsData)

    def advertiser_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsAdvertiserSearchInput],
    ) -> RunResult[GoogleAdsAdvertiserSearchData]:
        """Google Ads Advertiser Search

        Search the Google Ads Transparency Center for advertisers by keyword and get
        matching advertiser IDs, regions, and estimated ad counts as clean JSON.

        Example:
            res = client.google_ads.advertiser_search(query="lululemon")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.advertiser_search", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsAdvertiserSearchData)

    def company_ads(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsCompanyAdsInput],
    ) -> RunResult[GoogleAdsCompanyAdsData]:
        """Google Ads Company Ads

        List the ads a company is running from the Google Ads Transparency Center by
        domain or advertiser ID (creative ID, format, ad URL, and first/last shown
        dates) with cursor pagination.

        Example:
            res = client.google_ads.company_ads(domain="lululemon.com")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.company_ads", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsCompanyAdsData)

    def iter_company_ads(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsCompanyAdsInput],
    ) -> Paginator[GoogleAdsCompanyAdsAd, GoogleAdsCompanyAdsData]:
        """Iterate Google Ads Company Ads results, following pagination cursors.

        Yields validated `GoogleAdsCompanyAdsAd` items from the `ads` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return paginate(
            self._client,
            "google_ads.company_ads",
            dict(input),
            "ads",
            item_model=GoogleAdsCompanyAdsAd,
            data_model=GoogleAdsCompanyAdsData,
            bare=False,
            options=options,
        )

    def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsSearchInput],
    ) -> RunResult[GoogleAdsSearchData]:
        """Google Ads Transparency

        Pull the ads an advertiser is running from the Google Ads Transparency
        Center (creative details, formats, run dates, and headline and text where
        Google publishes them) as clean JSON. Each ad's detail page is read, so a
        20-ad call can take a minute or more; many text ads come back only as an
        image of the ad.

        Example:
            res = client.google_ads.search(limit=3, url="https://adstransparency.google.com/?region=US&domain=nike.com")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.search", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsSearchData)


class AsyncGoogleAdsNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def ad_details(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsAdDetailsInput],
    ) -> RunResult[GoogleAdsAdDetailsData]:
        """Google Ads Ad Details

        Look up a single Google Ads Transparency Center creative by URL and get its
        format, run dates, impression range, regions, and creative variations as
        clean JSON.

        Example:
            res = client.google_ads.ad_details(url="https://adstransparency.google.com/advertiser/AR13309761427309854721/creative/CR00826878176251609089")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.ad_details", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsAdDetailsData)

    async def advertiser_search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsAdvertiserSearchInput],
    ) -> RunResult[GoogleAdsAdvertiserSearchData]:
        """Google Ads Advertiser Search

        Search the Google Ads Transparency Center for advertisers by keyword and get
        matching advertiser IDs, regions, and estimated ad counts as clean JSON.

        Example:
            res = client.google_ads.advertiser_search(query="lululemon")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.advertiser_search", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsAdvertiserSearchData)

    async def company_ads(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsCompanyAdsInput],
    ) -> RunResult[GoogleAdsCompanyAdsData]:
        """Google Ads Company Ads

        List the ads a company is running from the Google Ads Transparency Center by
        domain or advertiser ID (creative ID, format, ad URL, and first/last shown
        dates) with cursor pagination.

        Example:
            res = client.google_ads.company_ads(domain="lululemon.com")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.company_ads", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsCompanyAdsData)

    def iter_company_ads(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsCompanyAdsInput],
    ) -> AsyncPaginator[GoogleAdsCompanyAdsAd, GoogleAdsCompanyAdsData]:
        """Iterate Google Ads Company Ads results, following pagination cursors.

        Yields validated `GoogleAdsCompanyAdsAd` items from the `ads` field of
        each page. Use `.pages()` on the returned paginator to walk whole
        `RunResult` pages.
        """
        return apaginate(
            self._client,
            "google_ads.company_ads",
            dict(input),
            "ads",
            item_model=GoogleAdsCompanyAdsAd,
            data_model=GoogleAdsCompanyAdsData,
            bare=False,
            options=options,
        )

    async def search(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[GoogleAdsSearchInput],
    ) -> RunResult[GoogleAdsSearchData]:
        """Google Ads Transparency

        Pull the ads an advertiser is running from the Google Ads Transparency
        Center (creative details, formats, run dates, and headline and text where
        Google publishes them) as clean JSON. Each ad's detail page is read, so a
        20-ad call can take a minute or more; many text ads come back only as an
        image of the ad.

        Example:
            res = client.google_ads.search(limit=3, url="https://adstransparency.google.com/?region=US&domain=nike.com")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "google_ads.search", dict(input), options
        )
        return parse_run_result(raw, GoogleAdsSearchData)
