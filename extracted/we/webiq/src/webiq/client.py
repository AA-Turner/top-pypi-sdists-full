"""Synchronous WebIQClient."""

from typing import Any, Optional

import httpx

from .auth import AuthProvider, create_auth
from .feedback_client import FeedbackClient, FeedbackSender, NavigationHandler
from .resources import (
    AutoResource,
    BrowseResource,
    CommerceResource,
    ImagesResource,
    NewsResource,
    PlacesResource,
    VideosResource,
    WebResource,
)
from .telemetry import TelemetryHook
from .transports.base import DEFAULT_TIMEOUT
from .transports.http import HttpTransport
from .transports.retry import RetryPolicy


class WebIQClient:
    """
    Synchronous client for the Web IQ API.

    Example with API key:
        >>> client = WebIQClient(api_key="your-api-key")
        >>> results = client.web.search("Python programming")
        >>> for result in results.webResults:
        ...     print(result.title, result.url)

    Example with EntraID:
        >>> from azure.identity import DefaultAzureCredential
        >>> client = WebIQClient(credential=DefaultAzureCredential())
        >>> results = client.web.search("Python programming")

    Example with custom timeout and retry policy:
        >>> from webiq import RetryPolicy
        >>> client = WebIQClient(
        ...     api_key="your-api-key",
        ...     timeout=60.0,
        ...     retry=RetryPolicy(max_retries=5),
        ... )

    Example with external httpx client:
        >>> http_client = httpx.Client(base_url="https://api.microsoft.ai/v3")
        >>> client = WebIQClient(api_key="your-api-key", http_client=http_client)

    Example with proxy (use customized client):
        Standard ``HTTP_PROXY`` / ``HTTPS_PROXY`` / ``NO_PROXY`` environment
        variables are honoured by httpx by default. For programmatic control,
        pass a pre-configured client:

        >>> http_client = httpx.Client(proxy="http://proxy:8080")
        >>> client = WebIQClient(api_key="your-api-key", http_client=http_client)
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
        http_client: Optional[httpx.Client] = None,
        feedback_sender: FeedbackSender | None = None,
        navigation_handler: NavigationHandler | None = None,
    ):
        """
        Initialize the WebIQClient.

        Args:
            api_key: Your Web IQ API key.
            credential: An ``azure-identity`` ``TokenCredential`` instance.
            scope: Optional OAuth scope. Defaults to :data:`webiq.DEFAULT_SCOPE`.
            auth: Custom :class:`AuthProvider` instance.
            base_url: Base URL for the API (default: https://api.microsoft.ai/v3)
            app_id: Target application for identities mapped to multiple apps.
                None or an empty string omits the ``appid`` query parameter.
            telemetry_hook: Optional callback for telemetry events
            timeout: Default per-request timeout in seconds. Individual calls
                can override this with their own ``timeout`` argument.
            retry: Optional :class:`RetryPolicy` applied to every request.
            http_client: Optional pre-configured :class:`httpx.Client`. When
                provided the SDK will not close it — the caller retains ownership.
                Use this to configure proxies, custom TLS, or other low-level
                HTTP behaviour. Standard ``HTTP_PROXY`` / ``HTTPS_PROXY`` /
                ``NO_PROXY`` environment variables are honoured by httpx by
                default.
            feedback_sender: Optional isolated, unauthenticated feedback sender.
                Never reuse the Search HTTP client for feedback.
            navigation_handler: Optional callable that initiates click navigation.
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

        self._transport = HttpTransport(
            base_url=base_url,
            app_id=app_id,
            auth=self._auth,
            telemetry_hook=telemetry_hook,
            retry=retry,
            timeout=timeout,
            http_client=http_client,
        )

        self.auto = AutoResource(self._transport)
        self.web = WebResource(self._transport)
        self.news = NewsResource(self._transport)
        self.videos = VideosResource(self._transport)
        self.images = ImagesResource(self._transport)
        self.browse = BrowseResource(self._transport)
        self.places = PlacesResource(self._transport)
        self.commerce = CommerceResource(self._transport)
        self.feedback = FeedbackClient(
            sender=feedback_sender, navigation_handler=navigation_handler
        )

    def close(self) -> None:
        """Close the underlying HTTP client.

        If an external ``http_client`` was provided at construction time it
        will **not** be closed — the caller retains ownership.
        """
        close_fn = getattr(self._transport, "close", None)
        if callable(close_fn):
            close_fn()

    def __enter__(self) -> "WebIQClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
