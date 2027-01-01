"""Asynchronous WebIQAsyncClient."""

from typing import Any, Optional

import httpx

from .auth import AuthProvider, create_auth
from .feedback_client import AsyncFeedbackClient, AsyncFeedbackSender, AsyncNavigationHandler
from .resources import (
    AsyncAutoResource,
    AsyncBrowseResource,
    AsyncCommerceResource,
    AsyncImagesResource,
    AsyncNewsResource,
    AsyncPlacesResource,
    AsyncVideosResource,
    AsyncWebResource,
)
from .telemetry import TelemetryHook
from .transports.base import DEFAULT_TIMEOUT
from .transports.http import AsyncHttpTransport
from .transports.retry import RetryPolicy


class WebIQAsyncClient:
    """
    Asynchronous client for the Web IQ API.

    Example with API key:
        >>> async with WebIQAsyncClient(api_key="your-api-key") as client:
        ...     results = await client.web.search("Python programming")
        ...     for result in results.webResults:
        ...         print(result.title, result.url)

    Example with EntraID:
        >>> from azure.identity.aio import DefaultAzureCredential
        >>> async with WebIQAsyncClient(
        ...     credential=DefaultAzureCredential(),
        ... ) as client:
        ...     results = await client.web.search("Python programming")

    Example with custom timeout and retry policy:
        >>> from webiq import RetryPolicy
        >>> async with WebIQAsyncClient(
        ...     api_key="your-api-key",
        ...     timeout=60.0,
        ...     retry=RetryPolicy(max_retries=5),
        ... ) as client:
        ...     results = await client.web.search("test")

    Example with external httpx client:
        >>> http_client = httpx.AsyncClient(base_url="https://api.microsoft.ai/v3")
        >>> async with WebIQAsyncClient(
        ...     api_key="your-api-key",
        ...     http_client=http_client,
        ... ) as client:
        ...     results = await client.web.search("test")

    Example with proxy:
        Standard ``HTTP_PROXY`` / ``HTTPS_PROXY`` / ``NO_PROXY`` environment
        variables are honoured by httpx by default. For programmatic control,
        pass a pre-configured client:

        >>> http_client = httpx.AsyncClient(proxy="http://proxy:8080")
        >>> async with WebIQAsyncClient(
        ...     api_key="your-api-key",
        ...     http_client=http_client,
        ... ) as client:
        ...     results = await client.web.search("test")
    """

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        credential: Optional[Any] = None,
        scope: Optional[str] = None,
        auth: Optional[AuthProvider] = None,
        base_url: str = "https://api.microsoft.ai/v3",
        app_id: Optional[str] = None,
        telemetry_hook: Optional[TelemetryHook] = None,
        timeout: float = DEFAULT_TIMEOUT,
        retry: Optional[RetryPolicy] = None,
        http_client: Optional[httpx.AsyncClient] = None,
        feedback_sender: AsyncFeedbackSender | None = None,
        navigation_handler: AsyncNavigationHandler | None = None,
    ):
        """
        Initialize the WebIQAsyncClient.

        Args:
            api_key: Your Web IQ API key.
            credential: An ``azure-identity`` ``TokenCredential`` or
                ``azure.identity.aio`` ``AsyncTokenCredential`` instance.
            scope: Optional OAuth scope. Defaults to :data:`webiq.DEFAULT_SCOPE`.
            auth: Custom :class:`AuthProvider` instance.
            base_url: Base URL for the API (default: https://api.microsoft.ai/v3)
            app_id: Target application for identities mapped to multiple apps.
                None or an empty string omits the ``appid`` query parameter.
            telemetry_hook: Optional callback for telemetry events
            timeout: Default per-request timeout in seconds. Individual calls
                can override this with their own ``timeout`` argument.
            retry: Optional :class:`RetryPolicy` applied to every request.
            http_client: Optional pre-configured :class:`httpx.AsyncClient`. When
                provided the SDK will not close it — the caller retains ownership.
                Use this to configure proxies, custom TLS, or other low-level
                HTTP behaviour. Standard ``HTTP_PROXY`` / ``HTTPS_PROXY`` /
                ``NO_PROXY`` environment variables are honoured by httpx by
                default.
            feedback_sender: Optional isolated, unauthenticated async feedback sender.
                Never reuse the Search HTTP client for feedback.
            navigation_handler: Optional async callable that initiates click navigation.
                Without one, feedback outcomes return a navigation URL.
        """
        if auth:
            self._auth = auth
        elif credential is not None:
            self._auth = create_auth(credential=credential, scope=scope)
        elif api_key is not None:
            self._auth = create_auth(api_key=api_key)
        else:
            raise ValueError("One of api_key, credential, or auth must be provided")

        self._transport = AsyncHttpTransport(
            base_url=base_url,
            app_id=app_id,
            auth=self._auth,
            telemetry_hook=telemetry_hook,
            retry=retry,
            timeout=timeout,
            http_client=http_client,
        )

        self.auto = AsyncAutoResource(self._transport)
        self.web = AsyncWebResource(self._transport)
        self.news = AsyncNewsResource(self._transport)
        self.videos = AsyncVideosResource(self._transport)
        self.images = AsyncImagesResource(self._transport)
        self.browse = AsyncBrowseResource(self._transport)
        self.places = AsyncPlacesResource(self._transport)
        self.commerce = AsyncCommerceResource(self._transport)
        self.feedback = AsyncFeedbackClient(
            sender=feedback_sender, navigation_handler=navigation_handler
        )

    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        close = getattr(self._transport, "aclose", None)
        if callable(close):
            await close()

    async def __aenter__(self) -> "WebIQAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.aclose()
