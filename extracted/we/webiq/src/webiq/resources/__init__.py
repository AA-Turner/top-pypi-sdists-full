"""Web IQ API resources for auto, search, commerce, places, and browse operations."""

from typing import List, Optional

from ..transports.base import BaseAsyncTransport, BaseTransport
from ..types.generated.models import (
    AutoMode,
    BrowseContentFormat,
    BrowseRequest,
    BrowseResponse,
    CommerceOffersRequest,
    CommerceOffersResponse,
    CommerceProductDetailsRequest,
    CommerceProductDetailsResponse,
    CommerceRequest,
    CommerceResponse,
    ContentFormat,
    ImageAspectRatio,
    ImageColor,
    ImageItem,
    ImageSize,
    ImagesRequest,
    ImagesResponse,
    LiveCrawlMode,
    NewsItem,
    NewsRequest,
    NewsResponse,
    PlacesRequest,
    PlacesResponse,
    SafeSearch,
    SearchAutoEvidenceResponse,
    SearchAutoRequest,
    VideoDuration,
    VideoItem,
    VideoResolution,
    VideosRequest,
    VideosResponse,
    WebRequest,
    WebResponse,
    WebResult,
)


class AutoResource:
    """Synchronous auto search resource."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        language: Optional[str] = None,
        region: Optional[str] = None,
        mode: Optional[AutoMode] = None,
        max_response_length: Optional[int] = None,
        max_citations: Optional[int] = None,
        location: Optional[str] = None,
        response_filter: Optional[List[str]] = None,
        safe_search: Optional[SafeSearch] = None,
        timeout: Optional[float] = None,
    ) -> SearchAutoEvidenceResponse:
        """Search for typed evidence and its supporting citations.

        Args:
            query: Search query string (1-1000 chars).
            language: Two-letter interface language (default 'en').
            region: Country/region code (default 'US').
            mode: Auto search mode (lite or advanced).
            max_response_length: Total response characters (1500-500000, default 30000).
            max_citations: Web citation limit, clamped by the service to 1-50.
            location: Location in format 'lat:<float>;long:<float>'.
            response_filter: Answer types to include: web, news, timezone, weather,
                calendar, computation, images, videos, places.
            safe_search: Safe search setting (off, strict).
            timeout: Per-request timeout in seconds (overrides client default).
        """
        payload = SearchAutoRequest(
            query=query,
            language=language,
            region=region,
            mode=mode,
            maxResponseLength=max_response_length,
            maxCitations=max_citations,
            location=location,
            responseFilter=response_filter,
            safeSearch=safe_search,
        ).model_dump(exclude_none=True, mode="json")
        data = self._transport.request(method="POST", path="/auto", json=payload, timeout=timeout)
        return SearchAutoEvidenceResponse.model_validate(data)


class AsyncAutoResource:
    """Asynchronous auto search resource."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        language: Optional[str] = None,
        region: Optional[str] = None,
        mode: Optional[AutoMode] = None,
        max_response_length: Optional[int] = None,
        max_citations: Optional[int] = None,
        location: Optional[str] = None,
        response_filter: Optional[List[str]] = None,
        safe_search: Optional[SafeSearch] = None,
        timeout: Optional[float] = None,
    ) -> SearchAutoEvidenceResponse:
        """Search for typed evidence and supporting citations asynchronously.

        Options match :meth:`AutoResource.search`.
        """
        payload = SearchAutoRequest(
            query=query,
            language=language,
            region=region,
            mode=mode,
            maxResponseLength=max_response_length,
            maxCitations=max_citations,
            location=location,
            responseFilter=response_filter,
            safeSearch=safe_search,
        ).model_dump(exclude_none=True, mode="json")
        data = await self._transport.request(
            method="POST", path="/auto", json=payload, timeout=timeout
        )
        return SearchAutoEvidenceResponse.model_validate(data)


