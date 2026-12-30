# Generated - do not edit. Regenerate with: pnpm generate
"""Generated namespace module for the yandex platform."""

from __future__ import annotations

from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import NotRequired, Required, TypedDict, Unpack

from .._hydrate import parse_run_result
from ..types import RequestOptions, RunResult

if TYPE_CHECKING:
    from .._async_client import AsyncAnyAPI
    from .._client import AnyAPI


class YandexReverseImageInput(TypedDict, total=False):
    """Input for Yandex Reverse Image Search."""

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
    """Public direct link to the image file to search with (.jpg, .png, .webp). Some hosts refuse Yandex's image downloader; such an image is refused with no charge."""


class YandexReverseImageData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    image_url: str = Field(
        alias="imageUrl", description="The image URL that was searched."
    )
    other_sizes: list[YandexReverseImageOtherSize] = Field(
        alias="otherSizes",
        description="Copies of the same image at other sizes found on the web.",
    )
    search_url: str | None = Field(
        alias="searchUrl", description="Link to this search on Yandex Images."
    )
    similar_images: list[YandexReverseImageSimilarImage] = Field(
        alias="similarImages", description="Visually similar images Yandex suggests."
    )
    sites: list[YandexReverseImageSite] = Field(
        description="Web pages that contain the image, in Yandex's order. Populated whenever the provider has data for the entity."
    )


class YandexReverseImageOtherSize(BaseModel):
    model_config = ConfigDict(extra="allow")

    height: int | None = Field(
        default=None, description="Height of the copy in pixels."
    )
    image: str = Field(description="URL of the copy.")
    width: int | None = Field(default=None, description="Width of the copy in pixels.")


class YandexReverseImageSimilarImage(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    image: str | None = Field(
        default=None, description="URL of the similar image file."
    )
    search_url: str | None = Field(
        default=None,
        alias="searchUrl",
        description="Link to Yandex Images results for the similar image.",
    )
    thumbnail: str | None = Field(
        default=None,
        description="Small preview hosted by Yandex. The query string carries the image identity, so it is kept.",
    )
    title: str | None = Field(
        default=None, description="Title of the page the similar image comes from."
    )


class YandexReverseImageSite(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    description: str | None = Field(
        default=None, description="Text Yandex shows for the page."
    )
    domain: str | None = Field(
        default=None, description="Domain of the page, e.g. alamy.com."
    )
    image: str | None = Field(
        default=None,
        description="URL of the matching image as published on the page, at full size. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    image_height: int | None = Field(
        default=None, alias="imageHeight", description="Height of that image in pixels."
    )
    image_width: int | None = Field(
        default=None, alias="imageWidth", description="Width of that image in pixels."
    )
    thumbnail: str | None = Field(
        default=None,
        description="Small preview of the image hosted by Yandex. The query string carries the image identity, so it is kept.",
    )
    title: str | None = Field(
        default=None,
        description="Title of the page. Populated whenever the provider has data for the entity. Present whenever the upstream returns this record.",
    )
    url: str = Field(
        description="URL of the page, with the utm_* tracking parameters Yandex appends removed. Populated whenever the provider has data for the entity."
    )


class YandexNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AnyAPI") -> None:
        self._client = client

    def reverse_image(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YandexReverseImageInput],
    ) -> RunResult[YandexReverseImageData]:
        """Yandex Reverse Image Search

        Reverse image search on Yandex: send an image URL and get the web pages that
        contain the image (page title, URL, domain, description, full-size image and
        its size), visually similar images, other sizes of the same image, and the
        Yandex results page.

        Example:
            res = client.yandex.reverse_image(url="https://upload.wikimedia.org/wikipedia/commons/a/a9/Example.jpg")
        """
        raw = self._client._run_raw(  # pyright: ignore[reportPrivateUsage]
            "yandex.reverse_image", dict(input), options
        )
        return parse_run_result(raw, YandexReverseImageData)


class AsyncYandexNamespace:
    """Typed methods for this platform. Attached lazily to the client."""

    def __init__(self, client: "AsyncAnyAPI") -> None:
        self._client = client

    async def reverse_image(
        self,
        *,
        options: RequestOptions | None = None,
        **input: Unpack[YandexReverseImageInput],
    ) -> RunResult[YandexReverseImageData]:
        """Yandex Reverse Image Search

        Reverse image search on Yandex: send an image URL and get the web pages that
        contain the image (page title, URL, domain, description, full-size image and
        its size), visually similar images, other sizes of the same image, and the
        Yandex results page.

        Example:
            res = client.yandex.reverse_image(url="https://upload.wikimedia.org/wikipedia/commons/a/a9/Example.jpg")
        """
        raw = await self._client._arun_raw(  # pyright: ignore[reportPrivateUsage]
            "yandex.reverse_image", dict(input), options
        )
        return parse_run_result(raw, YandexReverseImageData)