class WebResource:
    """Synchronous web search resource."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        content_format: Optional[ContentFormat] = None,
        max_length: Optional[int] = None,
        safe_search: Optional[SafeSearch] = None,
        scope_name: Optional[str] = None,
        fail_on_missing_scope: Optional[bool] = None,
        include_sites: Optional[List[str]] = None,
        exclude_sites: Optional[List[str]] = None,
        timeout: Optional[float] = None,
    ) -> WebResponse:
        """
        Search the web for relevant content.

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-50, default 10)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            location: Location in format 'lat:<float>;long:<float>'
            content_format: ContentFormat enum value (e.g. ContentFormat.html)
            max_length: Max characters in content (1-500000, default 10000)
            safe_search: Safe search setting (off, strict)
            scope_name: Named Web IQ scope (1-128 ASCII letters, digits, '.', '_' or '-')
            fail_on_missing_scope: Reject unavailable scopes instead of unscoped fallback
            include_sites: Include results from these sites (up to 250)
            exclude_sites: Exclude results from these sites (up to 250)
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            WebResponse with webResults list and traceId
        """
        payload = WebRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            contentFormat=content_format,
            location=location,
            maxLength=max_length,
            safeSearch=safe_search,
            scopeName=scope_name,
            failOnMissingScope=fail_on_missing_scope,
            includeSites=include_sites,
            excludeSites=exclude_sites,
        ).model_dump(exclude_none=True, mode="json")

        data = self._transport.request(
            method="POST", path="/search/web", json=payload, timeout=timeout
        )
        return WebResponse.model_validate(data)


class AsyncWebResource:
    """Asynchronous web search resource."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        content_format: Optional[ContentFormat] = None,
        max_length: Optional[int] = None,
        safe_search: Optional[SafeSearch] = None,
        scope_name: Optional[str] = None,
        fail_on_missing_scope: Optional[bool] = None,
        include_sites: Optional[List[str]] = None,
        exclude_sites: Optional[List[str]] = None,
        timeout: Optional[float] = None,
    ) -> WebResponse:
        """
        Search the web for relevant content (async).

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-50, default 10)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            location: Location in format 'lat:<float>;long:<float>'
            content_format: ContentFormat enum value (e.g. ContentFormat.html)
            max_length: Max characters in content (1-500000, default 10000)
            safe_search: Safe search setting (off, strict)
            scope_name: Named Web IQ scope (1-128 ASCII letters, digits, '.', '_' or '-')
            fail_on_missing_scope: Reject unavailable scopes instead of unscoped fallback
            include_sites: Include results from these sites (up to 250)
            exclude_sites: Exclude results from these sites (up to 250)
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            WebResponse with webResults list and traceId
        """
        payload = WebRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            contentFormat=content_format,
            location=location,
            maxLength=max_length,
            safeSearch=safe_search,
            scopeName=scope_name,
            failOnMissingScope=fail_on_missing_scope,
            includeSites=include_sites,
            excludeSites=exclude_sites,
        ).model_dump(exclude_none=True, mode="json")

        data = await self._transport.request(
            method="POST", path="/search/web", json=payload, timeout=timeout
        )
        return WebResponse.model_validate(data)


class NewsResource:
    """Synchronous news search resource."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        content_format: Optional[ContentFormat] = None,
        max_length: Optional[int] = None,
        freshness: Optional[str] = None,
        scope_name: Optional[str] = None,
        fail_on_missing_scope: Optional[bool] = None,
        include_sites: Optional[List[str]] = None,
        exclude_sites: Optional[List[str]] = None,
        timeout: Optional[float] = None,
    ) -> NewsResponse:
        """
        Search for news articles.

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-20, default 10)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            location: Location in format 'lat:<float>;long:<float>'
            content_format: ContentFormat enum value (e.g. ContentFormat.text)
            max_length: Max characters in content (1-500000, default 10000)
            freshness: Discovery-date filter (day, week, month, year, or date interval)
            scope_name: Named Web IQ scope (1-128 ASCII letters, digits, '.', '_' or '-')
            fail_on_missing_scope: Reject unavailable scopes instead of unscoped fallback
            include_sites: Include results from these sites (up to 250)
            exclude_sites: Exclude results from these sites (up to 250)
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            NewsResponse with newsResults list and traceId
        """
        payload = NewsRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            location=location,
            contentFormat=content_format,
            maxLength=max_length,
            freshness=freshness,
            scopeName=scope_name,
            failOnMissingScope=fail_on_missing_scope,
            includeSites=include_sites,
            excludeSites=exclude_sites,
        ).model_dump(exclude_none=True, mode="json")

        data = self._transport.request(
            method="POST", path="/search/news", json=payload, timeout=timeout
        )
        return NewsResponse.model_validate(data)


class AsyncNewsResource:
    """Asynchronous news search resource."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        content_format: Optional[ContentFormat] = None,
        max_length: Optional[int] = None,
        freshness: Optional[str] = None,
        scope_name: Optional[str] = None,
        fail_on_missing_scope: Optional[bool] = None,
        include_sites: Optional[List[str]] = None,
        exclude_sites: Optional[List[str]] = None,
        timeout: Optional[float] = None,
    ) -> NewsResponse:
        """
        Search for news articles (async).

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-20, default 10)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            location: Location in format 'lat:<float>;long:<float>'
            content_format: ContentFormat enum value (e.g. ContentFormat.text)
            max_length: Max characters in content (1-500000, default 10000)
            freshness: Discovery-date filter (day, week, month, year, or date interval)
            scope_name: Named Web IQ scope (1-128 ASCII letters, digits, '.', '_' or '-')
            fail_on_missing_scope: Reject unavailable scopes instead of unscoped fallback
            include_sites: Include results from these sites (up to 250)
            exclude_sites: Exclude results from these sites (up to 250)
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            NewsResponse with newsResults list and traceId
        """
        payload = NewsRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            location=location,
            contentFormat=content_format,
            maxLength=max_length,
            freshness=freshness,
            scopeName=scope_name,
            failOnMissingScope=fail_on_missing_scope,
            includeSites=include_sites,
            excludeSites=exclude_sites,
        ).model_dump(exclude_none=True, mode="json")

        data = await self._transport.request(
            method="POST", path="/search/news", json=payload, timeout=timeout
        )
        return NewsResponse.model_validate(data)


class VideosResource:
    """Synchronous video search resource."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        enable_playlist: Optional[bool] = None,
        freshness: Optional[str] = None,
        embeddable: Optional[List[str]] = None,
        resolution: Optional[VideoResolution] = None,
        safe_search: Optional[SafeSearch] = None,
        duration: Optional[VideoDuration] = None,
        timeout: Optional[float] = None,
    ) -> VideosResponse:
        """
        Search for videos.

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-30, default 30)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            enable_playlist: Whether to include playlist results (default False)
            freshness: Time range filter ('day', 'week', 'month', 'year', or date range)
            embeddable: Filter by embedding capability (e.g. ['player'])
            resolution: Filter by minimum video resolution
            safe_search: Safe search setting (off, strict)
            duration: Filter by video duration
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            VideosResponse with videoResults, playlists, and traceId
        """
        payload = VideosRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            enablePlaylist=enable_playlist,
            freshness=freshness,
            embeddable=embeddable,
            resolution=resolution,
            safeSearch=safe_search,
            duration=duration,
        ).model_dump(exclude_none=True, mode="json")

        data = self._transport.request(
            method="POST", path="/search/videos", json=payload, timeout=timeout
        )
        return VideosResponse.model_validate(data)


class AsyncVideosResource:
    """Asynchronous video search resource."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        enable_playlist: Optional[bool] = None,
        freshness: Optional[str] = None,
        embeddable: Optional[List[str]] = None,
        resolution: Optional[VideoResolution] = None,
        safe_search: Optional[SafeSearch] = None,
        duration: Optional[VideoDuration] = None,
        timeout: Optional[float] = None,
    ) -> VideosResponse:
        """
        Search for videos (async).

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-30, default 30)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            enable_playlist: Whether to include playlist results (default False)
            freshness: Time range filter ('day', 'week', 'month', 'year', or date range)
            embeddable: Filter by embedding capability (e.g. ['player'])
            resolution: Filter by minimum video resolution
            safe_search: Safe search setting (off, strict)
            duration: Filter by video duration
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            VideosResponse with videoResults, playlists, and traceId
        """
        payload = VideosRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            enablePlaylist=enable_playlist,
            freshness=freshness,
            embeddable=embeddable,
            resolution=resolution,
            safeSearch=safe_search,
            duration=duration,
        ).model_dump(exclude_none=True, mode="json")

        data = await self._transport.request(
            method="POST", path="/search/videos", json=payload, timeout=timeout
        )
        return VideosResponse.model_validate(data)


class ImagesResource:
    """Synchronous image search resource."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        aspect_ratio: Optional[ImageAspectRatio] = None,
        color: Optional[ImageColor] = None,
        safe_search: Optional[SafeSearch] = None,
        image_size: Optional[ImageSize] = None,
        watermark_free: Optional[bool] = None,
        max_height: Optional[int] = None,
        min_height: Optional[int] = None,
        max_width: Optional[int] = None,
        min_width: Optional[int] = None,
        timeout: Optional[float] = None,
    ) -> ImagesResponse:
        """
        Search for images.

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-30, default 30)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            aspect_ratio: Filter by aspect ratio (square, wide, tall)
            color: Filter by color (colorOnly, monochrome)
            safe_search: Safe search setting (off, strict)
            image_size: Filter by size (small, medium, large, extraLarge)
            watermark_free: Exclude images with watermark (default False)
            max_height: Maximum image height in pixels
            min_height: Minimum image height in pixels
            max_width: Maximum image width in pixels
            min_width: Minimum image width in pixels
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            ImagesResponse with imageResults list and traceId
        """
        payload = ImagesRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            aspectRatio=aspect_ratio,
            color=color,
            safeSearch=safe_search,
            imageSize=image_size,
            watermarkFree=watermark_free,
            maxHeight=max_height,
            minHeight=min_height,
            maxWidth=max_width,
            minWidth=min_width,
        ).model_dump(exclude_none=True, mode="json")

        data = self._transport.request(
            method="POST", path="/search/images", json=payload, timeout=timeout
        )
        return ImagesResponse.model_validate(data)


class AsyncImagesResource:
    """Asynchronous image search resource."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        aspect_ratio: Optional[ImageAspectRatio] = None,
        color: Optional[ImageColor] = None,
        safe_search: Optional[SafeSearch] = None,
        image_size: Optional[ImageSize] = None,
        watermark_free: Optional[bool] = None,
        max_height: Optional[int] = None,
        min_height: Optional[int] = None,
        max_width: Optional[int] = None,
        min_width: Optional[int] = None,
        timeout: Optional[float] = None,
    ) -> ImagesResponse:
        """
        Search for images (async).

        Args:
            query: Search query string (1-1000 chars)
            max_results: Max results to return (1-30, default 30)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            aspect_ratio: Filter by aspect ratio (square, wide, tall)
            color: Filter by color (colorOnly, monochrome)
            safe_search: Safe search setting (off, strict)
            image_size: Filter by size (small, medium, large, extraLarge)
            watermark_free: Exclude images with watermark (default False)
            max_height: Maximum image height in pixels
            min_height: Minimum image height in pixels
            max_width: Maximum image width in pixels
            min_width: Minimum image width in pixels
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            ImagesResponse with imageResults list and traceId
        """
        payload = ImagesRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            aspectRatio=aspect_ratio,
            color=color,
            safeSearch=safe_search,
            imageSize=image_size,
            watermarkFree=watermark_free,
            maxHeight=max_height,
            minHeight=min_height,
            maxWidth=max_width,
            minWidth=min_width,
        ).model_dump(exclude_none=True, mode="json")

        data = await self._transport.request(
            method="POST", path="/search/images", json=payload, timeout=timeout
        )
        return ImagesResponse.model_validate(data)


class BrowseResource:
    """Synchronous browse resource for fetching web page content."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def fetch(
        self,
        url: str,
        *,
        query: Optional[str] = None,
        max_length: Optional[int] = None,
        live_crawl: Optional[LiveCrawlMode] = None,
        include_web_links: Optional[bool] = None,
        render_dynamic_pages: Optional[bool] = None,
        include_image_links: Optional[bool] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        content_format: Optional[BrowseContentFormat] = None,
        timeout: Optional[float] = None,
    ) -> BrowseResponse:
        """
        Fetch and extract content from a web page.

        Args:
            url: The URL of the web page to browse
            query: Query for passage selection (up to 1000 characters)
            max_length: Max characters in content (1-500000, default 10000)
            live_crawl: LiveCrawlMode enum value (none, fallback, or force)
            include_web_links: Include outbound hyperlinks (default False)
            render_dynamic_pages: Enable JS rendering for dynamic content (default False)
            include_image_links: Include image URLs (default False)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            content_format: BrowseContentFormat enum value (e.g. BrowseContentFormat.markdown)
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            BrowseResponse with url, content, traceId, and optional retryAfter
        """
        payload = BrowseRequest(
            url=url,
            query=query,
            maxLength=max_length,
            liveCrawl=live_crawl,
            includeWebLinks=include_web_links,
            renderDynamicPages=render_dynamic_pages,
            includeImageLinks=include_image_links,
            language=language,
            region=region,
            contentFormat=content_format,
        ).model_dump(exclude_none=True, mode="json")

        data = self._transport.request(method="POST", path="/browse", json=payload, timeout=timeout)
        return BrowseResponse.model_validate(data)


class AsyncBrowseResource:
    """Asynchronous browse resource for fetching web page content."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def fetch(
        self,
        url: str,
        *,
        query: Optional[str] = None,
        max_length: Optional[int] = None,
        live_crawl: Optional[LiveCrawlMode] = None,
        include_web_links: Optional[bool] = None,
        render_dynamic_pages: Optional[bool] = None,
        include_image_links: Optional[bool] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        content_format: Optional[BrowseContentFormat] = None,
        timeout: Optional[float] = None,
    ) -> BrowseResponse:
        """
        Fetch and extract content from a web page (async).

        Args:
            url: The URL of the web page to browse
            query: Query for passage selection (up to 1000 characters)
            max_length: Max characters in content (1-500000, default 10000)
            live_crawl: LiveCrawlMode enum value (none, fallback, or force)
            include_web_links: Include outbound hyperlinks (default False)
            render_dynamic_pages: Enable JS rendering for dynamic content (default False)
            include_image_links: Include image URLs (default False)
            language: 2-letter ISO 639-1 language code (default 'en')
            region: 2-letter country/region code (default 'US')
            content_format: BrowseContentFormat enum value (e.g. BrowseContentFormat.markdown)
            timeout: Per-request timeout in seconds (overrides client default)

        Returns:
            BrowseResponse with url, content, traceId, and optional retryAfter
        """
        payload = BrowseRequest(
            url=url,
            query=query,
            maxLength=max_length,
            liveCrawl=live_crawl,
            includeWebLinks=include_web_links,
            renderDynamicPages=render_dynamic_pages,
            includeImageLinks=include_image_links,
            language=language,
            region=region,
            contentFormat=content_format,
        ).model_dump(exclude_none=True, mode="json")

        data = await self._transport.request(
            method="POST", path="/browse", json=payload, timeout=timeout
        )
        return BrowseResponse.model_validate(data)


class PlacesResource:
    """Synchronous places search resource."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> PlacesResponse:
        """Search for places; max_results is between 1 and 10 (default 10)."""
        payload = PlacesRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            location=location,
        ).model_dump(exclude_none=True, mode="json")
        data = self._transport.request(
            method="POST", path="/search/places", json=payload, timeout=timeout
        )
        return PlacesResponse.model_validate(data)


class AsyncPlacesResource:
    """Asynchronous places search resource."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> PlacesResponse:
        """Search for places; max_results is between 1 and 10 (default 10)."""
        payload = PlacesRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            location=location,
        ).model_dump(exclude_none=True, mode="json")
        data = await self._transport.request(
            method="POST", path="/search/places", json=payload, timeout=timeout
        )
        return PlacesResponse.model_validate(data)


class CommerceResource:
    """Synchronous commerce product search, offers, and details."""

    def __init__(self, transport: BaseTransport):
        self._transport = transport

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommerceResponse:
        """Search products; max_results is between 1 and 50 (default 10)."""
        payload = CommerceRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            location=location,
        ).model_dump(exclude_none=True, mode="json")
        data = self._transport.request(
            method="POST", path="/search/commerce/products", json=payload, timeout=timeout
        )
        return CommerceResponse.model_validate(data)

    def fetch_offers(
        self,
        *,
        product_id: Optional[str] = None,
        sku_id: Optional[str] = None,
        offer_id: Optional[str] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommerceOffersResponse:
        """Fetch offers using at least one product, SKU, or offer identifier."""
        payload = CommerceOffersRequest.model_validate(
            {
                "productId": product_id,
                "skuId": sku_id,
                "offerId": offer_id,
                "language": language,
                "region": region,
                "location": location,
            }
        ).model_dump(exclude_none=True, mode="json")
        data = self._transport.request(
            method="POST", path="/fetch/commerce/products/offers", json=payload, timeout=timeout
        )
        return CommerceOffersResponse.model_validate(data)

    def fetch_details(
        self,
        *,
        product_id: Optional[str] = None,
        sku_id: Optional[str] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommerceProductDetailsResponse:
        """Fetch zero or one product using a non-whitespace product or SKU ID."""
        payload = CommerceProductDetailsRequest.model_validate(
            {
                "productId": product_id,
                "skuId": sku_id,
                "language": language,
                "region": region,
            }
        ).model_dump(exclude_none=True, mode="json")
        data = self._transport.request(
            method="POST", path="/fetch/commerce/products/details", json=payload, timeout=timeout
        )
        return CommerceProductDetailsResponse.model_validate(data)


class AsyncCommerceResource:
    """Asynchronous commerce product search, offers, and details."""

    def __init__(self, transport: BaseAsyncTransport):
        self._transport = transport

    async def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommerceResponse:
        """Search products; max_results is between 1 and 50 (default 10)."""
        payload = CommerceRequest(
            query=query,
            maxResults=max_results,
            language=language,
            region=region,
            location=location,
        ).model_dump(exclude_none=True, mode="json")
        data = await self._transport.request(
            method="POST", path="/search/commerce/products", json=payload, timeout=timeout
        )
        return CommerceResponse.model_validate(data)

    async def fetch_offers(
        self,
        *,
        product_id: Optional[str] = None,
        sku_id: Optional[str] = None,
        offer_id: Optional[str] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        location: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommerceOffersResponse:
        """Fetch offers using at least one product, SKU, or offer identifier."""
        payload = CommerceOffersRequest.model_validate(
            {
                "productId": product_id,
                "skuId": sku_id,
                "offerId": offer_id,
                "language": language,
                "region": region,
                "location": location,
            }
        ).model_dump(exclude_none=True, mode="json")
        data = await self._transport.request(
            method="POST", path="/fetch/commerce/products/offers", json=payload, timeout=timeout
        )
        return CommerceOffersResponse.model_validate(data)

    async def fetch_details(
        self,
        *,
        product_id: Optional[str] = None,
        sku_id: Optional[str] = None,
        language: Optional[str] = None,
        region: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommerceProductDetailsResponse:
        """Fetch zero or one product using a non-whitespace product or SKU ID."""
        payload = CommerceProductDetailsRequest.model_validate(
            {
                "productId": product_id,
                "skuId": sku_id,
                "language": language,
                "region": region,
            }
        ).model_dump(exclude_none=True, mode="json")
        data = await self._transport.request(
            method="POST", path="/fetch/commerce/products/details", json=payload, timeout=timeout
        )
        return CommerceProductDetailsResponse.model_validate(data)


__all__ = [
    "WebResource",
    "AsyncWebResource",
    "NewsResource",
    "AsyncNewsResource",
    "VideosResource",
    "AsyncVideosResource",
    "ImagesResource",
    "AsyncImagesResource",
    "BrowseResource",
    "AsyncBrowseResource",
    "PlacesResource",
    "AsyncPlacesResource",
    "CommerceResource",
    "AsyncCommerceResource",
    "BrowseRequest",
    "BrowseResponse",
    "ContentFormat",
    "ImageAspectRatio",
    "ImageColor",
    "ImageItem",
    "ImageSize",
    "ImagesRequest",
    "ImagesResponse",
    "NewsItem",
    "NewsRequest",
    "NewsResponse",
    "SafeSearch",
    "VideoItem",
    "VideosRequest",
    "VideosResponse",
    "WebRequest",
    "WebResponse",
    "WebResult",
]
